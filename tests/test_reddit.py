import httpx
from sqlalchemy import select

from app import pipeline, reddit
from app.config import config
from app.models import Item, Run, Session, Settings, Source, Usage, now


def reddit_source():
    with Session.begin() as db:
        source = Source(name="Reddit r/adops", url="https://www.reddit.com/r/adops/",
                        channel="Reddit", mode="reddit", status="approved", proposed_by="test")
        db.add(source)
        db.flush()
        return source.id


async def run_collection():
    with Session.begin() as db:
        run = Run(kind="collection", requested_by="test", state="running", params={})
        db.add(run)
        db.flush()
        run_id = run.id
    await pipeline.execute_run(run_id)
    with Session() as db:
        return db.get(Run, run_id)


def configure_reddit(monkeypatch, handler):
    monkeypatch.setattr(config(), "tikhub_api_key", "test-only")
    monkeypatch.setattr(config(), "tikhub_reddit_usd_per_request", 0.001)
    client = httpx.AsyncClient
    monkeypatch.setattr(reddit.httpx, "AsyncClient", lambda **kw: client(transport=httpx.MockTransport(handler), **kw))


async def test_tikhub_collection_uses_post_text_and_dedupes(monkeypatch):
    source_id = reddit_source()
    preview = "We tested an AdCP agent for programmatic advertising campaigns."
    body = preview + "\n\nFull text omitted by the listing."
    title = "Notes from testing an advertising agent"
    fetched_at = now()
    feed = {"data": {"subreddit": {"feed": {"edges": [
        {"node": {"id": "t3_abc123", "title": title, "createdAt": fetched_at.isoformat(),
                  "content": {"preview": preview}, "permalink": "/r/adops/comments/abc123/example/"}},
        {"node": {"id": "t3_def456", "title": "Outside subreddit", "subreddit": {"name": "other"}}},
        {"node": {"id": "t3_ghi789", "title": "NSFW", "subreddit": "adops", "over_18": True}},
    ]}}}}

    def fetch(request):
        assert request.headers["authorization"] == "Bearer test-only"
        if request.url.copy_with(query=None) == httpx.URL(reddit.DETAIL_URL):
            assert request.url.params["post_id"] == "t3_abc123"
            return httpx.Response(200, json={"code": 200, "data": {"postsInfoByIds": [
                {"id": "t3_abc123", "postTitle": title, "content": {"preview": preview, "markdown": body}},
            ]}})
        assert request.url.copy_with(query=None) == httpx.URL(reddit.FEED_URL)
        assert request.url.params["subreddit_name"] == "adops" and request.url.params["sort"] == "NEW"
        return httpx.Response(200, json={"code": 200, "data": feed})

    analyzed = []

    async def process(run_id, item_id):
        with Session.begin() as db:
            item = db.get(Item, item_id)
            analyzed.append(item.raw_text)
            item.status = "candidate"
        return "candidate"

    configure_reddit(monkeypatch, fetch)
    monkeypatch.setattr(pipeline, "process_item", process)
    first = await run_collection()
    second = await run_collection()
    assert first.result == {"new_lines": 1, "candidate": 1}
    assert second.result == {"new_lines": 0}
    assert analyzed == [f"{title}\n\n{body}"]
    with Session() as db:
        item = db.scalars(select(Item)).one()
        assert item.url == "https://www.reddit.com/r/adops/comments/abc123/"
        assert item.source_id == source_id and item.published_at == fetched_at
        assert db.get(Source, source_id).last_success_at is not None
        assert [(u.kind, u.state, u.estimated_usd, u.pricing_basis["endpoint"])
                for u in db.scalars(select(Usage).order_by(Usage.created_at))] == [
            ("reddit", "succeeded", 0.001, "fetch_subreddit_feed"),
            ("reddit", "succeeded", 0.001, "fetch_post_details"),
            ("reddit", "succeeded", 0.001, "fetch_subreddit_feed"),
        ]


async def test_tikhub_bad_response_does_not_record_a_success(monkeypatch):
    source_id = reddit_source()
    configure_reddit(monkeypatch, lambda req: httpx.Response(200, json={"code": 200, "data": {"unexpected": True}}))
    run = await run_collection()
    assert run.state == "partial" and run.result == {"source_failed": 1, "new_lines": 0}
    with Session() as db:
        source = db.get(Source, source_id)
        assert source.last_success_at is None and "无法识别" in source.last_error
        assert db.scalars(select(Usage)).one().state == "uncertain"


