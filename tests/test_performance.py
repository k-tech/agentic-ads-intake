"""Article performance: ingest rules, the overview the admin page reads, and the worker's daily collection."""
import asyncio
import base64
import json
from datetime import datetime, timedelta, timezone

import httpx
import pytest
from sqlalchemy import func, select

from app import performance, worker
from app.config import config
from app.models import BlogPost, PerformanceRecord, Run, Session, now

SITE = "https://agentic-ads.techmob.net"
TOPIC, DAILY = "what-is-an-ads-mcp-server", "daily-briefing-2026-12-10"


@pytest.fixture
def posts():
    with Session.begin() as db:
        for slug, days in ((TOPIC, 20), (DAILY, 10), ("top-ad-exchanges", 30)):
            db.add(BlogPost(slug=slug, title=f"标题 {slug}", title_en=f"Title {slug}", content_md="正文" * 50, content_en_md="Body text. " * 50,
                            status="published", published_at=now() - timedelta(days=days)))
        db.add(BlogPost(slug="a-draft", title="草稿", status="draft"))


def rec(kind, data, slug=TOPIC, engine="", variant="", ref="r1", at=None):
    return {"kind": kind, "engine": engine, "variant": variant, "slug": slug, "ref": ref,
            "measured_at": (at or now()).isoformat(), "data": data}


def results(*urls, top=0.9):
    return [{"url": u, "title": u, "score": round(top - i / 100, 3)} for i, u in enumerate(urls)]


def send(client, headers, *records):
    return client.post("/api/v1/performance/records", headers=headers, json={"records": list(records)})


def row(client, headers, slug=TOPIC):
    body = client.get("/api/v1/performance", headers=headers).json()
    return next(r for r in body["rows"] if r["slug"] == slug), body


def test_requires_login_and_write_scope(client, posts, human):
    assert human.get("/api/v1/performance").status_code == 200
    token = human.post("/api/v1/keys", json={"name": "reader", "scope": "read"}).json()["token"]
    human.cookies.clear()
    human.headers = {}
    assert client.get("/api/v1/performance").status_code == 401
    reader = {"Authorization": f"Bearer {token}"}
    assert client.get("/api/v1/performance", headers=reader).status_code == 200
    assert send(client, reader, rec("views", {"views": 1, "start": "2026-12-23", "end": "2026-12-23"})).status_code == 403


def test_empty_overview_distinguishes_missing_from_zero(client, posts, api_headers):
    r, body = row(client, api_headers)
    assert [x["slug"] for x in body["rows"]] == [DAILY, TOPIC, "top-ad-exchanges"]      # newest first, drafts excluded
    assert (r["views"], r["exposure"], r["index"], r["answers"], r["cited_by"]) == (None, None, {}, {}, [])
    assert r["search"] == {"question": None, "summary": None}
    assert body["exposure_source"] is None and body["server_jobs"] == {"tavily": False, "gsc": False}


def test_same_measurement_replaces_instead_of_adding(client, posts, api_headers):
    for n in (3, 5):
        assert send(client, api_headers, rec("views", {"views": n, "start": "2026-12-23", "end": "2026-12-23"}, ref="2026-12-23")).json() == {"saved": 1}
    send(client, api_headers, rec("views", {"views": 0, "start": "2026-12-24", "end": "2026-12-24"}, ref="2026-12-24"))
    assert row(client, api_headers)[0]["views"] == {"views": 5, "start": "2026-12-23", "end": "2026-12-24"}


@pytest.mark.parametrize("bad, status", [
    (rec("views", {"views": 1, "start": "2026-12-23", "end": "2026-12-23"}, slug="nope"), 422),
    (rec("views", {"impressions": 1}), 422),
    (rec("views", {"views": -1, "start": "2026-12-23", "end": "2026-12-23"}), 422),
    (rec("search", {"query": "q", "results": results(*[f"https://e{i}.com" for i in range(21)])}), 422),
    (rec("prompt", {"question": "q"}, slug=""), 422),
])
def test_bad_records_are_refused_whole(client, posts, api_headers, bad, status):
    good = rec("views", {"views": 1, "start": "2026-12-23", "end": "2026-12-23"})
    assert send(client, api_headers, good, bad).status_code == status
    with Session() as db:
        assert db.scalar(select(func.count()).select_from(PerformanceRecord)) == 0


