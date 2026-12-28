"""Per-article performance: page views, search rank and competitors, index status, Google AI exposure, AI citations.

Records arrive two ways: posted by an authorised client (POST /api/v1/performance/records), or collected by the
worker once a day when a Tavily key and/or a Search Console service account is configured. Reading never calls out.
"""
import asyncio
import base64
import json
import logging
import re
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urlsplit
from uuid import uuid4
from zoneinfo import ZoneInfo

import httpx
from fastapi import HTTPException
from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import distinct_on, insert

from app.auth import principal, require_write
from app.blog_seo import article_urls
from app.config import config
from app.models import Audit, BlogPost, PerformanceRecord, Session, now
from app.schemas import PerformanceBatch, PerformanceInput

log = logging.getLogger(__name__)

TOP = 10                # "in the top 10" and "ahead of us" are both counted over the first ten results
WINDOW_DAYS = 28        # an article's citation count covers the last four weeks
FULL_SAMPLE = 24        # answers needed inside the window before a count is read as a result
SEARCH_EVERY_DAYS = 7
LISTED = 30              # competitor sites listed by each measure
# The source of the news, or a place anyone can post: worth knowing, but not a publisher we compete with. Subdomains included.
NOT_PEERS = ("iabtechlab.com", "iabtechlab.github.io", "iab.com", "iabuk.com", "google.com", "amazon.com", "tiktok.com", "facebook.com", "meta.com",
             "microsoft.com", "openai.com", "thetradedesk.com", "yahooinc.com", "adcontextprotocol.org", "supermetrics.com", "pubmatic.com",
             "pubmatic.co.jp", "viantinc.com", "tavily.com", "github.com", "linkedin.com", "youtube.com", "medium.com", "dev.to", "threads.com",
             "reddit.com", "x.com", "instagram.com", "yahoo.com")
GIVE_UP_AFTER = 3       # failures in a row before the day's searches stop, so an outage cannot hold up the queue
WITHHELD = "[withheld]" # sent instead of a question the client must not disclose; the page explains it
TAVILY_URL = "https://api.tavily.com/search"
GSC_SCOPE = "https://www.googleapis.com/auth/webmasters.readonly"
GSC_API = "https://searchconsole.googleapis.com"
BEIJING = ZoneInfo("Asia/Shanghai")
POST_PATH = re.compile(r"^/post/([a-z0-9-]+)(?:\.md)?/?$")


def site():
    return config().performance_site_url.rstrip("/")


def host(url):
    try:
        return (urlsplit(url).hostname or "").removeprefix("www.")
    except ValueError:
        return ""


def own_slug(url):
    """Slug when the URL is one of our article pages (either language, or its .md copy), else None."""
    if host(url) != host(site()):
        return None
    match = POST_PATH.match(urlsplit(url).path)
    return match[1] if match else None


def is_daily(slug):
    return slug.startswith("daily-briefing")


def enrich(kind, slug, data):
    """Derive ranks and citations here, so every client and the worker follow the same rules."""
    if kind == "search":
        results = data["results"]
        rank = next((i for i, r in enumerate(results, 1) if own_slug(r["url"]) == slug), None)
        data["rank"] = rank
        data["site_rank"] = next((i for i, r in enumerate(results, 1) if host(r["url"]) == host(site())), None)
        data["score"] = results[rank - 1]["score"] if rank else None
        data["top_score"] = results[0]["score"] if results else None
        data["top_domain"] = host(results[0]["url"]) if results else None
    elif kind == "answer":
        data["cited"] = sorted({s for s in map(own_slug, data["sources"]) if s})
    return data


