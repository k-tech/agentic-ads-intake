"""What the competitors we watch did: new, updated and removed articles, new page groups, and changes to key pages.

Everything is read from public sitemaps, feeds and pages. No model and no paid service is used.
"""
import asyncio
import html
import logging
import re
import statistics
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree
from zoneinfo import ZoneInfo

import feedparser
from bs4 import BeautifulSoup
from sqlalchemy import func, or_, select

from app.auth import principal
from app.fetch import FetchError, fetch_public, fingerprint
from app.models import BlogPost, RivalChange, RivalPage, RivalSite, Session, now

log = logging.getLogger(__name__)
LOCAL = ZoneInfo("Asia/Shanghai")
# Named neutrally: the sites being watched should not see who is reading.
AGENT = "Mozilla/5.0 (compatible; industry-research)"
SHOWN_DAYS = 14             # what the page shows
HISTORY_DAYS = 30           # what the first run opens, as the base for comparisons
READ_PER_RUN = 120          # pages opened per site and run; the rest wait for the next run
LISTING_PAGES = 120
PAUSE = 0.5


@dataclass(frozen=True)
class Rival:
    domain: str
    about: tuple[str, str]                      # what the site is: Chinese, English
    home: str
    articles: str                               # path pattern of an article
    sitemap: str = ""
    indexes: tuple[str, ...] = ()               # article list pages: some sites refresh their sitemap days late or leave news out of it
    feed: str = ""
    listing: str = ""                           # paged article list, to fill the gap a feed leaves
    scheduled: bool = False                     # writes ahead and releases later: the sitemap, not the page, tells when an article went online
    media: bool = False                         # a news site: its home page changes with every article
    watch: dict[str, str] = field(default_factory=dict)      # key pages besides the home page


# Chosen from the AI-3226 competitor study and from how often a site covers the same ground as our articles.
RIVALS = [
    Rival("ppc.land", ("广告行业新闻媒体", "Ad industry news"), "https://ppc.land/", r"^/[^/]+/?$", feed="https://ppc.land/feed", listing="https://ppc.land/page/{}/", media=True),
    Rival("alkimi.org", ("智能体广告交易市场，兼做新闻站", "Marketplace for agent-to-agent ad deals, with a newsroom"), "https://www.alkimi.org/", r"^/news/[^/]+/?$",
          sitemap="https://www.alkimi.org/sitemap-index.xml", indexes=("https://www.alkimi.org/news",), scheduled=True),
    Rival("synterai.com", ("AI 投放工具", "AI media buying tool"), "https://synterai.com/", r"^/blog/[^/]+/?$", sitemap="https://synterai.com/sitemap.xml", indexes=("https://synterai.com/blog",),
          watch={"pricing": "https://synterai.com/pricing"}),
    Rival("adadvisor.ai", ("AI 投放工具", "AI media buying tool"), "https://adadvisor.ai/", r"^/blog/[^/]+/?$", sitemap="https://adadvisor.ai/sitemap.xml", indexes=("https://adadvisor.ai/blog",),
          watch={"pricing": "https://adadvisor.ai/pricing"}),
    Rival("thekeyword.co", ("数字营销媒体", "Digital marketing news"), "https://www.thekeyword.co/", r"^/(news|learn)/[^/]+/?$", sitemap="https://www.thekeyword.co/sitemap.xml", indexes=("https://www.thekeyword.co/", "https://www.thekeyword.co/news", "https://www.thekeyword.co/news?page=2", "https://www.thekeyword.co/news?page=3", "https://www.thekeyword.co/learn"), media=True),
]