def test_rank_similarity_and_competitors(client, posts, api_headers):
    q = results("https://ppc.land/a", "https://www.ppc.land/b", f"{SITE}/post/{TOPIC}?lang=en", "https://github.com/x")
    s = results("https://github.com/x", *[f"https://e{i}.com/" for i in range(10)], f"{SITE}/post/{TOPIC}.md")
    other = results(f"{SITE}/post/{TOPIC}", "https://ppc.land/c")            # another article of ours ranks, not the target
    send(client, api_headers, rec("search", {"query": "q", "results": q}, engine="tavily", variant="question"),
         rec("search", {"query": "s", "results": s}, engine="tavily", variant="summary"),
         rec("search", {"query": "o", "results": other}, slug="top-ad-exchanges", engine="tavily", variant="question"))
    r, body = row(client, api_headers)
    assert (r["search"]["question"]["rank"], r["search"]["question"]["score"], r["search"]["question"]["top_score"]) == (3, 0.88, 0.9)
    assert r["search"]["question"]["top_domain"] == "ppc.land" and r["search"]["summary"]["rank"] == 12
    assert row(client, api_headers, "top-ad-exchanges")[0]["search"]["question"]["rank"] is None
    c = body["competitors"]["search"]["question"]
    assert (c["asked"], c["own_top10"], c["own_first"]) == (2, 1, 0)
    assert c["domains"] == [{"domain": "ppc.land", "top10": 2, "ahead": 1}, {"domain": "github.com", "top10": 1, "ahead": 0}]
    assert body["competitors"]["search"]["summary"]["own_top10"] == 0        # found at 12, so not in the top ten


def test_newest_search_wins_and_history_is_kept(client, posts, api_headers):
    old, new = now() - timedelta(days=7), now()
    send(client, api_headers,
         rec("search", {"query": "q", "results": results(f"{SITE}/post/{TOPIC}")}, engine="tavily", variant="question", ref="new", at=new),
         rec("search", {"query": "q", "results": results("https://a.com")}, engine="tavily", variant="question", ref="old", at=old))
    assert row(client, api_headers)[0]["search"]["question"]["rank"] == 1
    d = client.get(f"/api/v1/performance/{TOPIC}", headers=api_headers).json()
    assert [(h["rank"], h["total"]) for h in d["history"]] == [(1, 1), (None, 1)] and d["search"]["question"]["rank"] == 1


def test_citation_counts_use_the_last_four_weeks(client, posts, api_headers):
    ours, theirs = [f"{SITE}/post/{TOPIC}?lang=en", "https://ppc.land/a"], ["https://ppc.land/a", f"{SITE}/llms.txt"]
    answers = [rec("answer", {"question": "q", "sources": ours if i == 0 else theirs, "seen": ours}, engine="claude", ref=f"n{i}") for i in range(3)]
    answers.append(rec("answer", {"question": "q", "sources": ours}, engine="claude", ref="old", at=now() - timedelta(days=40)))
    answers.append(rec("answer", {"question": "other", "sources": ours}, slug="top-ad-exchanges", engine="muse"))
    send(client, api_headers, *answers, rec("citation", {"question": "q"}, slug=TOPIC, engine="gemini"))
    r, body = row(client, api_headers)
    claude = r["answers"]["claude"]
    assert (claude["asked"], claude["cited"], claude["asked_window"], claude["cited_window"]) == (4, 2, 3, 1)   # "seen" is not a citation
    assert r["cited_by"] == ["claude", "gemini", "muse"] and "muse" not in r["answers"]
    assert body["window"] == {"days": 28, "full": 24}
    other = row(client, api_headers, "top-ad-exchanges")[0]
    assert other["answers"]["muse"]["cited"] == 0 and other["cited_by"] == []            # it cited us, but not this article
    d = client.get(f"/api/v1/performance/{TOPIC}", headers=api_headers).json()
    assert [a["engine"] for a in d["answers"] if a.get("other_question")] == ["muse"]
    assert body["competitors"]["answers"]["muse"] == {"asked": 1, "own": 1, "domains": [{"domain": "ppc.land", "answers": 1}]}


def test_api_exposure_replaces_figures_typed_in_by_hand(client, posts, api_headers):
    manual = rec("exposure", {"impressions": 8, "clicks": 0, "start": "2026-12-03", "end": "2026-12-23"}, engine="google_ai", variant="manual")
    send(client, api_headers, manual)
    r, body = row(client, api_headers)
    assert r["exposure"]["impressions"] == 8 and body["exposure_source"] == "manual"
    send(client, api_headers, rec("exposure", {"impressions": 2, "clicks": 1, "start": "2026-12-22", "end": "2026-12-22"}, engine="google_ai", variant="daily", ref="2026-12-22"),
         rec("sync", {"start": "2026-11-01", "end": "2026-12-26"}, slug="", engine="gsc", ref="exposure"))
    r, body = row(client, api_headers)
    assert (r["exposure"]["impressions"], r["exposure"]["clicks"], body["exposure_source"]) == (2, 1, "daily")
    assert r["exposure"]["other_days"] == 2 and body["self_test_days"] == []
    send(client, api_headers, rec("sync", {"start": "2026-12-22", "end": "2026-12-22"}, slug="", engine="google_self_test", ref="2026-12-22"))
    r, body = row(client, api_headers)
    assert (r["exposure"]["impressions"], r["exposure"]["other_days"], body["self_test_days"]) == (2, 0, ["2026-12-22"])


