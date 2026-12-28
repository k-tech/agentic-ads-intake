"""Watched competitors: what counts as an action, on which day, and what must not be reported."""
import asyncio
from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from app import rivals, worker
from app.config import config
from app.fetch import Fetched, FetchError
from app.models import RivalChange, RivalPage, RivalSite, Run, Session

SITE = "https://rival.test"
RIVAL = rivals.Rival("rival.test", ("对手", "Rival"), SITE + "/", r"^/blog/[^/]+/?$", sitemap=SITE + "/sitemap.xml", watch={"pricing": SITE + "/pricing"})
T0 = datetime.now(timezone.utc).replace(microsecond=0) - timedelta(hours=8)
OLD = T0 - timedelta(days=5)


def page(title="Title", published=OLD, words=300, faq=False, h2=("One",), body="", extra=""):
    date = f'<meta property="article:published_time" content="{published.isoformat()}">' if published else ""
    return f"<html><head><title>{title} | Rival</title>{date}{extra}</head><body><header><nav><a>Home</a><a>Pricing</a></nav></header><main><h1>{title}</h1>" + \
        "".join(f"<h2>{h}</h2>" for h in h2) + ("<h2>Frequently asked questions</h2>" if faq else "") + f"<p>{'word ' * words}</p>{body}</main></body></html>"


