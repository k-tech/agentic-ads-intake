import asyncio
import os
import subprocess
import sys
import httpx
import httpx2
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from app.models import Session, Source, Item, BlogPost
from app.pipeline import add_line


def test_public_and_admin_html_routes_and_auth_boundaries(client):
    with Session.begin() as db:
        db.add(BlogPost(slug="public-story", title="Public", content_md="正文", status="published"))
    for path in ("/", "/post/public-story"):
        r = client.get(path)
        assert r.status_code == 200
        assert 'id="blog-shell"' in r.text
        assert 'id="blog-login"' not in r.text
        assert "FeedMob Workspace" not in r.text
        assert "rss-link" in r.text
        assert 'href="/admin"' not in r.text
        assert "控制面板" not in r.text
        assert 'href="/signals"' not in r.text
        assert 'href="/players"' not in r.text
        assert 'href="/sources"' not in r.text
    for retired in ("/signals", "/signals/", "/players", "/players/", "/sources", "/sources/"):
        r = client.get(retired, follow_redirects=False)
        assert r.status_code == 302
        assert r.headers["location"].endswith("/")
    for admin_path in ("/admin", "/admin/"):
        r = client.get(admin_path)
        assert r.status_code == 200
        assert "控制面板" in r.text
        assert r.headers.get("x-robots-tag") == "noindex, nofollow"
    for path in ("/device", "/oauth/authorize"):
        r = client.get(path)
        assert r.status_code == 200
        assert r.headers.get("x-robots-tag") == "noindex, nofollow"
    for public_path, allowed in (
        ("/api/public/overview", {200}),
        ("/api/public/posts", {200}),
        ("/api/public/posts/sample-slug", {404}),
        ("/feed.xml", {200}),
        ("/llms.txt", {200}),
        ("/post/public-story.md", {200}),
        ("/robots.txt", {200}),
    ):
        assert client.get(public_path).status_code in allowed
    for protected_path in (
        "/api/v1/items",
        "/api/v1/posts",
        "/api/public/signals",
        "/api/public/sources",
    ):
        assert client.get(protected_path).status_code == 401
    assert client.post("/mcp", json={}).status_code == 401


def test_shared_edition_has_localized_metadata_before_javascript(client):
    for language, title, footer in (
        ("en", "Agentic Ads Insights · AI Agent Advertising Research", "FeedMob’s ongoing watch on agentic advertising."),
        ("zh", "智能体广告洞察 · FeedMob 智能体广告研究与每日简报", "FeedMob 对智能体广告的持续观察。"),
    ):
        page = client.get("/", params={"lang": language}).text
        assert f"<title>{title}</title>" in page
        assert f'<meta property="og:title" content="{title}">' in page
        assert f'<p id="footer-desc">{footer}' in page


def test_robots_txt_allows_blog_and_disallows_internal_paths(client):
    r = client.get("/robots.txt")
    assert r.status_code == 200
    assert "text/plain" in r.headers["content-type"]
    body = r.text
    for allowed in ("Allow: /", "Allow: /post/", "Allow: /feed.xml", "Allow: /llms.txt", "Allow: /static/"):
        assert allowed in body
    for blocked in (
        "Disallow: /admin",
        "Disallow: /api/v1",
        "Disallow: /oauth",
        "Disallow: /device",
        "Disallow: /mcp",
        "Disallow: /docs",
        "Disallow: /signals",
        "Disallow: /players",
        "Disallow: /sources",
        "Disallow: /api/public/signals",
        "Disallow: /api/public/sources",
    ):
        assert blocked in body


def test_production_disables_openapi_docs():
    from app.main import openapi_kwargs
    assert openapi_kwargs("production") == {"docs_url": None, "redoc_url": None, "openapi_url": None}
    assert openapi_kwargs("development") == {}
    assert openapi_kwargs("test") == {}