def store(db, records: list[PerformanceInput], actor):
    """Upsert by natural key: sending the same measurement again replaces it instead of counting it twice."""
    rows = {}
    for r in records:
        key = ":".join((r.kind, r.engine, r.variant, r.slug, r.ref))
        rows[key] = {"id": str(uuid4()), "key": key, "kind": r.kind, "engine": r.engine, "variant": r.variant,
                     "slug": r.slug, "measured_at": r.measured_at, "reported_by": actor, "updated_at": now(),
                     "data": enrich(r.kind, r.slug, r.data.model_dump())}
    if rows:
        stmt = insert(PerformanceRecord).values(list(rows.values()))
        db.execute(stmt.on_conflict_do_update(index_elements=["key"], set_={
            c: stmt.excluded[c] for c in ("measured_at", "reported_by", "updated_at", "data")}))
    return len(rows)


def ingest(db, body: PerformanceBatch):
    p = require_write()
    if not body.records and not body.remove:
        raise HTTPException(422, "没有要写入或删除的记录")
    known = set(db.scalars(select(BlogPost.slug)))
    unknown = sorted({r.slug for r in body.records if r.slug and r.slug not in known})
    if unknown:
        raise HTTPException(422, "没有这些文章：" + "、".join(unknown[:10]))
    removed = db.execute(delete(PerformanceRecord).where(PerformanceRecord.key.in_(body.remove))).rowcount if body.remove else 0
    saved = store(db, body.records, p.actor)
    db.add(Audit(actor=p.actor, action="performance.import", entity_id="performance",
                 snapshot={"records": saved, "removed": removed, "kinds": dict(Counter(r.kind for r in body.records))}))
    return {"saved": saved, "removed": removed}


# ---------- reading ----------

def published(db):
    return db.execute(select(BlogPost.slug, BlogPost.title, BlogPost.title_en, BlogPost.published_at).where(
        BlogPost.status == "published", BlogPost.deleted_at.is_(None)).order_by(BlogPost.published_at.desc().nullslast(), BlogPost.slug)).all()


def latest(db, *kinds):
    """Newest record of each kind/engine/variant/article."""
    P = PerformanceRecord
    return list(db.scalars(select(P).ext(distinct_on(P.kind, P.engine, P.variant, P.slug)).where(P.kind.in_(kinds))
                           .order_by(P.kind, P.engine, P.variant, P.slug, P.measured_at.desc())))


def exposure_variant(db):
    """Figures typed in from the Search Console page are dropped once the API delivers its own; an empty first answer does not count."""
    P = PerformanceRecord
    have = set(db.scalars(select(P.variant).where(P.kind == "exposure").distinct()))
    synced = db.scalar(select(P.id).where(P.kind == "sync", P.engine == "gsc").limit(1))
    return "daily" if "daily" in have or (synced and "manual" not in have) else "manual"


def self_test_days(db):
    """Our own scripts ask Google too. The client reports the days they did, as Pacific dates like Google's."""
    P = PerformanceRecord
    return sorted(db.scalars(select(P.data["start"].as_string()).where(P.kind == "sync", P.engine == "google_self_test")))


def is_peer(domain):
    return not any(domain == n or domain.endswith("." + n) for n in NOT_PEERS)


def similar_pages(db, live):
    """Who else covers the same ground: the first ten results for each article summed up in one sentence.

    A page is new when the search before that one, for the same article, did not return it at all.
    """
    P = PerformanceRecord
    base = select(P).ext(distinct_on(P.slug)).where(P.kind == "search", P.engine == "tavily", P.variant == "summary").order_by(P.slug, P.measured_at.desc())
    current = {r.slug: r for r in db.scalars(base) if r.slug in live}
    before = {r.slug: r for r in db.scalars(base.where(P.id.not_in([r.id for r in current.values()])))}
    out = {}
    for slug, r in current.items():
        old = before.get(slug)
        known = {x["url"].rstrip("/") for x in old.data["results"]} if old else None
        out[slug] = {"query": r.data["query"], "rank": r.data["rank"], "total": len(r.data["results"]), "measured_at": r.measured_at, "previous_at": old and old.measured_at,
                     "results": [{"url": x["url"], "title": x["title"], "score": x.get("score"), "domain": host(x["url"]), "own": own_slug(x["url"]) == slug,
                                  "new": known is not None and x["url"].rstrip("/") not in known} for x in r.data["results"][:TOP]]}
    return out