def test_unknown_article_detail_is_404(client, posts, api_headers):
    assert client.get("/api/v1/performance/nope", headers=api_headers).status_code == 404


# ---------- worker ----------

@pytest.fixture
def keys(monkeypatch):
    monkeypatch.setattr(config(), "tavily_api_key", "test-key")
    monkeypatch.setattr(config(), "gsc_service_account_b64", base64.b64encode(json.dumps({"x": 1}).encode()).decode())
    monkeypatch.setattr(performance, "gsc_token", lambda: "token")
    real_sleep = asyncio.sleep
    monkeypatch.setattr(performance.asyncio, "sleep", lambda s: real_sleep(0))


def outside(monkeypatch, handler):
    real = httpx.AsyncClient
    monkeypatch.setattr(performance.httpx, "AsyncClient", lambda **kw: real(transport=httpx.MockTransport(handler), **kw))


def test_worker_collects_what_is_due_and_not_again(client, posts, api_headers, keys, monkeypatch):
    send(client, api_headers, *[rec("prompt", {"summary": f"S {s}", "question": f"Q {s}"}, slug=s, ref="current") for s in (TOPIC, DAILY)])
    calls = []

    def handler(req):
        calls.append((req.url.path, json.loads(req.content)))
        body = calls[-1][1]
        if req.url.host == "api.tavily.com":
            return httpx.Response(200, json={"results": results(f"{SITE}/post/{TOPIC}", "https://ppc.land/")})
        if "searchAnalytics" in str(req.url):
            assert body["scope"] == "generativeAi" and "https%3A%2F%2Fagentic-ads.techmob.net%2F" in str(req.url)
            return httpx.Response(200, json={"rows": [{"keys": ["2026-12-22", f"{SITE}/post/{TOPIC}?lang={lang}"], "impressions": 2, "clicks": 0} for lang in ("en", "zh")]})
        ok = "lang=en" in body["inspectionUrl"]
        return httpx.Response(200, json={"inspectionResult": {"indexStatusResult": {"verdict": "PASS" if ok else "NEUTRAL", "coverageState": "Crawled - currently not indexed"}}})
    outside(monkeypatch, handler)
    assert asyncio.run(performance.collect()) == {"searched": 4, "exposure_rows": 1, "inspected": 3}
    r, body = row(client, api_headers)
    assert r["search"]["summary"]["rank"] == 1 and r["exposure"]["impressions"] == 4
    assert r["index"]["google"]["pages"] == {"en": True, "zh": False} and r["index"]["google"]["found"] is True
    assert body["server_jobs"] == {"tavily": True, "gsc": True} and body["exposure_source"] == "daily"
    calls.clear()
    assert asyncio.run(performance.collect()) == {"exposure_rows": 1}                    # searched and inspected today already
    with Session.begin() as db:
        for x in db.scalars(select(PerformanceRecord).where(PerformanceRecord.kind == "search")):
            x.measured_at -= timedelta(days=8)
    assert asyncio.run(performance.collect())["searched"] == 2                           # the daily brief is searched only once


def test_quota_or_permission_failure_is_reported_and_keeps_old_data(client, posts, api_headers, keys, monkeypatch):
    send(client, api_headers, *[rec("prompt", {"question": f"Q {s}"}, slug=s, ref="current") for s in (TOPIC, DAILY)])
    hits = []
    outside(monkeypatch, lambda req: hits.append(req.url.host) or httpx.Response(432 if "tavily" in req.url.host else 403, json={}))
    assert asyncio.run(performance.collect()) == {"search_failed": 1, "search_console_failed": 1}
    assert hits.count("api.tavily.com") == 1                                             # stop at once when the quota is gone
    assert row(client, api_headers)[0]["search"]["question"] is None


def test_schedule_runs_without_model_budget_only_when_configured(monkeypatch):
    clock = datetime(2026, 12, 27, 2, 0, tzinfo=timezone.utc)                            # 10:00 in Beijing
    monkeypatch.setattr(worker, "now", lambda: clock)

    def kinds():
        with Session() as db:
            return list(db.scalars(select(Run.kind)))
    worker.schedule()
    assert kinds() == []
    monkeypatch.setattr(config(), "tavily_api_key", "test-key")
    worker.schedule()
    worker.schedule()
    assert kinds() == ["performance"]