def test_public_blog_sanitization_and_visibility(human):
    with Session.begin() as db:
        s_ok = Source(name="Approved RSS", url="https://example.com/rss", mode="rss", channel="official",
                      status="approved", proposed_by="seed", approved_by="kaz@feedmob.com", last_error="internal error")
        s_prop = Source(name="Proposed RSS", url="https://example.org/rss", mode="rss", channel="X",
                        status="proposed", proposed_by="agent@feedmob.com")
        db.add_all([s_ok, s_prop])
        db.flush()
        cand, _ = add_line(db, "https://example.com/cand-1", source_id=s_ok.id, title="TTD Ask Koa Shipped")
        cand.status = "candidate"
        cand.category = "buy_sell_agent"
        cand.maturity = "available"
        cand.players = ["The Trade Desk", "Dstillery"]
        cand.tags = ["CTV", "Ask Koa"]
        cand.summary_zh = "TTD 连接 Dstillery 实现投放中分钟级构建受众。"
        cand.summary_en = "TTD links Ask Koa with Dstillery for mid-campaign audiences."
        cand.angle_zh = "关注分钟级受众协同。"
        cand.angle_en = "Watch mid-flight audience collaboration."
        cand.evidence = "Ask Koa connects with DS-1 to build custom audiences in minutes."
        cand.raw_text = "SECRET_RAW_HTML_SHOULD_NOT_LEAK"
        cand.processing_error = "INTERNAL_TRACE_SHOULD_NOT_LEAK"
        cand.verification = "machine_source_grounded"

        raw_item, _ = add_line(db, "https://example.com/unverified-1", source_id=s_ok.id, title="Unverified Noise")
        raw_item.status = "needs_verification"
        dismissed, _ = add_line(db, "https://example.com/dismissed-1", source_id=s_ok.id, title="Dismissed Item")
        dismissed.status = "dismissed"
        cand_id, dis_id = cand.id, dismissed.id

    pub = human.post("/api/v1/posts", json={
        "slug": "ttd-koa-briefing",
        "title": "TTD 智能体进展",
        "title_en": "TTD Agentic Briefing",
        "excerpt": "摘要",
        "excerpt_en": "Excerpt",
        "content_md": "## 核心进展\n\n正文引用 [原文](https://example.com/cand-1)",
        "content_en_md": "## Highlights\n\nGrounded update.",
        "category": "buy_sell_agent",
        "players": ["The Trade Desk"],
        "source_item_ids": [cand_id, dis_id],
        "featured": True,
    })
    assert pub.status_code == 201, pub.text
    pub_data = pub.json()
    assert pub_data["status"] == "draft"

    # Draft is hidden even for authenticated blog views
    assert human.get("/api/public/posts").json()["total"] == 0
    assert human.get("/api/public/posts/ttd-koa-briefing").status_code == 404

    # Publish via human admin
    published = human.post(f"/api/v1/posts/{pub_data['id']}/publish", json={"version": pub_data["version"]})
    assert published.status_code == 200
    assert published.json()["status"] == "published"

    # Also create an unpublished draft
    draft2 = human.post("/api/v1/posts", json={
        "slug": "secret-draft",
        "title": "未发布草稿",
        "content_md": "草稿内容",
    }).json()
    assert draft2["status"] == "draft"

    # Authenticated operators can still read the internal signal directory
    sigs = human.get("/api/public/signals", params={"player": "dstillery", "maturity": "available"})
    assert sigs.status_code == 200 and sigs.json()["total"] == 1
    assert human.get("/api/public/sources").status_code == 200

    # Drop the session: published posts stay readable, signals/sources do not
    human.cookies.clear()
    human.headers.pop("X-CSRF-Token", None)
    ov = human.get("/api/public/overview")
    assert ov.status_code == 200
    body = ov.json()
    assert body["stats"]["published_posts"] == 1
    assert "verified_signals" not in body["stats"]
    assert "approved_sources" not in body["stats"]
    assert "tracked_players" not in body["stats"]
    assert "signals" not in body and "sources" not in body and "players" not in body
    assert len(body["posts"]) == 1 and body["posts"][0]["slug"] == "ttd-koa-briefing"

    raw_json = ov.text
    for forbidden in ("SECRET_RAW_HTML", "INTERNAL_TRACE", "kaz@feedmob.com", "internal error", "secret-draft", "Unverified Noise"):
        assert forbidden not in raw_json

    detail = human.get("/api/public/posts/ttd-koa-briefing")
    assert detail.status_code == 200
    djson = detail.json()
    assert len(djson["cited_signals"]) == 1  # dismissed item excluded
    assert djson["cited_signals"][0]["id"] == cand_id
    for forbidden in ("SECRET_RAW_HTML", "INTERNAL_TRACE", "internal error"):
        assert forbidden not in detail.text

    rss = human.get("/feed.xml")
    assert rss.status_code == 200
    assert "application/rss+xml" in rss.headers["content-type"]
    assert "TTD 智能体进展" in rss.text
    assert "secret-draft" not in rss.text

    llms = human.get("/llms.txt")
    assert llms.status_code == 200
    assert "text/plain" in llms.headers["content-type"]
    assert "ttd-koa-briefing.md?lang=en" in llms.text
    assert "secret-draft" not in llms.text

    md = human.get("/post/ttd-koa-briefing.md", params={"lang": "zh"})
    assert md.status_code == 200
    assert "text/markdown" in md.headers["content-type"]
    assert "# TTD 智能体进展" in md.text
    assert "https://example.com/cand-1" in md.text
    for forbidden in ("SECRET_RAW_HTML", "INTERNAL_TRACE", "internal error"):
        assert forbidden not in md.text
    assert human.get("/post/secret-draft.md").status_code == 404

    article_html = human.get("/post/ttd-koa-briefing", params={"lang": "en"}).text
    assert 'type="application/ld+json"' in article_html
    assert 'hreflang="x-default"' in article_html
    assert 'data-lang="zh"' in article_html and '<a href=' in article_html

    assert human.get("/api/public/signals").status_code == 401
    assert human.get("/api/public/sources").status_code == 401


