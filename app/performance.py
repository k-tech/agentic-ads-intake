"""Per-article performance: page views, search rank and competitors, index status, Google AI exposure, AI citations.

Records arrive two ways: posted by an authorised client (POST /api/v1/performance/records), or collected by the
worker once a day when a Tavily key and/or a Search Console service account is configured. Reading never calls out.
"""
import asyncio
import base64
import json
import re
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit
from uuid import uuid4

import httpx
from fastapi import HTTPException
from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import distinct_on, insert

from app.auth import principal, require_write
from app.blog_seo import article_urls
from app.config import config
from app.models import Audit, BlogPost, PerformanceRecord, Session, now
from app.schemas import PerformanceBatch, PerformanceInput

TOP = 10                # "in the top 10" and "ahead of us" are both counted over the first ten results
WINDOW_DAYS = 28        # an article's citation count covers the last four weeks
FULL_SAMPLE = 24        # answers needed inside the window before a count is read as a result
SEARCH_EVERY_DAYS = 7
TAVILY_URL = "https://api.tavily.com/search"
GSC_SCOPE = "https://www.googleapis.com/auth/webmasters.readonly"
GSC_API = "https://searchconsole.googleapis.com"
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
    known = set(db.scalars(select(BlogPost.slug)))
    unknown = sorted({r.slug for r in body.records if r.slug and r.slug not in known})
    if unknown:
        raise HTTPException(422, "没有这些文章：" + "、".join(unknown[:10]))
    saved = store(db, body.records, p.actor)
    db.add(Audit(actor=p.actor, action="performance.import", entity_id="performance",
                 snapshot={"records": saved, "kinds": dict(Counter(r.kind for r in body.records))}))
    return {"saved": saved}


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
    """Figures typed in from the Search Console page are dropped once the API delivers its own."""
    synced = db.scalar(select(PerformanceRecord.id).where(PerformanceRecord.kind == "sync", PerformanceRecord.engine == "gsc").limit(1))
    return "daily" if synced else "manual"


def self_test_days(db):
    """Our own scripts ask Google too. The client reports the days they did, as Pacific dates like Google's."""
    P = PerformanceRecord
    return sorted(db.scalars(select(P.data["start"].as_string()).where(P.kind == "sync", P.engine == "google_self_test")))


def competitors(searches, live):
    """Which other sites show up in the first ten results, and how often above any page of ours."""
    out = {}
    for variant in ("question", "summary"):
        rows = [r for r in searches if r.variant == variant and r.slug in live]
        seen, ahead = Counter(), Counter()
        for r in rows:
            domains = [host(x["url"]) for x in r.data["results"][:TOP]]
            cut = r.data["site_rank"] - 1 if r.data["site_rank"] else TOP
            seen.update(set(domains))
            ahead.update(set(domains[:cut]))
        ours = host(site())
        out[variant] = {"asked": len(rows), "own_top10": sum(bool(r.data["rank"]) and r.data["rank"] <= TOP for r in rows),
                        "own_first": sum(r.data["rank"] == 1 for r in rows),
                        "domains": [{"domain": d, "top10": n, "ahead": ahead[d]} for d, n in
                                    sorted(seen.items(), key=lambda x: (-ahead[x[0]], -x[1], x[0])) if d and d != ours][:30]}
    return out


def answer_domains(answers, live):
    """Sites each assistant cites most, over the newest answer to each article's question."""
    out = {}
    for engine in sorted({a.engine for a in answers}):
        rows = [a for a in answers if a.engine == engine and a.slug in live]
        count = Counter(d for a in rows for d in {host(u) for u in a.data["sources"]} if d)
        if rows:
            out[engine] = {"asked": len(rows), "own": count.pop(host(site()), 0), "domains": [{"domain": d, "answers": n} for d, n in count.most_common(15)]}
    return out


def answer_counts(db):
    """asked/cited per engine and article, for all time and for the last four weeks. Sources are not loaded."""
    P = PerformanceRecord
    since = now() - timedelta(days=WINDOW_DAYS)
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