async def test_tikhub_pages_and_retries_only_missing_details(monkeypatch):
    source_id = reddit_source()
    with Session.begin() as db:
        settings = db.get(Settings, 1)
        settings.data = {**settings.data, "budget_confirmed": True, "budget_limit_enabled": False}
    detail_requests = []

    def fetch(request):
        if request.url.path.endswith("fetch_subreddit_feed"):
            cursor = request.url.params.get("after")
            post_id = "aaa" if cursor is None else "bbb"
            page_info = {"endCursor": "next"} if cursor is None else {"hasNextPage": False}
            data = {"subredditV3": {"elements": {"pageInfo": page_info, "edges": [{"node": {
                "__typename": "CellGroup", "groupId": "t3_" + post_id,
                "cells": [{"__typename": "TitleCell", "title": post_id},
                          {"__typename": "PreviewTextCell", "text": "preview"}],
            }}]}}}
            return httpx.Response(200, json={"code": 200, "data": data})
        post_id = request.url.params["post_id"]
        detail_requests.append(post_id)
        if post_id == "t3_bbb" and detail_requests.count(post_id) == 1:
            return httpx.Response(503)
        return httpx.Response(200, json={"code": 200, "data": {"postsInfoByIds": [
            {"id": post_id, "content": {"markdown": "Full text from the details endpoint."}},
        ]}})

    async def process(run_id, item_id):
        with Session.begin() as db:
            db.get(Item, item_id).status = "candidate"
        return "candidate"

    configure_reddit(monkeypatch, fetch)
    monkeypatch.setattr(pipeline, "process_item", process)
    first = await run_collection()
    assert first.state == "partial" and first.result["new_lines"] == 1
    second = await run_collection()
    assert second.state == "succeeded" and second.result["new_lines"] == 1
    assert detail_requests == ["t3_aaa", "t3_bbb", "t3_bbb"]
    with Session() as db:
        assert db.get(Source, source_id).last_error is None
        assert len(list(db.scalars(select(Item)))) == 2


def test_reddit_source_uses_the_existing_mode_approval_gate(human, public_dns):
    resp = human.post("/api/v1/sources", json={"name": "adops", "url": "https://www.reddit.com/r/adops/", "mode": "manual"})
    assert resp.status_code in (200, 201)
    source = resp.json()
    resp = human.post(f"/api/v1/sources/{source['id']}/approve", json={"version": source["version"]})
    assert resp.status_code == 200
    resp = human.patch(f"/api/v1/sources/{source['id']}", json={"version": resp.json()["version"], "mode": "reddit"})
    assert resp.status_code == 200 and resp.json()["status"] == "proposed"
    assert resp.json()["channel"] == "Reddit"
    resp = human.post("/api/v1/sources", json={"name": "invalid", "url": "https://example.com/r/adops/", "mode": "reddit"})
    assert resp.status_code == 422


def test_parse_cell_group_feed_skips_ads_and_handles_thumbnail_cells():
    data = {
        "subredditV3": {
            "elements": {
                "edges": [
                    {
                        "node": {
                            "__typename": "CellGroup",
                            "groupId": "t3_1y8haay",
                            "adPayload": None,
                            "cells": [
                                {"__typename": "MetadataCell", "createdAt": "2026-11-29T15:27:31.263000+0000", "statusIndicators": []},
                                {"__typename": "TitleCell", "title": "Agentic Media buying"},
                                {"__typename": "PreviewTextCell", "text": "Testing agentic buying workflows."},
                            ],
                        }
                    },
                    {
                        "node": {
                            "__typename": "CellGroup",
                            "groupId": "t3_1y94fy6",
                            "adPayload": None,
                            "cells": [
                                {"__typename": "MetadataCell", "createdAt": "2026-11-30T10:02:57.532000+0000", "statusIndicators": []},
                                {
                                    "__typename": "TitleWithThumbnailCell",
                                    "titleCell": {"__typename": "TitleCell", "title": "Publisher revenue outlook"},
                                    "previewTextCell": None,
                                    "indicatorsCell": None,
                                },
                            ],
                        }
                    },
                    {
                        "node": {
                            "__typename": "CellGroup",
                            "groupId": "t3_1y182ml",
                            "adPayload": {"adEvents": [{"type": "IMPRESSION"}]},
                            "cells": [
                                {"__typename": "AdMetadataCell", "createdAt": "2026-11-20T16:37:22.814000+0000"},
                                {"__typename": "TitleCell", "title": "Promoted Ad"},
                            ],
                        }
                    },
                ]
            }
        }
    }
    posts = reddit._parse_posts(data, "adops")
    assert [p.url for p in posts] == [
        "https://www.reddit.com/r/adops/comments/1y8haay/",
        "https://www.reddit.com/r/adops/comments/1y94fy6/",
    ]
    assert posts[0].text == "Agentic Media buying\n\nTesting agentic buying workflows."
    assert posts[1].text == "Publisher revenue outlook"