def test_post_lifecycle_draft_from_items_and_human_only_publish(human, api_headers):
    with Session.begin() as db:
        cand, _ = add_line(db, "https://example.com/adcp-rc", title="AdCP 3.3 RC")
        cand.status = "candidate"
        cand.category = "protocol"
        cand.maturity = "release_candidate"
        cand.players = ["AdCP"]
        cand.summary_zh = "AdCP 3.3 RC 支持线下与程序化统一。"
        cand.summary_en = "AdCP 3.3 RC unifies offline and programmatic."
        cand.angle_zh = "协议层面关注。"
        cand.angle_en = "Protocol angle."
        cand.evidence = "AdCP 3.3.0-rc.0 brings scheduled and offline media."
        cand_id = cand.id

    draft_resp = human.post("/api/v1/posts/draft-from-items", json={
        "item_ids": [cand_id],
        "slug": "adcp-draft-1",
        "category": "protocol",
    })
    assert draft_resp.status_code == 201, draft_resp.text
    post = draft_resp.json()
    assert post["status"] == "draft"
    assert "AdCP 3.3 RC" in post["content_md"]
    assert post["source_item_ids"] == [cand_id]

    # API key cannot publish
    assert human.post(f"/api/v1/posts/{post['id']}/publish", json={"version": post["version"]}, headers=api_headers).status_code == 403

    # Stale version rejected with 409
    upd = human.patch(f"/api/v1/posts/{post['id']}", json={"version": post["version"], "title": "更新后的标题"}).json()
    assert upd["version"] == post["version"] + 1
    assert human.patch(f"/api/v1/posts/{post['id']}", json={"version": post["version"], "title": "旧版本"}).status_code == 409

    # Publish, soft-delete, restore resets to draft
    pub = human.post(f"/api/v1/posts/{post['id']}/publish", json={"version": upd["version"]}).json()
    assert pub["status"] == "published"
    deleted = human.post(f"/api/v1/posts/{post['id']}/delete", json={"version": pub["version"]}).json()
    assert deleted["deleted_at"] is not None
    restored = human.post(f"/api/v1/posts/{post['id']}/restore", json={"version": deleted["version"]}).json()
    assert restored["deleted_at"] is None and restored["status"] == "draft"