def competitors(similar, answers, live):
    """Other sites, counted in articles of ours: on how many they cover the same ground, rank above us, and are cited by AI for the reader question."""
    ours, seen, ahead, cited = host(site()), defaultdict(dict), Counter(), defaultdict(set)
    for slug, s in similar.items():
        first = next((i for i, x in enumerate(s["results"]) if x["domain"] == ours), TOP)
        best = {}
        for i, x in enumerate(s["results"]):
            if x["domain"] and x["domain"] != ours:
                best.setdefault(x["domain"], (i, x["score"]))
        for d, (i, score) in best.items():
            seen[d][slug] = score
            ahead[d] += i < first
    for a in answers:
        if a.slug in live:
            for d in {host(u) for u in a.data["sources"]} - {"", ours}:
                cited[d].add(a.slug)

    def line(d):
        scores = [x for x in seen.get(d, {}).values() if x is not None]
        return {"domain": d, "peer": is_peer(d), "seen": len(seen.get(d, ())), "ahead": ahead[d], "cited": len(cited.get(d, ())),
                "score": round(sum(scores) / len(scores), 2) if scores else None}

    order = lambda d: (-len(seen.get(d, ())), -ahead[d], -len(cited.get(d, ())), d)
    listed = set(sorted(seen, key=order)[:LISTED]) | set(sorted(cited, key=lambda d: (-len(cited[d]), d))[:LISTED])
    return {"total": len(seen), "sites": [line(d) for d in sorted(listed, key=order)]}


def cited_instead(answers):
    """The sites AI answers to one article's question cite most, ours left out."""
    out = defaultdict(Counter)
    for a in answers:
        out[a.slug].update({host(u) for u in a.data["sources"]} - {"", host(site())})
    return {slug: [d for d, _ in sorted(count.items(), key=lambda x: (-x[1], x[0]))[:3]] for slug, count in out.items()}


def answer_counts(db):
    """asked/cited per engine and article, for all time and for the last four weeks. Sources are not loaded."""
    P = PerformanceRecord
    # Whole Beijing days: a run that starts a few minutes later than four weeks ago must not drop out of the count.
    since = now().astimezone(BEIJING).replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=WINDOW_DAYS)
    tally = defaultdict(lambda: {"asked": 0, "cited": 0, "asked_window": 0, "cited_window": 0, "last": None})
    by = defaultdict(set)
    for engine, slug, at, cited in db.execute(select(P.engine, P.slug, P.measured_at, P.data["cited"]).where(P.kind == "answer")):
        t = tally[slug, engine]
        hit, recent = slug in cited, at >= since
        t["asked"] += 1
        t["cited"] += hit
        t["asked_window"] += recent
        t["cited_window"] += recent and hit
        t["last"] = max(t["last"] or at, at)
        for s in cited:            # an answer to one article's question can cite another article of ours
            by[s].add(engine)
    for engine, slug in db.execute(select(P.engine, P.slug).where(P.kind == "citation").distinct()):
        by[slug].add(engine)
    return tally, by


def totals(db, kind, fields, *where):
    P = PerformanceRecord
    q = select(P.slug, *(func.sum(P.data[f].as_integer()) for f in fields), func.min(P.data["start"].as_string()),
               func.max(P.data["end"].as_string())).where(P.kind == kind, *where).group_by(P.slug)
    return {r[0]: dict(zip((*fields, "start", "end"), r[1:])) for r in db.execute(q)}


def uncounted_days(db):
    """Days inside the page-view period for which nothing was sent: the client skips days with a gap in the access log."""
    P = PerformanceRecord
    days = sorted(set(db.scalars(select(P.data["start"].as_string()).where(P.kind == "views"))))
    if not days:
        return []
    first, last = date.fromisoformat(days[0]), date.fromisoformat(days[-1])
    return [d for i in range((last - first).days) if (d := (first + timedelta(days=i)).isoformat()) not in days]