# First match wins, so the specific subjects come before the general ones.
TOPICS = [(key, re.compile(pattern, re.I)) for key, pattern in (
    ("chatgpt", r"chatgpt|openai|\bgpt\b|perplexity|claude|anthropic|copilot|grok"),
    ("protocol", r"\bad ?cp\b|aamp|iab tech lab|protocol|openrtb|openproposal|\bvast \d|agentic rtb|\bartf\b|\bucp\b|\ba2a\b|advertising standard"),
    ("mcp", r"\bmcp\b|\bapis?\b|\bcli\b|\bsdk\b|developer|open.?source|connector"),
    ("visibility", r"\bseo\b|\baeo\b|\bgeo\b|ai overviews?|ai mode\b|ai search|llms\.txt|citation|crawler|search console|organic|\bserp"),
    ("meta", r"\bmeta\b|facebook|instagram|threads|whatsapp|advantage\+"),
    ("ctv", r"\bctv\b|\bott\b|\btv\b|streaming|netflix|roku|disney|youtube tv|fubo|broadcast|video ad"),
    ("retail", r"amazon|retail media|walmart|target\b|instacart|shopify|shopping|e-?commerce|commerce|criteo"),
    ("programmatic", r"programmatic|\bdsps?\b|\bssps?\b|exchange|trade desk|pubmatic|magnite|index exchange|supply path|header bidding|bidstream|curation|dv360|publisher"),
    ("google", r"google|youtube|adwords|performance max|pmax|demand gen\b|gemini"),
    ("social", r"tiktok|linkedin|reddit|snap|pinterest|\bx ads|\bx\b|influencer|creator|social"),
    ("agent", r"agentic|\bagents?\b|\bai\b|automat|copilot|media buy"),
    ("privacy", r"privacy|gdpr|cookie|consent|regulat|antitrust|lawsuit|\bsue[sd]?\b|court|judge|\bftc\b|\bcma\b|\beu\b|\bfine[ds]?\b|\bbans?\b|\blaws?\b|senate|watchdog|complaint|\brules?\b|\bage checks?\b"),
    ("measure", r"measure|attribution|incrementality|\broas\b|\bcac\b|\bcpm\b|\bcpa\b|benchmark|analytics|reporting|\bkpis?\b|metric"),
    ("audio", r"podcast|radio|audio|spotify|\bsongs?\b|music"),
    ("gaming", r"\bgam(?:e|es|ing|ers?)\b|\bxbox\b|playstation|\bps5\b|nintendo|\bsteam\b|capcom"),
    ("outdoor", r"billboard|out.of.home|\bd?ooh\b|public screens"),
    ("mobile", r"\bapps?\b|android|\bios\b|mobile"),
    ("creative", r"creative|\bugc\b|copywriting|ad copy|design|brands?\b"),
    ("business", r"\brais(?:es|ed)\b|acqui|\bbuys?\b|bought|\bsells?\b|merger|\bipo\b|\bceos?\b|layoff|revenue|earnings|forecast|\bspend(?:ing)?\b|agenc(?:y|ies)|\bwpp\b|omnicom|publicis|hires|appoints|million|billion|\$\d"),
)]


def topic(title, tag=""):
    if tag == "Decoded":                                    # ppc.land's glossary: one term per page
        return "glossary"
    return next((key for key, pattern in TOPICS if pattern.search(title)), "other")


def site_of(url):
    return (urlsplit(url).hostname or "").removeprefix("www.")


def section(url):
    """The folder a page sits in, two levels at most: /integrations/cursor is in "integrations". Empty for a page of its own."""
    return "/".join([p for p in urlsplit(url).path.split("/") if p][:-1][:2])[:80]