def overview(db):
    principal()
    P = PerformanceRecord
    posts = published(db)
    live = {p.slug for p in posts}
    newest = latest(db, "search", "index", "prompt")
    searches = [r for r in newest if r.kind == "search"]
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

    def search(slug, v):
        r = find.get(("search", "tavily", v, slug))
        return {**{k: r.data[k] for k in ("rank", "score", "top_score", "top_domain")}, "total": len(r.data["results"]),
                "measured_at": r.measured_at} if r else None

    rows = [{"slug": p.slug, "title": p.title, "title_en": p.title_en, "published_at": p.published_at,
             "kind": "daily" if is_daily(p.slug) else "topic", "views": views.get(p.slug),
             "search": {v: search(p.slug, v) for v in ("question", "summary")},
             "index": {e: {**r.data, "measured_at": r.measured_at} for e in engines if (r := find.get(("index", e, "", p.slug)))},
             "exposure": exposure.get(p.slug),
             "answers": {e: t for e in ask if (t := tally.get((p.slug, e)))}, "cited_by": sorted(by.get(p.slug, ()))}
            for p in posts]
    updated = {f"{k}:{e}": at for k, e, at in db.execute(select(P.kind, P.engine, func.max(P.measured_at)).group_by(P.kind, P.engine))}
    return {"rows": rows, "updated": updated, "exposure_source": variant if exposure or variant == "daily" else None, "self_test_days": self_days,
            "window": {"days": WINDOW_DAYS, "full": FULL_SAMPLE},
            "server_jobs": {"tavily": bool(config().tavily_api_key), "gsc": bool(config().gsc_service_account_b64)},
            "competitors": {"search": competitors(searches, live), "answers": answer_domains(latest(db, "answer"), live)}}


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
    return {"slug": post.slug, "title": post.title, "title_en": post.title_en, "published_at": post.published_at,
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
    r = await client.post(TAVILY_URL, headers={"Authorization": f"Bearer {config().tavily_api_key}"},
                          json={"query": query, "search_depth": "basic", "max_results": 20})
    r.raise_for_status()
    return [{"url": x["url"], "title": (x.get("title") or "")[:500], "score": x.get("score")} for x in r.json()["results"]]


def searches_due(db):
    """Every article once after publication; research articles again every week."""
    last = {(r.slug, r.variant): r.measured_at for r in latest(db, "search")}
    prompts = {r.slug: r.data for r in latest(db, "prompt")}
    limit = now() - timedelta(days=SEARCH_EVERY_DAYS) + timedelta(hours=2)
    due = []
    for p in published(db):
        for variant in ("question", "summary"):
            query, at = prompts.get(p.slug, {}).get(variant), last.get((p.slug, variant))
            if query and (at is None or (at <= limit and not is_daily(p.slug))):
                due.append((p.slug, variant, query))
    return due


async def collect_searches(counts):
    with Session() as db:
        due = searches_due(db)
    async with httpx.AsyncClient(timeout=60) as client:
        for slug, variant, query in due:
            try:
                results = await tavily(client, query)
            except httpx.HTTPStatusError as exc:
                counts["search_failed"] = counts.get("search_failed", 0) + 1
                if exc.response.status_code in (401, 402, 403, 432, 433):   # bad key or monthly quota used up
                    return
                continue
            except (httpx.HTTPError, KeyError, ValueError):
                counts["search_failed"] = counts.get("search_failed", 0) + 1
                continue
            at = now()
            with Session.begin() as db:
                store(db, [record("search", "tavily", slug, at.date().isoformat(), {"query": query, "results": results}, variant, at)], "worker")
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
        synced = exposure_variant(db) == "daily"
        known = {p.slug for p in published(db)}
    start = today - timedelta(days=10) if synced else datetime(2026, 11, 1).date()    # recent days get revised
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
        P = PerformanceRecord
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
        await collect_searches(counts)
    if config().gsc_service_account_b64:
        try:
            token = await asyncio.to_thread(gsc_token)
            async with httpx.AsyncClient(timeout=60, headers={"Authorization": f"Bearer {token}"}) as client:
                await collect_exposure(client, counts)
                await collect_inspections(client, counts)
        except Exception:
            counts["search_console_failed"] = 1
    return counts