def overview(db):
    principal()
    P = PerformanceRecord
    posts = published(db)
    live = {p.slug for p in posts}
    newest = latest(db, "search", "index", "prompt")
    find = {(r.kind, r.engine, r.variant, r.slug): r for r in newest}
    engines = sorted({r.engine for r in newest if r.kind == "index"})
    views = totals(db, "views", ("views",))
    variant = exposure_variant(db)
    exposure = totals(db, "exposure", ("impressions", "clicks"), P.variant == variant)
    self_days = self_test_days(db)
    if variant == "daily":
        others = totals(db, "exposure", ("impressions",), P.variant == variant, P.data["start"].as_string().not_in(self_days))
        for slug, x in exposure.items():
            x["other_days"] = others.get(slug, {}).get("impressions", 0)
    tally, by = answer_counts(db)
    ask = sorted({e for _, e in tally})
    answers = latest(db, "answer")
    instead = cited_instead(answers)
    similar = similar_pages(db, live)

    def question(slug):
        text = r.data["question"] if (r := find.get(("prompt", "", "", slug))) else ""
        return text if text != WITHHELD else ""

    def search(slug, v):
        r = find.get(("search", "tavily", v, slug))
        return {**{k: r.data[k] for k in ("rank", "score", "top_score", "top_domain")}, "total": len(r.data["results"]),
                "top": {k: r.data["results"][0][k] for k in ("url", "title")} if r.data["results"] else None, "measured_at": r.measured_at} if r else None

    rows = [{"slug": p.slug, "title": p.title, "title_en": p.title_en, "published_at": p.published_at,
             "kind": "daily" if is_daily(p.slug) else "topic", "question": question(p.slug), "views": views.get(p.slug),
             "search": {v: search(p.slug, v) for v in ("question", "summary")}, "similar": similar.get(p.slug),
             "index": {e: {**r.data, "measured_at": r.measured_at} for e in engines if (r := find.get(("index", e, "", p.slug)))},
             "exposure": exposure.get(p.slug),
             "answers": {e: t for e in ask if (t := tally.get((p.slug, e)))}, "cited_by": sorted(by.get(p.slug, ())),
             "cited_instead": instead.get(p.slug, [])}
            for p in posts]
    updated = {f"{k}:{e}": at for k, e, at in db.execute(select(P.kind, P.engine, func.max(P.measured_at)).group_by(P.kind, P.engine))}
    return {"site": host(site()), "rows": rows, "updated": updated, "uncounted_days": uncounted_days(db), "exposure_source": variant if exposure or variant == "daily" else None, "self_test_days": self_days,
            "window": {"days": WINDOW_DAYS, "full": FULL_SAMPLE},
            "server_jobs": {"tavily": bool(config().tavily_api_key), "gsc": bool(config().gsc_service_account_b64)},
            "competitors": competitors(similar, answers, live)}


def detail(db, slug):
    principal()
    P = PerformanceRecord
    post = db.execute(select(BlogPost.slug, BlogPost.title, BlogPost.title_en, BlogPost.published_at).where(BlogPost.slug == slug)).first()
    if post is None:
        raise HTTPException(404, "文章不存在")

    def rows(*kinds):
        return db.scalars(select(P).where(P.slug == slug, P.kind.in_(kinds)).order_by(P.measured_at.desc()).limit(400))

    def view(r):
        return {"engine": r.engine, "variant": r.variant, "measured_at": r.measured_at, **r.data}

    searches = [view(r) for r in rows("search")]
    current = {s["variant"]: s for s in reversed(searches)}
    variant = exposure_variant(db)
    prompt = next((view(r) for r in rows("prompt")), None)
    cited_elsewhere = db.scalars(select(P).where(P.kind == "answer", P.slug != slug, P.data["cited"].as_string().contains(f'"{slug}"'))
                                 .order_by(P.measured_at.desc()).limit(50))
    return {"site": host(site()), "slug": post.slug, "title": post.title, "title_en": post.title_en, "published_at": post.published_at,
            "prompt": prompt, "search": current,
            "history": [{k: s[k] for k in ("variant", "measured_at", "rank")} | {"total": len(s["results"])} for s in searches],
            "answers": [view(r) for r in rows("answer")] + [view(r) | {"other_question": True} for r in cited_elsewhere],
            "citations": [view(r) for r in rows("citation")], "index": [view(r) for r in rows("index")][:60],
            "exposure": [view(r) for r in rows("exposure") if r.variant == variant], "self_test_days": self_test_days(db), "views": [view(r) for r in rows("views")]}