async def test_mcp_post_draft_tools_and_publish_guard(api_headers, human):
    server = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8001", "--no-access-log"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=os.environ.copy()
    )
    try:
        async with httpx.AsyncClient(trust_env=False) as probe:
            for _ in range(80):
                try:
                    if (await probe.get("http://localhost:8001/health")).status_code == 200:
                        break
                except httpx.ConnectError:
                    pass
                await asyncio.sleep(0.1)
            else:
                raise AssertionError("MCP test server failed to start")

        async with httpx2.AsyncClient(headers=api_headers, trust_env=False) as http:
            async with streamable_http_client("http://localhost:8001/mcp", http_client=http) as streams:
                async with ClientSession(*streams) as client:
                    await client.initialize()
                    tools = {t.name for t in (await client.list_tools()).tools}
                    assert {"list_posts", "get_post", "create_post_draft", "update_post_draft"} <= tools
                    assert not any("publish" in name for name in tools)

                    created = await client.call_tool("create_post_draft", {
                        "slug": "mcp-draft-article",
                        "title": "MCP 创建的草稿",
                        "content_md": "## 草稿\n\n待人工审阅。",
                        "category": "mcp_tools",
                    })
                    assert not created.is_error, created
                    p = created.structured_content
                    assert p["status"] == "draft"

                    updated = await client.call_tool("update_post_draft", {
                        "id": p["id"],
                        "version": p["version"],
                        "changes": {"excerpt": "补充导语"},
                    })
                    assert not updated.is_error
                    p2 = updated.structured_content

                    # Human publishes the post
                    pub = human.post(f"/api/v1/posts/{p2['id']}/publish", json={"version": p2["version"]})
                    assert pub.status_code == 200
                    p3 = pub.json()

                    # MCP cannot overwrite already-published post
                    blocked = await client.call_tool("update_post_draft", {
                        "id": p3["id"],
                        "version": p3["version"],
                        "changes": {"title": "企图篡改已发布文章"},
                    })
                    assert blocked.is_error
    finally:
        server.terminate()
        server.wait(timeout=10)


