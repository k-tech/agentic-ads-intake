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
REAL_CLIENT = httpx.AsyncClient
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
        assert send(client, api_headers, rec("views", {"views": n, "start": "2026-12-23", "end": "2026-12-23"}, ref="2026-12-23")).json() == {"saved": 1, "removed": 0}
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
    sites = {d["domain"]: d for d in body["competitors"]["sites"]}
    assert "ppc.land" not in sites                                          # only the one-sentence search says who covers the same ground
    assert sites["github.com"] == {"domain": "github.com", "peer": False, "seen": 1, "ahead": 1, "cited": 0, "score": 0.9}
    assert sites["e0.com"]["peer"] and "e9.com" not in sites and body["competitors"]["total"] == 10     # past the tenth result does not count
    assert r["similar"]["rank"] == 12 and len(r["similar"]["results"]) == 10 and not any(x["own"] or x["new"] for x in r["similar"]["results"])
    assert r["search"]["question"]["top"] == {"url": "https://ppc.land/a", "title": q[0]["title"]}


def test_newest_search_wins_and_history_is_kept(client, posts, api_headers):
    old, new = now() - timedelta(days=7), now()
    send(client, api_headers,
         rec("search", {"query": "q", "results": results(f"{SITE}/post/{TOPIC}")}, engine="tavily", variant="question", ref="new", at=new),
         rec("search", {"query": "q", "results": results("https://a.com")}, engine="tavily", variant="question", ref="old", at=old))
    assert row(client, api_headers)[0]["search"]["question"]["rank"] == 1
    d = client.get(f"/api/v1/performance/{TOPIC}", headers=api_headers).json()
    assert [(h["rank"], h["total"]) for h in d["history"]] == [(1, 1), (None, 1)] and d["search"]["question"]["rank"] == 1


def test_pages_that_turned_up_since_the_last_search_are_marked(client, posts, api_headers):
    old = rec("search", {"query": "s", "results": results("https://a.com/1/", "https://b.com")}, engine="tavily", variant="summary", ref="old", at=now() - timedelta(days=7))
    send(client, api_headers, old, rec("search", {"query": "s", "results": results("https://a.com/1", "https://a.com/2", f"{SITE}/post/{TOPIC}")}, engine="tavily", variant="summary", ref="new"),
         rec("search", {"query": "q", "results": results("https://q.com")}, engine="tavily", variant="question", ref="q", at=now() - timedelta(days=3)))
    r, body = row(client, api_headers)
    assert [(x["domain"], x["own"], x["new"]) for x in r["similar"]["results"]] == [("a.com", False, False), ("a.com", False, True), ("agentic-ads.techmob.net", True, True)]
    assert r["similar"]["previous_at"] and [(d["domain"], d["seen"], d["ahead"], d["score"]) for d in body["competitors"]["sites"]] == [("a.com", 1, 1, 0.9)]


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
    assert body["competitors"]["sites"] == [{"domain": "ppc.land", "peer": True, "seen": 0, "ahead": 0, "cited": 2, "score": None}]
    assert r["cited_instead"] == other["cited_instead"] == ["ppc.land"]
    send(client, api_headers, rec("answer", {"question": "q", "sources": theirs}, engine="copilot"))
    assert row(client, api_headers)[1]["competitors"]["sites"][0]["cited"] == 2          # a second answer about the same article adds nothing


def test_a_retracted_answer_stops_counting(client, posts, api_headers):
    ours = {"question": "q", "sources": [f"{SITE}/post/{TOPIC}"]}
    send(client, api_headers, rec("answer", ours, engine="claude", ref="wrong"), rec("answer", ours, engine="claude", ref="again"))
    r = client.post("/api/v1/performance/records", headers=api_headers, json={"remove": [f"answer:claude::{TOPIC}:wrong", "answer:claude::x:none"]})
    assert r.json() == {"saved": 0, "removed": 1}
    assert row(client, api_headers)[0]["answers"]["claude"]["asked"] == 1
    assert client.post("/api/v1/performance/records", headers=api_headers, json={}).status_code == 422


def test_withheld_question_is_not_searched_and_log_gaps_are_named(client, posts, api_headers, keys, monkeypatch):
    monkeypatch.setattr(config(), "gsc_service_account_b64", "")
    send(client, api_headers, rec("prompt", {"question": "[withheld]", "summary": "S"}, ref="current"),
         *[rec("views", {"views": 1, "start": d, "end": d}, ref=d) for d in ("2026-12-23", "2026-12-26")])
    asked = []
    outside(monkeypatch, lambda req: asked.append(json.loads(req.content)["query"]) or httpx.Response(200, json={"results": []}))
    asyncio.run(performance.collect())
    assert asked == ["S"]
    r, body = row(client, api_headers)
    assert body["uncounted_days"] == ["2026-12-24", "2026-12-25"] and body["site"] == "agentic-ads.techmob.net"
    assert r["views"]["views"] == 2 and r["search"]["question"] is None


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