# ---------- daily collection in the worker ----------

def enabled():
    return bool(config().tavily_api_key or config().gsc_service_account_b64)


def record(kind, engine, slug, ref, data, variant="", at=None):
    return PerformanceInput(kind=kind, engine=engine, variant=variant, slug=slug, ref=ref, measured_at=at or now(), data=data)


async def tavily(client, query):
    for wait in (20, 0):                                     # one retry when asked to slow down
        r = await client.post(TAVILY_URL, headers={"Authorization": f"Bearer {config().tavily_api_key}"},
                              json={"query": query, "search_depth": "basic", "max_results": 20})
        if r.status_code != 429 or not wait:
            break
        await asyncio.sleep(wait)
    r.raise_for_status()
    # An over-long URL is cut, not dropped, so the ranks below it stay right.
    return [{"url": x["url"][:2048], "title": (x.get("title") or "")[:500], "score": x.get("score")} for x in r.json()["results"]]


def searches_due(db):
    """Every article once after publication; research articles again every week."""
    last = {(r.slug, r.variant): r.measured_at for r in latest(db, "search")}
    prompts = {r.slug: r.data for r in latest(db, "prompt")}
    limit = now() - timedelta(days=SEARCH_EVERY_DAYS) + timedelta(hours=2)
    due = []
    for p in published(db):
        for variant in ("question", "summary"):
            query, at = prompts.get(p.slug, {}).get(variant), last.get((p.slug, variant))
            if query and query != WITHHELD and (at is None or (at <= limit and not is_daily(p.slug))):
                due.append((p.slug, variant, query))
    return due


def reason(exc):
    """What went wrong, for the run record and the log. Never the message: it can carry a URL or a credential."""
    return f"HTTP {exc.response.status_code}" if isinstance(exc, httpx.HTTPStatusError) else type(exc).__name__


async def collect_searches(counts):
    with Session() as db:
        due = searches_due(db)
    in_a_row = 0
    async with httpx.AsyncClient(timeout=20) as client:
        for slug, variant, query in due:
            try:
                results = await tavily(client, query)
                at = now()
                with Session.begin() as db:
                    store(db, [record("search", "tavily", slug, at.date().isoformat(), {"query": query, "results": results}, variant, at)], "worker")
            except Exception as exc:                          # one bad answer must not cost the other articles their search
                in_a_row += 1
                counts["search_failed"] = counts.get("search_failed", 0) + 1
                counts["search_error"] = reason(exc)
                log.warning("performance search failed: %s %s %s", slug, variant, reason(exc))
                refused = isinstance(exc, httpx.HTTPStatusError) and exc.response.status_code in (401, 402, 403, 432, 433)   # bad key or quota used up
                if refused or in_a_row >= GIVE_UP_AFTER:
                    return
                continue
            in_a_row = 0
            counts["searched"] = counts.get("searched", 0) + 1
            await asyncio.sleep(1)


def gsc_token():
    from google.auth.transport.requests import Request
    from google.oauth2 import service_account
    info = json.loads(base64.b64decode(config().gsc_service_account_b64))
    creds = service_account.Credentials.from_service_account_info(info, scopes=[GSC_SCOPE])
    creds.refresh(Request())
    return creds.token