class Site:
    """A fake website: `pages` maps a path to (html, lastmod); None as html is a 404."""
    def __init__(self, **pages):
        self.pages, self.files, self.requests, self.unlisted = {}, {"/": page("Home"), "/pricing": page("Pricing", body="<p>$49 a month</p>"), "/robots.txt": "User-agent: *\nAllow: /"}, [], set()
        for slug, value in pages.items():
            self.set(f"/blog/{slug.replace('_', '-')}", *value)

    def set(self, path, html, modified=None):
        self.pages[path] = (html, modified)

    async def read(self, urls):
        return {u: self.one(u) for u in urls}

    def one(self, url):
        path = url.removeprefix(SITE)
        self.requests.append(path)
        if path == "/sitemap.xml":
            rows = "".join(f"<url><loc>{SITE}{p}</loc>{f'<lastmod>{m.isoformat()}</lastmod>' if m else ''}</url>" for p, (_, m) in self.pages.items() if p not in self.unlisted)
            return Fetched(url, f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{rows}</urlset>'.encode(), "text/xml")
        html = self.files.get(path) or self.pages.get(path, (None,))[0]
        if html is None:
            return FetchError("来源返回 HTTP 404")
        return Fetched(url, html.encode(), "text/plain" if path.endswith(".txt") else "text/html")


def visit(site, at=T0, rival=RIVAL):
    return dict(asyncio.run(rivals.check(rival, site.read, at)))


def changes(kind=None):
    with Session() as db:
        return [(c.kind, c.url.removeprefix(SITE), c.data) for c in db.scalars(select(RivalChange).order_by(RivalChange.at)) if kind in (None, c.kind)]


def stored(slug):
    with Session() as db:
        return db.scalar(select(RivalPage).where(RivalPage.url == f"{SITE}/blog/{slug}"))


@pytest.fixture
def watched(monkeypatch):
    monkeypatch.setattr(rivals, "RIVALS", [RIVAL])


def test_first_check_is_the_base_and_reports_no_actions(watched, human):
    site = Site(old=(page("Old"), OLD))
    site.set("/integrations/cursor", page("Cursor"))
    visit(site)
    assert changes() == [] and stored("old").baseline and stored("old").published_at == T0 - timedelta(days=5)
    body = human.get("/api/v1/rivals").json()["sites"][0]
    assert [a["title"] for a in body["articles"]] == ["Old"] and body["pages"] == [] and body["total"] == 1 and body["undated"] == 0


def test_new_article_new_pages_and_new_section(watched, human):
    site = Site(old=(page("Old"), OLD))
    site.set("/integrations/cursor", page("Cursor"))
    visit(site)
    later = T0 + timedelta(hours=6)
    site.set("/blog/what-is-adcp", page("What Is AdCP?", published=later - timedelta(hours=1)), later - timedelta(hours=1))
    for path in ("/integrations/cline", "/integrations/kimi", "/agencies/acme"):
        site.set(path, page(path))
    assert visit(site, later) == {"new_articles": 1, "new_pages": 3, "read": 1}
    body = human.get("/api/v1/rivals").json()["sites"][0]
    assert body["articles"][0]["title"] == "What Is AdCP?" and body["articles"][0]["topic"] == "protocol"
    assert {(g["section"], g["count"], g["new_section"], g["after"]) for g in body["pages"]} == {("integrations", 2, False, None), ("agencies", 1, True, None)}


def test_article_released_on_a_schedule_counts_from_the_day_it_went_online():
    rival = replace(RIVAL, scheduled=True)
    site = Site(old=(page("Old"), OLD))
    visit(site, rival=rival)
    later = T0 + timedelta(hours=6)
    site.set("/blog/held-back", page("Held back", published=T0 - timedelta(days=13)), later - timedelta(hours=2))
    site.set("/blog/no-date", page("No date", published=None))
    visit(site, later, rival)
    held = stored("held-back")
    assert held.published_at == later - timedelta(hours=2) and held.data["claimed"] == (T0 - timedelta(days=13)).date().isoformat()
    assert stored("no-date").published_at == later and "claimed" not in stored("no-date").data
    assert changes() == []                                  # going online late is not an update


def test_late_sitemap_keeps_the_date_on_the_page_and_the_list_page_fills_the_gap():
    site = Site(old=(page("Old"), OLD))
    visit(site)
    site.set("/blog/listed-late", page("Listed late", published=T0 - timedelta(days=13)), T0 - timedelta(days=13))
    site.pages["/blog/not-in-map"] = (page("Not in map", published=T0), None)
    site.unlisted = {"/blog/not-in-map"}
    site.files["/blog"] = '<a href="/blog/old/">Old</a><a href="/blog/not-in-map?ref=list#top">New</a><a href="/blog/rss.xml">RSS</a><a href="https://elsewhere.test/blog/x">x</a>'
    assert visit(site, T0 + timedelta(hours=6), replace(RIVAL, indexes=(SITE + "/blog",)))["new_articles"] == 2
    assert stored("listed-late").published_at == T0 - timedelta(days=13) and stored("not-in-map").published_at == T0
    site.files["/blog"], before = "", len(site.requests)    # it scrolled off the list page: not a removal, and the sitemap may catch up with a slash
    visit(site, T0 + timedelta(hours=12))
    site.set("/blog/not-in-map/", page("Not in map", published=T0), None)
    assert visit(site, T0 + timedelta(hours=18)) == {} and changes() == [] and "/blog/not-in-map" not in site.requests[before:]


def test_update_says_what_changed_and_ignores_a_rebuild():
    site = Site(a=(page("Guide"), OLD), b=(page("Same"), OLD))
    visit(site)
    later = T0 + timedelta(hours=6)
    site.set("/blog/a", page("Guide 2027", words=600, faq=True, h2=("One", "Two")), later)
    site.set("/blog/b", page("Same"), later)               # new date, same text
    visit(site, later)
    [(kind, url, data)] = changes()
    assert (kind, url) == ("updated", "/blog/a") and data["title"] == {"before": "Guide", "after": "Guide 2027"}
    assert data["faq"] == {"before": False, "after": True} and data["headings"]["added"] == ["Two", "Frequently asked questions"] and data["words"]["after"] > data["words"]["before"]


def test_edit_before_we_started_is_reported_without_details():
    visit(Site(a=(page("Guide", published=T0 - timedelta(days=60)), T0 - timedelta(days=2))))
    assert changes() == [("updated", "/blog/a", {"unseen": True})]


def test_removed_only_when_the_page_is_really_gone():
    site = Site(gone=(page("Gone"), OLD), hidden=(page("Hidden"), OLD), stays=(page("Stays"), OLD))
    visit(site)
    site.pages["/blog/gone"] = (None, None)
    site.unlisted = {"/blog/gone", "/blog/hidden"}
    visit(site, T0 + timedelta(hours=6))
    assert [(k, u) for k, u, _ in changes()] == [("removed", "/blog/gone")] and stored("hidden").gone_at is None
    before = len(site.requests)
    visit(site, T0 + timedelta(hours=12))
    assert "/blog/hidden" not in site.requests[before:] and len(changes()) == 1      # asked once, not at every check


def test_half_empty_sitemap_is_not_a_mass_removal():
    site = Site(**{f"post_{n}": (page(f"Post {n}"), OLD) for n in range(30)})
    visit(site)
    site.unlisted = {f"/blog/post-{n}" for n in range(1, 30)}
    before = len(site.requests)
    visit(site, T0 + timedelta(hours=6))
    assert changes() == [] and not any(p.startswith("/blog/") for p in site.requests[before:])


def test_home_pricing_and_crawler_rules():
    site = Site(a=(page("A"), OLD))
    visit(site)
    site.files["/"] = page("Home, rebuilt", h2=("One", "New block"))
    site.files["/pricing"] = page("Pricing", body="<p>$99 a month</p>")
    site.files["/robots.txt"] = "User-agent: *\nAllow: /\nUser-agent: GPTBot\nDisallow: /"
    visit(site, T0 + timedelta(hours=6))
    found = {kind: data for kind, _, data in changes()}
    assert set(found) == {"home", "pricing", "robots"}
    assert found["home"]["h1"] == {"before": "Home", "after": "Home, rebuilt"} and found["home"]["headings"]["added"] == ["New block"]
    assert found["pricing"]["prices"] == {"added": ["$99"], "removed": ["$49"]} and "User-agent: GPTBot" in found["robots"]["lines"]["added"]
    site.files.pop("/pricing")                              # an unreadable page is not a change
    visit(site, T0 + timedelta(hours=12))
    assert len(changes()) == 3


def test_failed_check_keeps_the_last_data_and_the_next_one_says_since_when(watched, human):
    site = Site(a=(page("A"), T0 - timedelta(days=1)))
    visit(site)

    async def down(urls):
        return {u: FetchError("来源返回 HTTP 503") for u in urls}
    assert dict(asyncio.run(rivals.check(RIVAL, down, T0 + timedelta(hours=6)))) == {"failed": 1}
    body = human.get("/api/v1/rivals").json()["sites"][0]
    assert body["error"] == "来源返回 HTTP 503" and body["checked_at"] and len(body["articles"]) == 1
    site.set("/tools/x", page("X"))
    visit(site, T0 + timedelta(days=3))
    with Session() as db:
        assert db.get(RivalSite, "rival.test").error == ""
        assert datetime.fromisoformat(db.scalar(select(RivalPage).where(RivalPage.url == SITE + "/tools/x")).data["after"]) == T0


def test_feed_site_fills_the_gap_from_the_article_list():
    rival = rivals.Rival("rival.test", ("媒体", "News"), SITE + "/", r"^/[^/]+/?$", feed=SITE + "/feed", listing=SITE + "/page/{}/", media=True)
    day = lambda n: (T0 - timedelta(days=n)).date().isoformat()
    card = lambda n: f'<article class="card-post"><a href="/story-{n}/"></a><h3>Story {n}</h3><time datetime="{day(n)}"></time><a class="card-post-primary-tag">News</a></article>'

    async def read(urls):
        out = {}
        for u in urls:
            path = u.removeprefix(SITE)
            if path == "/feed":
                out[u] = Fetched(u, f'<rss version="2.0"><channel><item><title>Story 0</title><link>{SITE}/story-0/</link><category>News</category><pubDate>{T0:%a, %d %b %Y %H:%M:%S} +0000</pubDate></item></channel></rss>'.encode(), "text/xml")
            elif path.startswith("/page/"):
                n = int(path.split("/")[2])
                out[u] = Fetched(u, "".join(card(k) for k in range((n - 1) * 10, n * 10)).encode(), "text/html")
            else:
                out[u] = Fetched(u, page("News home").encode(), "text/html")
        return out
    asyncio.run(rivals.check(rival, read, T0))
    with Session() as db:
        pages = list(db.scalars(select(RivalPage)))
    assert len(pages) == 20 and all(p.article and p.published_at and p.data["tag"] == "News" for p in pages)      # two list pages reach back far enough
    assert changes() == []


def test_cards_for_related_stories_are_not_the_article():
    html = page("Real", words=400).replace("<main>", "<article>Card one</article><main>").replace("</main>", "<article>Card two</article></main>")
    assert rivals.read_article(Fetched(SITE + "/blog/x", html.encode(), "text/html"))["data"]["words"] > 400


def test_reads_are_capped_new_articles_first(monkeypatch):
    monkeypatch.setattr(rivals, "READ_PER_RUN", 2)
    site = Site(old1=(page("Old 1", published=T0 - timedelta(days=90)), T0 - timedelta(days=90)), old2=(page("Old 2"), T0 - timedelta(days=80)))
    site.set("/blog/undated", page("Undated"))
    visit(site)
    assert stored("undated").read_at and stored("old1").read_at is None
    site.set("/blog/fresh", page("Fresh", published=T0), T0)
    before = len(site.requests)
    visit(site, T0 + timedelta(hours=6))
    assert [p for p in site.requests[before:] if p.startswith("/blog/")] == ["/blog/fresh", "/blog/old1"]


def test_requires_login_and_runs_four_times_a_day(client, monkeypatch):
    assert client.get("/api/v1/rivals").status_code == 401
    monkeypatch.setattr(config(), "rivals_enabled", True)
    worker.schedule()
    worker.schedule()
    with Session() as db:
        assert [r.kind for r in db.scalars(select(Run))] == ["rivals"]


@pytest.mark.parametrize("title, topic", [
    ("Amazon Is Buying Ads in ChatGPT While Blocking OpenAI's Own Crawlers", "chatgpt"), ("What the AdCP Standard Actually Requires", "protocol"),
    ("Google Ads API access", "mcp"), ("CTV Ad Costs Rose Nearly 20% in Q3", "ctv"), ("How to A/B test Meta ads", "meta"), ("Rate limiting", "other"), ("Facebook Video Ad Specs by Placement", "meta")])
def test_topic(title, topic):
    assert rivals.topic(title) == topic