def test_an_empty_first_sync_keeps_the_figures_typed_in(client, posts, api_headers):
    sync = rec("sync", {"start": "2026-11-01", "end": "2026-12-26"}, slug="", engine="gsc", ref="exposure")
    send(client, api_headers, sync)
    r, body = row(client, api_headers)
    assert body["exposure_source"] == "daily" and r["exposure"] is None
    send(client, api_headers, rec("exposure", {"impressions": 8, "clicks": 0, "start": "2026-12-03", "end": "2026-12-23"}, engine="google_ai", variant="manual"))
    r, body = row(client, api_headers)
    assert body["exposure_source"] == "manual" and r["exposure"]["impressions"] == 8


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
    monkeypatch.setattr(performance.httpx, "AsyncClient", lambda **kw: REAL_CLIENT(transport=httpx.MockTransport(handler), **kw))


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
    assert asyncio.run(performance.collect()) == {"search_failed": 1, "search_error": "HTTP 432", "search_console_failed": 1, "search_console_error": "HTTP 403"}
    assert hits.count("api.tavily.com") == 1                                             # stop at once when the quota is gone
    assert row(client, api_headers)[0]["search"]["question"] is None


def test_one_bad_answer_does_not_block_the_rest_and_an_outage_stops_the_day(client, posts, api_headers, keys, monkeypatch):
    monkeypatch.setattr(config(), "gsc_service_account_b64", "")
    slugs = (TOPIC, DAILY, "top-ad-exchanges")
    send(client, api_headers, *[rec("prompt", {"question": f"Q {s}", "summary": f"S {s}"}, slug=s, ref="current") for s in slugs])

    def one_bad(req):
        q = json.loads(req.content)["query"]
        if q == f"Q {DAILY}":
            return httpx.Response(200, json={"results": [{"url": "https://long.com/" + "x" * 3000, "score": 0.9}, {"url": f"{SITE}/post/{DAILY}", "score": 0.8}]})
        return httpx.Response(200, json={"results": "nonsense"} if q == f"S {DAILY}" else {"results": []})
    outside(monkeypatch, one_bad)
    assert asyncio.run(performance.collect()) == {"searched": 5, "search_failed": 1, "search_error": "TypeError"}
    assert row(client, api_headers, DAILY)[0]["search"]["question"]["rank"] == 2          # the long URL is cut, its place is kept
    with Session.begin() as db:
        db.query(PerformanceRecord).filter(PerformanceRecord.kind == "search").delete()
    hits = []

    def down(req):
        hits.append(1)
        raise httpx.ConnectError("no route")
    outside(monkeypatch, down)
    assert asyncio.run(performance.collect()) == {"search_failed": 3, "search_error": "ConnectError"} and len(hits) == 3


def test_search_waits_once_when_rate_limited(client, posts, api_headers, keys, monkeypatch):
    monkeypatch.setattr(config(), "gsc_service_account_b64", "")
    send(client, api_headers, rec("prompt", {"question": "Q"}, ref="current"))
    codes = [429, 200]
    outside(monkeypatch, lambda req: httpx.Response(codes.pop(0), json={"results": []}))
    assert asyncio.run(performance.collect()) == {"searched": 1} and codes == []


def test_exposure_sync_catches_up_after_a_long_break(client, posts, api_headers, keys, monkeypatch):
    monkeypatch.setattr(config(), "tavily_api_key", "")
    asked = []

    def handler(req):
        body = json.loads(req.content)
        if "searchAnalytics" in str(req.url):
            asked.append(body["startDate"])
            return httpx.Response(200, json={"rows": []})
        return httpx.Response(200, json={"inspectionResult": {"indexStatusResult": {"verdict": "PASS"}}})
    outside(monkeypatch, handler)
    asyncio.run(performance.collect())
    ended = (now() - timedelta(days=30)).date()
    with Session.begin() as db:
        sync = db.scalar(select(PerformanceRecord).where(PerformanceRecord.engine == "gsc"))
        sync.data = {**sync.data, "end": ended.isoformat()}
    asyncio.run(performance.collect())
    assert asked == ["2026-11-01", (ended - timedelta(days=10)).isoformat()]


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