async def collect_exposure(client, counts):
    """Clicks and impressions inside Google's AI features. Google returns no row for a page with no impressions."""
    today = now().date()
    with Session() as db:
        P = PerformanceRecord
        synced = db.scalar(select(func.max(P.data["end"].as_string())).where(P.kind == "sync", P.engine == "gsc"))
        known = {p.slug for p in published(db)}
    # Recent days get revised, so go back ten days from the last successful sync, however long ago that was.
    start = date.fromisoformat(synced) - timedelta(days=10) if synced else date(2026, 11, 1)
    prop = httpx.URL(site() + "/")
    url = f"{GSC_API}/webmasters/v3/sites/{str(prop).replace(':', '%3A').replace('/', '%2F')}/searchAnalytics/query"
    days, offset = defaultdict(lambda: [0, 0]), 0
    while True:
        r = await client.post(url, json={"startDate": start.isoformat(), "endDate": today.isoformat(), "dimensions": ["date", "page"],
                                         "type": "web", "scope": "generativeAi", "rowLimit": 25000, "startRow": offset})
        r.raise_for_status()
        rows = r.json().get("rows", [])
        for row in rows:
            slug = own_slug(row["keys"][1])
            if slug in known:
                days[slug, row["keys"][0]][0] += int(row["impressions"])
                days[slug, row["keys"][0]][1] += int(row["clicks"])
        offset += len(rows)
        if len(rows) < 25000:
            break
    records = [record("exposure", "google_ai", slug, day, {"impressions": i, "clicks": c, "start": day, "end": day}, "daily",
                      datetime.fromisoformat(day).replace(tzinfo=timezone.utc)) for (slug, day), (i, c) in days.items()]
    records.append(record("sync", "gsc", "", "exposure", {"start": start.isoformat(), "end": today.isoformat()}))
    with Session.begin() as db:
        db.execute(delete(P).where(P.kind == "exposure", P.variant == "daily", P.data["start"].as_string() >= start.isoformat()))
        store(db, records, "worker")
    counts["exposure_rows"] = len(records) - 1


def inspections_due(db):
    last = {r.slug: r for r in latest(db, "index") if r.engine == "google"}
    due = []
    for post in db.scalars(select(BlogPost).where(BlogPost.status == "published", BlogPost.deleted_at.is_(None))):
        r = last.get(post.slug)
        if r is None or r.measured_at <= now() - timedelta(days=30 if r.data["found"] else 7) + timedelta(hours=2):
            due.append((post.slug, [(lang, f"{site()}/post/{post.slug}?lang={lang}") for lang in article_urls(post)]))
    return due


async def collect_inspections(client, counts):
    with Session() as db:
        due = inspections_due(db)
    for slug, urls in due:
        pages, notes = {}, []
        for lang, url in urls:
            r = await client.post(f"{GSC_API}/v1/urlInspection/index:inspect", json={"inspectionUrl": url, "siteUrl": site() + "/", "languageCode": "en-US"})
            r.raise_for_status()
            status = r.json()["inspectionResult"]["indexStatusResult"]
            pages[lang] = status.get("verdict") == "PASS"
            if not pages[lang]:
                notes.append(f"{lang}: {status.get('coverageState', '')}")
        with Session.begin() as db:
            store(db, [record("index", "google", slug, now().date().isoformat(), {"found": any(pages.values()), "pages": pages, "note": "; ".join(notes)[:300]})], "worker")
        counts["inspected"] = counts.get("inspected", 0) + 1


async def collect():
    """Each part fails on its own: a missing Search Console permission must not stop the searches."""
    counts = {}
    if config().tavily_api_key:
        try:
            await collect_searches(counts)
        except Exception as exc:
            counts["search_failed"], counts["search_error"] = counts.get("search_failed", 0) + 1, reason(exc)
            log.warning("performance search stopped: %s", reason(exc))
    if config().gsc_service_account_b64:
        try:
            token = await asyncio.to_thread(gsc_token)
            async with httpx.AsyncClient(timeout=60, headers={"Authorization": f"Bearer {token}"}) as client:
                await collect_exposure(client, counts)
                await collect_inspections(client, counts)
        except Exception as exc:
            counts["search_console_failed"], counts["search_console_error"] = 1, reason(exc)
            log.warning("performance Search Console sync failed: %s", reason(exc))
    return counts