def when(value):
    """ISO date to an aware time. A date without a time becomes midnight UTC, the same calendar day in Beijing."""
    try:
        at = datetime.fromisoformat((value or "").strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    return at if at.tzinfo else at.replace(tzinfo=timezone.utc)


# ---------- reading ----------

async def read_public(urls):
    """{url: Fetched, or the error}. One request at a time per site, with a pause."""
    out = {}
    for url in urls:
        try:
            out[url] = await fetch_public(url, agent=AGENT)
        except Exception as exc:
            out[url] = exc
        await asyncio.sleep(PAUSE)
    return out


async def one(read, url):
    result = (await read([url]))[url]
    if isinstance(result, Exception):
        raise result
    return result


def _tag(node):
    return node.tag.rsplit("}", 1)[-1]


async def sitemap_urls(read, start):
    """Every page in the sitemap, following an index: {url: lastmod or None}."""
    pages, queue, seen = {}, [start], set()
    while queue and len(seen) < 40:
        url = queue.pop(0)
        if url in seen:
            continue
        seen.add(url)
        root = ElementTree.fromstring((await one(read, url)).body)
        for node in root:
            values = {_tag(child): (child.text or "").strip() for child in node}
            if not values.get("loc"):
                continue
            if _tag(node) == "sitemap":
                queue.append(values["loc"])
            else:
                pages[values["loc"]] = when(values.get("lastmod"))
    return pages


def feed_items(document):
    return {e.link: {"title": html.unescape(e.get("title", "")).strip(), "published_at": datetime(*e.published_parsed[:6], tzinfo=timezone.utc) if e.get("published_parsed") else None,
                     "tag": (e.get("tags") or [{}])[0].get("term") or ""} for e in feedparser.parse(document.body).entries if e.get("link")}


def listing_items(document):
    """Cards of a Ghost blog's article list."""
    out = {}
    for card in BeautifulSoup(document.body, "html.parser").select("article.card-post"):
        link, date, tag = card.select_one("h2 a[href], h3 a[href], a.card-post-title-link[href]") or card.select_one("a[href]"), card.select_one("time[datetime]"), card.select_one("a.card-post-primary-tag")
        heading = card.find(["h2", "h3"])
        if link and heading and date:
            out[urljoin(document.url, link["href"])] = {"title": html.unescape(heading.get_text(" ", strip=True)), "published_at": when(date["datetime"]), "tag": tag.get_text(strip=True) if tag else ""}
    return out


def article_links(document, pattern):
    """Links to articles on a list page, without query, fragment or files such as a feed."""
    links = {urljoin(document.url, a["href"]).split("#")[0].split("?")[0] for a in BeautifulSoup(document.body, "html.parser", from_encoding=document.encoding).find_all("a", href=True)}
    return {u for u in links if re.search(pattern, urlsplit(u).path) and "." not in urlsplit(u).path}


def read_article(document):
    """Title, date and the traits of the writing that we compare over time."""
    soup = BeautifulSoup(document.body, "html.parser", from_encoding=document.encoding)
    raw = document.body.decode(document.encoding or "utf-8", errors="replace")
    meta, linked = soup.find("meta", property="article:published_time"), re.search(r'"datePublished"\s*:\s*"([^"]+)"', raw)
    published_at = when(meta.get("content")) if meta else None
    published_at = published_at or (when(linked[1]) if linked else None)
    for tag in soup(["nav", "footer", "aside", "script", "style"]):
        tag.decompose()
    # Cards for related stories are often <article> too, so take the longest, unless it is only a small part of the page.
    size = lambda node: len(node.get_text(" ").split())
    whole = soup.find("main") or soup
    main = max(soup.find_all("article"), key=size, default=whole)
    if size(main) < size(whole) / 2:
        main = whole
    text = main.get_text(" ", strip=True)
    if len(text.split()) < 30:
        raise FetchError("原文内容不足，可能需要登录或访问校验")
    h1, og = soup.find("h1"), None
    if not (h1 and h1.get_text(strip=True)):
        og = BeautifulSoup(document.body, "html.parser").find("meta", property="og:title")
    headings = [" ".join(h.get_text(" ", strip=True).split())[:160] for h in main.find_all("h2")][:60]
    title = " ".join(h1.get_text(" ", strip=True).split()) if h1 and h1.get_text(strip=True) else (og or {}).get("content", "")
    return {"title": title[:500], "published_at": published_at, "hash": fingerprint(text),
            "data": {"words": len(text.split()), "headings": headings, "tables": len(main.find_all("table")),
                     "faq": "FAQPage" in raw or any(re.search(r"\bfaq|frequently asked", h, re.I) for h in headings)}}


def read_key_page(document, media):
    """What a visitor sees first. A news home page changes its headlines daily, so only its menu counts."""
    soup = BeautifulSoup(document.body, "html.parser", from_encoding=document.encoding)
    text = lambda node: " ".join(node.get_text(" ", strip=True).split())[:200]
    menu = []
    for box in soup.select("header, nav"):
        menu += [text(a) for a in box.find_all("a") if text(a)]
    state = {"title": text(soup.title) if soup.title else "", "menu": sorted(set(menu))[:80]}
    if media:
        return {"menu": state["menu"]}
    for tag in soup(["header", "nav", "footer", "script", "style"]):
        tag.decompose()
    h1 = soup.find("h1")
    body = soup.get_text(" ", strip=True)
    return state | {"h1": text(h1) if h1 else "", "headings": list(dict.fromkeys(text(h) for h in soup.find_all("h2") if text(h)))[:60],
                    "prices": sorted(set(re.findall(r"[$€£]\s?\d[\d,.]*\d|[$€£]\s?\d", body)))[:60]}


def difference(before, after):
    """{field: {"before","after"}} for text, {field: {"added","removed"}} for lists; only what differs."""
    out = {}
    for key in before.keys() & after.keys():
        a, b = before[key], after[key]
        if a == b:
            continue
        if isinstance(a, list):
            added, removed = [x for x in b if x not in a], [x for x in a if x not in b]
            if added or removed:
                out[key] = {"added": added[:20], "removed": removed[:20]}
        else:
            out[key] = {"before": a, "after": b}
    return out


def article_difference(before, after):
    """Changes a reader would notice; a few edited words are not one of them."""
    out = difference({k: before.get(k) for k in ("title", "headings", "faq", "tables")}, {k: after.get(k) for k in ("title", "headings", "faq", "tables")})
    a, b = before.get("words") or 0, after.get("words") or 0
    if a and abs(b - a) >= max(50, a * 0.05):
        out["words"] = {"before": a, "after": b}
    return out


# ---------- one site ----------

@dataclass
class Visit:
    """One check of one site. `after` is set when the previous check is too long ago to say on which day something happened."""
    at: datetime
    previous: datetime | None = None
    counts: Counter = field(default_factory=Counter)

    @property
    def first(self):
        return self.previous is None

    @property
    def after(self):
        return {"after": self.previous.isoformat()} if self.previous and self.at - self.previous > timedelta(hours=36) else {}


def add_change(db, rival, kind, at, url="", title="", data=None):
    db.add(RivalChange(site=rival.domain, kind=kind, at=at, url=url, title=title[:500], data=data or {}))


async def listed_pages(rival, read, visit):
    """({url: lastmod}, {url: title, date and tag from the feed}, urls found only on an article list page)."""
    listed = await sitemap_urls(read, rival.sitemap) if rival.sitemap else {}
    items = {}
    if rival.feed:
        items = feed_items(await one(read, rival.feed))
        with Session() as db:
            known = set(db.scalars(select(RivalPage.url).where(RivalPage.site == rival.domain)))
        # The feed only holds the newest articles. When it does not reach back to one we know, walk the article list.
        if rival.listing and not known & items.keys():
            for n in range(1, LISTING_PAGES + 1):
                page = listing_items(await one(read, rival.listing.format(n)))
                items = page | items
                dates = [x["published_at"] for x in page.values() if x["published_at"]]
                if not dates or known & page.keys() or min(dates) < visit.at - timedelta(days=SHOWN_DAYS + 2):
                    break
    mapped, off_map = {u.rstrip("/") for u in listed}, set()
    for result in (await read(list(rival.indexes))).values():      # an extra: without it the sitemap still stands
        if not isinstance(result, Exception):
            off_map |= {u for u in article_links(result, rival.articles) if u.rstrip("/") not in mapped}
    listed |= {url: None for url in [*items, *off_map]}
    listed = {u: v for u, v in listed.items() if site_of(u) == rival.domain and len(u) <= 1000}
    if not listed:
        raise FetchError("没有读到文章列表")
    return listed, items, off_map


async def check_articles(rival, read, visit):
    """Compare the site's own list of pages with the one we hold, then open what is new or changed."""
    listed, items, off_map = await listed_pages(rival, read, visit)
    article, updated = re.compile(rival.articles), set()
    with Session.begin() as db:
        pages = {p.url.rstrip("/"): p for p in db.scalars(select(RivalPage).where(RivalPage.site == rival.domain))}
        for url, modified in listed.items():
            page, item = pages.get(url.rstrip("/")), items.get(url, {})
            if page is None:
                is_article = bool(article.search(urlsplit(url).path))
                db.add(RivalPage(site=rival.domain, url=url, section=section(url), article=is_article, title=item.get("title", "")[:500], published_at=item.get("published_at"),
                                 modified_at=modified, first_seen_at=visit.at, baseline=visit.first,
                                 data=visit.after | ({"tag": item["tag"]} if item.get("tag") else {}) | ({"off_map": True} if url in off_map else {})))
                visit.counts["new_articles" if is_article else "new_pages"] += not visit.first
                continue
            page.gone_at = None
            if page.data.get("off_map") and url not in off_map:
                page.data = {k: v for k, v in page.data.items() if k != "off_map"}
            if modified and page.article and (page.modified_at is None or modified > page.modified_at):
                if page.modified_at is not None or page.read_at is not None:
                    updated.add(page.url)
                page.modified_at = modified
        # A sitemap that suddenly lost a lot is more likely broken than cleaned up.
        now_listed = {u.rstrip("/") for u in listed}
        missing = [p.url for u, p in pages.items() if rival.sitemap and p.article and p.gone_at is None and not p.data.get("off_map") and u not in now_listed]
        if len(missing) > max(10, len(pages) * 0.1):
            missing = []

    for url, result in (await read(missing)).items():
        gone = isinstance(result, FetchError) and re.search(r"HTTP (404|410)", str(result))
        moved = not isinstance(result, Exception) and urlsplit(result.url).path.rstrip("/") != urlsplit(url).path.rstrip("/")
        with Session.begin() as db:
            page = db.scalar(select(RivalPage).where(RivalPage.url == url))
            if gone or moved:
                page.gone_at = visit.at
                add_change(db, rival, "removed", visit.at, url, page.title, visit.after | ({"moved_to": result.url} if moved else {}))
                visit.counts["removed"] += 1
            elif not isinstance(result, Exception):
                page.data = page.data | {"off_map": True}   # it only left the sitemap and is still online: no need to ask again

    if not rival.sitemap:
        return                                              # the feed already gave title, date and tag
    with Session() as db:
        unread = list(db.execute(select(RivalPage.url, RivalPage.modified_at, RivalPage.baseline).where(
            RivalPage.site == rival.domain, RivalPage.article, RivalPage.read_at.is_(None), RivalPage.gone_at.is_(None), RivalPage.failures < 3)))
    # New articles first, then updated ones, then those that may be recent, then old ones as the base for later comparisons.
    recent, waiting = visit.at - timedelta(days=HISTORY_DAYS + 5), [p for p in unread if p.baseline and p.url not in updated]
    fresh = [p.url for p in unread if not p.baseline]
    waiting.sort(key=lambda p: (p.modified_at is not None and p.modified_at < recent, -(p.modified_at or visit.at).timestamp()))
    queue = [*fresh, *sorted(updated - set(fresh)), *(p.url for p in waiting)][:READ_PER_RUN]
    for start in range(0, len(queue), 20):
        for url, result in (await read(queue[start:start + 20])).items():
            store_article(rival, url, result, url in updated, visit)


def online_since(rival, page, claimed):
    """When the article became public. Usually the date on the page; a site that writes ahead puts the writing date there, up to two weeks early."""
    if page.published_at:
        return page.published_at
    if not rival.scheduled or page.data.get("off_map"):
        return min(claimed, page.first_seen_at) if claimed else None if page.baseline else page.first_seen_at
    if page.baseline:
        held = page.modified_at - claimed if page.modified_at and claimed else timedelta(0)
        return page.modified_at if timedelta(0) < held < timedelta(days=21) else claimed
    # It was not in the list at the previous check, so it cannot be older than that (a date without a time gets a day of slack).
    earliest = (when(page.data.get("after")) or page.first_seen_at - timedelta(hours=36)) - timedelta(days=1)
    return next((d for d in (claimed, page.modified_at) if d and earliest <= d <= page.first_seen_at), page.first_seen_at)


def store_article(rival, url, result, was_updated, visit):
    try:
        if isinstance(result, Exception):
            raise result
        found = read_article(result)
    except Exception as exc:
        visit.counts["unreadable"] += 1
        with Session.begin() as db:
            db.scalar(select(RivalPage).where(RivalPage.url == url)).failures += 1
        log.warning("rival article not read: %s %s", rival.domain, type(exc).__name__)
        return
    with Session.begin() as db:
        page = db.scalar(select(RivalPage).where(RivalPage.url == url))
        claimed, modified = found["published_at"], page.modified_at
        published = online_since(rival, page, claimed)
        if claimed and published - claimed >= timedelta(days=2):
            found["data"]["claimed"] = claimed.date().isoformat()
        if page.read_at is not None:
            changed = article_difference({"title": page.title} | page.data, {"title": found["title"]} | found["data"]) if was_updated and page.hash != found["hash"] else {}
        else:
            # Never opened before, so only the site's own dates tell that it was edited after publication.
            changed = {"unseen": True} if modified and published and modified - published > timedelta(days=1) and modified > visit.at - timedelta(days=HISTORY_DAYS) else {}
        if changed:
            add_change(db, rival, "updated", modified or visit.at, url, found["title"], changed)
            visit.counts["updated"] += 1
        page.title, page.hash, page.read_at, page.published_at, page.data, page.failures = found["title"] or page.title, found["hash"], visit.at, published, page.data | found["data"], 0
        visit.counts["read"] += 1


async def check_key_pages(rival, read, state, visit):
    """Home and pricing pages, robots.txt and llms.txt. Returns the new state; what differs becomes a change."""
    urls = {"home": rival.home} | rival.watch | {"robots": urljoin(rival.home, "/robots.txt"), "llms": urljoin(rival.home, "/llms.txt")}
    results, fresh = await read(list(urls.values())), dict(state)
    for name, url in urls.items():
        result = results[url]
        if name in ("robots", "llms"):
            if not isinstance(result, Exception) and "html" not in result.content_type:
                fresh[name] = {"lines": [x.strip()[:300] for x in result.body.decode(result.encoding, errors="replace").splitlines() if x.strip()][:1500]}
            elif not isinstance(result, Exception) or re.search(r"HTTP (404|410)", str(result)):
                fresh[name] = {"lines": []}                 # the site has no such file
        elif not isinstance(result, Exception):
            fresh[name] = read_key_page(result, rival.media)
    with Session.begin() as db:
        for name, after in fresh.items():
            changed = difference(state[name], after) if name in state else {}
            if changed:
                add_change(db, rival, name, visit.at, urls.get(name, rival.home), data=visit.after | changed)
                visit.counts["key_pages"] += 1
    return fresh


async def check(rival, read=read_public, at=None):
    with Session() as db:
        row = db.get(RivalSite, rival.domain)
        visit, state, error = Visit(at or now(), row.checked_at if row else None), dict(row.state) if row else {}, ""
    try:
        await check_articles(rival, read, visit)
        state = await check_key_pages(rival, read, state, visit)
    except Exception as exc:                                # one unreadable site must not stop the others
        error = str(exc)[:200] if isinstance(exc, FetchError) else type(exc).__name__
        visit.counts["failed"] += 1
        log.warning("rival check failed: %s %s", rival.domain, type(exc).__name__)
    with Session.begin() as db:
        row = db.get(RivalSite, rival.domain)
        if row is None:
            row = RivalSite(site=rival.domain, since=visit.at)
            db.add(row)
        row.state, row.error, row.tried_at = state, error, visit.at
        if not error:
            row.checked_at = visit.at
    return visit.counts


async def collect(read=read_public):
    total = Counter()
    for rival in RIVALS:
        total.update(await check(rival, read))
    return dict(total)


# ---------- what the page shows ----------

def writing(pages):
    """How the articles of a period are written. None when too few were read to say anything."""
    read = [p.data for p in pages if p.data.get("words")]
    if len(read) < 3:
        return None
    share = lambda key: round(sum(bool(d[key]) for d in read) / len(read) * 100)
    return {"articles": len(read), "words": round(statistics.median(d["words"] for d in read)), "faq": share("faq"), "tables": share("tables")}


def overview(db):
    principal()
    at = now()
    day = lambda value: value.astimezone(LOCAL).date()
    today = day(at)
    days = [(today - timedelta(days=n)).isoformat() for n in range(SHOWN_DAYS - 1, -1, -1)]
    start = datetime.combine(today - timedelta(days=SHOWN_DAYS - 1), datetime.min.time(), LOCAL)
    checked = {r.site: r for r in db.scalars(select(RivalSite))}
    P, sites = RivalPage, []
    for rival in RIVALS:
        row = checked.get(rival.domain)
        if row is None:
            continue
        month = list(db.scalars(select(P).where(P.site == rival.domain, P.article, P.gone_at.is_(None), P.published_at >= at - timedelta(days=HISTORY_DAYS), P.published_at <= at)
                                .order_by(P.published_at.desc())))
        recent = [p for p in month if p.published_at >= start]
        new_pages = db.scalars(select(P).where(P.site == rival.domain, ~P.article, ~P.baseline, P.first_seen_at >= start).order_by(P.url))
        sections = dict(db.execute(select(P.section, func.min(P.first_seen_at)).where(P.site == rival.domain).group_by(P.section)).all())
        groups = {}
        for p in new_pages:
            group = groups.setdefault((p.first_seen_at, p.section), {"at": p.first_seen_at, "section": p.section, "urls": [], "count": 0, "after": p.data.get("after"),
                                                                     "new_section": bool(p.section) and sections[p.section] == p.first_seen_at})
            group["count"] += 1
            group["urls"] = [*group["urls"], p.url][:60]
        week = today - timedelta(days=6)
        sites.append({
            "domain": rival.domain, "about": rival.about, "media": rival.media, "since": row.since, "checked_at": row.checked_at, "tried_at": row.tried_at, "error": row.error,
            "articles": [{"url": p.url, "title": p.title or p.url, "at": p.published_at, "day": day(p.published_at), "topic": topic(p.title, p.data.get("tag")), "tag": p.data.get("tag", ""), "claimed": p.data.get("claimed", "")} for p in recent],
            "total": db.scalar(select(func.count()).where(P.site == rival.domain, P.article, P.gone_at.is_(None))),
            # Articles that may be recent but whose date we have not read yet: the counts can still grow by this many.
            "undated": db.scalar(select(func.count()).where(P.site == rival.domain, P.article, P.published_at.is_(None), P.gone_at.is_(None), or_(P.modified_at.is_(None), P.modified_at >= start))),
            "changes": [{"kind": c.kind, "at": c.at, "day": day(c.at), "url": c.url, "title": c.title, "data": c.data}
                        for c in db.scalars(select(RivalChange).where(RivalChange.site == rival.domain, RivalChange.at >= start).order_by(RivalChange.at.desc()))],
            "pages": [g | {"day": day(g["at"])} for g in sorted(groups.values(), key=lambda g: g["at"], reverse=True)],
            "writing": {"now": writing([p for p in month if day(p.published_at) >= week]), "before": writing([p for p in month if day(p.published_at) < week])},
        })
    ours = db.execute(select(BlogPost.slug, BlogPost.title, BlogPost.title_en, BlogPost.published_at)
                      .where(BlogPost.status == "published", BlogPost.deleted_at.is_(None), BlogPost.published_at >= start).order_by(BlogPost.published_at.desc())).all()
    return {"today": today, "days": days, "sites": sites,
            "ours": [{"slug": p.slug, "title": p.title, "title_en": p.title_en, "at": p.published_at, "day": day(p.published_at), "topic": topic(p.title_en or p.title)} for p in ours]}