async def test_daily_llm_briefing_generation_and_schedule(monkeypatch):
    from datetime import datetime, timezone
    from sqlalchemy import select
    import app.pipeline as pipeline
    import app.worker as worker
    from app.config import config
    from app.models import Run, Settings, Usage
    from app.schemas import DailyBriefing

    for k, v in {
        "model_api_key": "test-key",
        "model_name": "test-model",
        "model_input_usd_per_million": 1.0,
        "model_output_usd_per_million": 2.0,
    }.items():
        monkeypatch.setattr(config(), k, v)

    with Session.begin() as db:
        cand, _ = add_line(db, "https://example.com/daily-1", title="Meta Ads MCP Workflow")
        cand.status = "candidate"
        cand.category = "mcp_tools"
        cand.maturity = "available"
        cand.players = ["Meta"]
        cand.summary_zh = "Meta 扩展广告 MCP 工作流，代理操作先进入 Ads Manager 草稿。"
        cand.summary_en = "Meta expanded Ads MCP workflows with draft staging in Ads Manager."
        cand.angle_zh = "关注人机共创审批。"
        cand.angle_en = "Watch human-in-the-loop staging."
        cand.evidence = "Agent-staged edits land as drafts in Ads Manager."
        cand_id = cand.id
        s = db.get(Settings, 1)
        s.data = {**s.data, "budget_confirmed": True, "daily_budget_usd": 1.0, "briefing_enabled": True, "briefing_hour": 10, "briefing_minute": 0, "briefing_auto_publish": True}

    monkeypatch.setattr(worker, "now", lambda: datetime(2026, 11, 26, 2, 0, tzinfo=timezone.utc))  # 10:00 BJT
    worker.schedule()
    worker.schedule()
    with Session() as db:
        runs = list(db.scalars(select(Run).where(Run.kind == "briefing")))
        assert len(runs) == 1
        run_id = runs[0].id

    brief = DailyBriefing(
        title="2026-11-26 智能体广告日报：Meta Ads MCP 落地草稿审批",
        title_en="Daily Briefing 2026-11-26: Meta Ads MCP Staging",
        excerpt="今日汇总 Meta Ads MCP 最新动态与审批机制。",
        excerpt_en="Today's briefing covers Meta Ads MCP workflow staging.",
        content_md="## 核心动态\n\nMeta 扩展了 [Meta Ads MCP Workflow](https://example.com/daily-1) 的广告工作流，并在后台保持草稿审批机制。",
        content_en_md="## Key Highlights\n\nMeta expanded [Meta Ads MCP Workflow](https://example.com/daily-1) with Ads Manager draft staging.",
        players=["Meta"],
        tags=["MCP", "Meta"],
        reading_minutes=3,
        cited_item_ids=[cand_id],
    )

    async def handler(request):
        return httpx.Response(200, json={
            "choices": [{"message": {"content": brief.model_dump_json()}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 300, "completion_tokens": 220},
        })

    original = httpx.AsyncClient
    monkeypatch.setattr(pipeline.httpx, "AsyncClient", lambda **kw: original(transport=httpx.MockTransport(handler), **kw))
    await pipeline.execute_run(run_id)

    with Session() as db:
        r = db.get(Run, run_id)
        assert r.state == "succeeded" and r.result["generated"] == 1
        post = db.scalar(select(BlogPost))
        assert post is not None and post.status == "published" and post.author_name == "FeedMob AI Daily"
        assert post.source_item_ids == [cand_id]
        u = db.scalar(select(Usage))
        assert u is not None and u.state == "succeeded" and u.input_tokens == 300

    # A second scheduled run on the same day skips cleanly without duplicating
    with Session.begin() as db:
        r2 = Run(kind="briefing", requested_by="scheduler", state="running", params={})
        db.add(r2)
        db.flush()
        r2_id = r2.id
    await pipeline.execute_run(r2_id)
    with Session() as db:
        assert db.get(Run, r2_id).result["skipped_reason"] == "already_generated_today"



def test_public_overview_last_updated_uses_newest_post_not_featured(client):
    from datetime import datetime, timezone
    with Session.begin() as db:
        db.add_all([
            BlogPost(slug="featured-old", title="Featured", status="published", featured=True,
                     published_at=datetime(2026, 11, 24, 9, tzinfo=timezone.utc)),
            BlogPost(slug="daily-new", title="Daily", status="published", author_name="FeedMob AI Daily",
                     published_at=datetime(2026, 12, 2, 2, tzinfo=timezone.utc)),
            BlogPost(slug="draft-newer", title="Draft", status="draft"),
        ])
    data = client.get("/api/public/overview").json()
    assert data["stats"]["published_posts"] == 2
    assert data["posts"][0]["slug"] == "featured-old"
    assert datetime.fromisoformat(data["stats"]["last_updated_at"]) == datetime(2026, 12, 2, 2, tzinfo=timezone.utc)


def test_editorial_draft_does_not_duplicate_chinese_in_english_fields(human):
    with Session.begin() as db:
        signal, _ = add_line(db, "https://example.com/field-test", title="广告测试原文")
        signal.summary_zh = "原文只有中文摘要。"
        signal_id = signal.id
    def draft(slug):
        response = human.post("/api/v1/posts/draft-from-items", json={"item_ids": [signal_id], "slug": slug})
        assert response.status_code == 201
        return response.json()
    missing = draft("missing-en")
    assert missing["title_en"] == missing["excerpt_en"] == missing["content_en_md"] == ""
    assert "原文只有中文摘要" in missing["content_md"]
    with Session.begin() as db:
        signal = db.get(Item, signal_id)
        signal.summary_en = "A field test of ad delivery."
        signal.evidence = "原始引文。"
    translated = draft("with-en")
    assert translated["title_en"] == translated["excerpt_en"] == "A field test of ad delivery."
    assert "广告测试原文" not in translated["content_en_md"]
    assert "**Original quotation**: 原始引文。" in translated["content_en_md"]
