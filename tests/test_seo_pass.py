import json
import threading
from datetime import datetime, timedelta, timezone
from xml.etree import ElementTree as ET

import pytest
from bs4 import BeautifulSoup

from app import blog_render, blog_seo, indexnow
from app.config import config
from app.models import BlogPost, Session

NS = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
ORIGIN = "https://agentic-ads.techmob.net"  # reassigned per test by public_origin
T0 = datetime(2026, 12, 1, 9, tzinfo=timezone.utc)


@pytest.fixture(autouse=True)
def public_origin(request, monkeypatch):
    # Logged-in browser tests must keep the test client's own origin (CSRF check).
    if "human" in request.fixturenames:
        globals()["ORIGIN"] = config().public_url.rstrip("/")
    else:
        globals()["ORIGIN"] = "https://agentic-ads.techmob.net"
        monkeypatch.setattr(config(), "public_url", ORIGIN)


def add_posts(**extra):
    with Session.begin() as db:
        rows = [
            BlogPost(slug=f"story-{i}", title=f"文章 {i}", title_en=f"Story {i}", excerpt="摘要", excerpt_en="Summary.",
                     content_md=f"正文 {i}", content_en_md=f"English body {i} prose.", status="published",
                     tags=["MCP", "AdCP"] if i % 2 else ["CTV"], players=["Meta"] if i % 2 else ["Amazon Ads"],
                     category="platform", published_at=T0 + timedelta(days=i), **extra)
            for i in range(8)
        ]
        db.add_all(rows)


def soup(client, path):
    response = client.get(path)
    assert response.status_code == 200, path
    return BeautifulSoup(response.text, "html.parser")


def test_modified_at_prefers_content_time_and_ignores_admin_updates():
    base = dict(published_at=T0, updated_at=T0 + timedelta(days=9), content_updated_at=None)
    assert blog_seo.modified_at(type("P", (), base)) == T0
    edited = type("P", (), {**base, "content_updated_at": T0 + timedelta(days=2)})
    assert blog_seo.modified_at(edited) == T0 + timedelta(days=2)
    stale = type("P", (), {**base, "content_updated_at": T0 - timedelta(days=1)})
    assert blog_seo.modified_at(stale) == T0
    draft = type("P", (), {"published_at": None, "updated_at": T0, "content_updated_at": None})
    assert blog_seo.modified_at(draft) == T0


def test_meta_description_is_trimmed_on_a_word_boundary():
    long_en = "word " * 100
    out = blog_seo.meta_description(long_en)
    assert len(out) <= 160 and out.endswith("…") and "  " not in out
    assert blog_seo.meta_description("short text") == "short text"
    assert len(blog_seo.meta_description("汉" * 300)) <= 110


def test_every_sitemap_url_has_lastmod_from_content_time(client):
    edited = T0 + timedelta(days=3)
    with Session.begin() as db:
        db.add_all([
            BlogPost(slug="edited", title="改过", content_md="正文", status="published", published_at=T0,
                     content_updated_at=edited, updated_at=edited + timedelta(days=30)),
            BlogPost(slug="never-dated", title="无日期", content_md="正文", status="published"),
        ])
    root = ET.fromstring(client.get("/sitemap.xml").content)
    urls = root.findall("sm:url", NS)
    by_loc = {u.findtext("sm:loc", namespaces=NS): u.findtext("sm:lastmod", namespaces=NS) for u in urls}
    # Chinese-only research articles: those URLs have dates; listings with no article behind them (English, daily) have none.
    dated = {loc for loc, v in by_loc.items() if v}
    assert {loc for loc in by_loc if "/post/" in loc or "/about" in loc or "/go/" in loc} <= dated
    assert {f"{ORIGIN}/?lang=zh", f"{ORIGIN}/?section=all&lang=zh", f"{ORIGIN}/?section=research&lang=zh"} <= dated
    assert all(by_loc[f"{ORIGIN}/{path}lang=en"] is None for path in ("?", "?section=all&", "?section=research&", "?section=daily&"))
    assert by_loc[f"{ORIGIN}/?section=daily&lang=zh"] is None
    assert datetime.fromisoformat(by_loc[f"{ORIGIN}/post/edited?lang=zh"]) == edited
    assert f"{ORIGIN}/about?lang=en" in by_loc and f"{ORIGIN}/?section=all&lang=zh" in by_loc


def test_article_shows_published_and_updated_dates_matching_json_ld(client):
    with Session.begin() as db:
        db.add(BlogPost(slug="dated", title="有更新", title_en="Updated piece", content_md="正文", content_en_md="English text body.",
                        status="published", published_at=T0, content_updated_at=T0 + timedelta(days=3)))
    for lang in ("en", "zh"):
        page = soup(client, f"/post/dated?lang={lang}")
        times = [t["datetime"] for t in page.select(".byline time")]
        assert [datetime.fromisoformat(value) for value in times] == [T0, T0 + timedelta(days=3)]
        node = next(n for n in json.loads(page.select_one('script[type="application/ld+json"]').string)["@graph"]
                    if n["@type"] == "TechArticle")
        assert node["datePublished"] == times[0] and node["dateModified"] == times[1]
        assert page.select_one('meta[property="article:modified_time"]')["content"] == times[1]
    assert "Updated" in soup(client, "/post/dated?lang=en").select_one(".byline").get_text()
    assert "最后更新" in soup(client, "/post/dated?lang=zh").select_one(".byline").get_text()
    assert "- Updated: " in client.get("/post/dated.md?lang=en").text


def test_article_without_edits_shows_only_published_date(client):
    with Session.begin() as db:
        db.add(BlogPost(slug="plain", title="普通", content_md="正文", status="published", published_at=T0,
                        content_updated_at=T0, updated_at=T0 + timedelta(days=5)))
    page = soup(client, "/post/plain?lang=zh")
    assert len(page.select(".byline time")) == 1
    node = next(n for n in json.loads(page.select_one('script[type="application/ld+json"]').string)["@graph"]
                if n["@type"] == "TechArticle")
    assert datetime.fromisoformat(node["dateModified"]) == T0


def test_content_edit_moves_content_time_but_admin_edit_does_not(human):
    created = human.post("/api/v1/posts", json={"slug": "life", "title": "测试", "content_md": "一"}).json()
    path = "/api/v1/posts/" + created["id"]
    published = human.post(path + "/publish", json={"version": created["version"]}).json()
    first = datetime.fromisoformat(published["content_updated_at"])
    assert first == datetime.fromisoformat(published["published_at"])
    pinned = human.patch(path, json={"version": published["version"], "featured": True}).json()
    assert datetime.fromisoformat(pinned["content_updated_at"]) == first
    edited = human.patch(path, json={"version": pinned["version"], "content_md": "二"}).json()
    assert datetime.fromisoformat(edited["content_updated_at"]) > first


def test_about_page_both_editions(client):
    for lang, h1, ld_lang in (("en", "About Agentic Ads Insights", "en"), ("zh", "关于智能体广告洞察", "zh-CN")):
        page = soup(client, f"/about?lang={lang}")
        assert page.main.h1.get_text() == h1 and page.html["lang"] == ("en" if lang == "en" else "zh-CN")
        assert page.select_one('link[rel="canonical"]')["href"] == f"{ORIGIN}/about?lang={lang}"
        assert {t["hreflang"] for t in page.select('link[rel="alternate"][hreflang]')} == {"zh", "en", "x-default"}
        assert len(page.select("main h2")) >= 4
        graph = json.loads(page.select_one('script[type="application/ld+json"]').string)["@graph"]
        assert {n["@type"] for n in graph} == {"Organization", "AboutPage"}
        assert next(n for n in graph if n["@type"] == "AboutPage")["inLanguage"] == ld_lang
        # No external script: only the same-origin analytics loader, which does nothing unless GTM is configured.
        assert [s["src"].split("?")[0] for s in page.find_all("script", src=True)] == ["/static/about.js"]
    assert client.get("/about?lang=fr").status_code == 200
    assert f"{ORIGIN}/about?lang=en" in client.get("/llms.txt").text


def test_footer_links_to_about(client):
    page = soup(client, "/?lang=en")
    assert any(a["href"] == "/about?lang=en" for a in page.select("footer a"))


def test_related_articles_are_internal_same_language_and_exclude_self(client):
    add_posts()
    with Session.begin() as db:
        db.add(BlogPost(slug="zh-only", title="仅中文", content_md="正文", status="published", published_at=T0,
                        tags=["MCP"], players=["Meta"]))
    page = soup(client, "/post/story-1?lang=en")
    links = [a["href"] for a in page.select(".related a")]
    assert 3 <= len(links) <= 5
    assert all(link.startswith(f"{ORIGIN}/post/") and link.endswith("lang=en") for link in links)
    assert f"{ORIGIN}/post/story-1?lang=en" not in links and not any("zh-only" in link for link in links)
    # same players/tags outrank unrelated posts
    assert links[0].split("/post/")[1].startswith(("story-3", "story-5", "story-7"))
    zh = soup(client, "/post/story-1?lang=zh")
    assert "相关文章" in zh.select_one(".related h2").get_text()
    assert any("zh-only" in a["href"] for a in zh.select(".related a"))


def test_single_article_has_no_related_block(client):
    with Session.begin() as db:
        db.add(BlogPost(slug="solo", title="唯一", content_md="正文", status="published"))
    assert not soup(client, "/post/solo?lang=zh").select(".related")


def test_related_posts_ranking_unit():
    mk = lambda i, **kw: type("P", (), dict(id=str(i), slug=f"p{i}", title=f"T{i}", title_en=f"E{i}", excerpt="", excerpt_en="",
                              content_md="中文", content_en_md="English prose here.", category="platform", tags=[], players=[],
                              author_name="FeedMob Research", published_at=T0 + timedelta(days=i), updated_at=T0, ) | kw)
    me = mk(0, tags=["MCP"])
    pool = [me, mk(1), mk(2, tags=["mcp"]), mk(30)]
    out = blog_render.related_posts(me, pool, "en", limit=2)
    assert [r["slug"] for r in out] == ["p2", "p1"]


def test_section_pages_are_server_rendered(client):
    add_posts()
    with Session.begin() as db:
        db.add(BlogPost(slug="brief", title="日报", title_en="Brief", content_md="正文", content_en_md="English brief prose.",
                        author_name="FeedMob AI Daily", status="published", published_at=T0))
    research = soup(client, "/?section=research&lang=en")
    assert research.main.h1.get_text() == "Deep dives"
    hrefs = [a["href"] for a in research.select("main .row h3 a")]
    assert len(hrefs) == 8 and not any("brief" in h for h in hrefs)
    daily = soup(client, "/?section=daily&lang=en")
    assert [a["href"] for a in daily.select("main .row h3 a")] == [f"{ORIGIN}/post/brief?lang=en"]
    assert research.select_one('[data-section="research"]')["aria-current"] == "page"
    assert research.title.string != soup(client, "/?lang=en").title.string
    assert research.select_one('meta[name="description"]')["content"] != soup(client, "/?lang=en").select_one('meta[name="description"]')["content"]


def test_long_descriptions_and_titles_are_trimmed_for_search(client):
    long_en = "Sentence about advertising agents. " * 20
    with Session.begin() as db:
        db.add(BlogPost(slug="long", title="长", title_en="A very long English headline about agentic advertising protocols and platforms " * 2,
                        excerpt_en=long_en, content_md="正文", content_en_md="English body text here.", status="published"))
    page = soup(client, "/post/long?lang=en")
    assert len(page.select_one('meta[name="description"]')["content"]) <= 160
    assert "Agentic Ads Insights" not in page.title.string  # suffix dropped when the title is already long
    assert page.main.select_one(".post-lede").get_text().strip() == long_en.strip()


@pytest.mark.parametrize("path", ["/", "/about", "/sitemap.xml", "/robots.txt", "/llms.txt", "/feed.xml", "/post/story-1"])
def test_head_requests_succeed(client, path):
    add_posts()
    response = client.head(path)
    assert response.status_code == 200 and response.content == b""


def test_unknown_txt_and_post_are_404(client):
    assert client.get("/nothing-here-1234.txt").status_code == 404
    assert client.get("/post/missing").status_code == 404


# ---- IndexNow ----

KEY = "0123456789abcdef0123456789abcdef"


def wait_for_indexnow():
    for thread in threading.enumerate():
        if thread.name == "indexnow":
            thread.join(5)


def test_indexnow_is_inert_without_key(human, monkeypatch):
    calls = []
    monkeypatch.setattr(indexnow, "submit", lambda urls: calls.append(urls))
    assert client_get_status(human, f"/{KEY}.txt") == 404
    created = human.post("/api/v1/posts", json={"slug": "quiet", "title": "t", "content_md": "x"}).json()
    human.post(f"/api/v1/posts/{created['id']}/publish", json={"version": created["version"]}).raise_for_status()
    wait_for_indexnow()
    assert calls == []


def client_get_status(client, path):
    return client.get(path).status_code


def test_indexnow_key_file_and_submission_on_publish_and_update(human, monkeypatch):
    monkeypatch.setattr(config(), "indexnow_key", KEY)
    sent = []
    monkeypatch.setattr(indexnow, "submit", lambda urls: sent.append(list(urls)))
    key_page = human.get(f"/{KEY}.txt")
    assert key_page.status_code == 200 and key_page.text == KEY and key_page.headers["content-type"].startswith("text/plain")
    assert human.get("/wrongkey1234.txt").status_code == 404

    created = human.post("/api/v1/posts", json={"slug": "pinged", "title": "标题", "content_md": "正文", "content_en_md": "English text."}).json()
    wait_for_indexnow()
    assert sent == []  # drafts are never submitted
    path = f"/api/v1/posts/{created['id']}"
    published = human.post(path + "/publish", json={"version": created["version"]}).json()
    wait_for_indexnow()
    assert sent == [[f"{ORIGIN}/post/pinged?lang=zh", f"{ORIGIN}/post/pinged?lang=en"]]
    human.patch(path, json={"version": published["version"], "content_md": "新正文"}).raise_for_status()
    wait_for_indexnow()
    assert len(sent) == 2 and sent[1] == sent[0]


def test_indexnow_failure_does_not_block_saving(human, monkeypatch):
    monkeypatch.setattr(config(), "indexnow_key", KEY)

    def boom(*args, **kwargs):
        raise RuntimeError("network down")

    monkeypatch.setattr(indexnow.httpx, "post", boom)
    created = human.post("/api/v1/posts", json={"slug": "resilient", "title": "t", "content_md": "x"}).json()
    response = human.post(f"/api/v1/posts/{created['id']}/publish", json={"version": created["version"]})
    assert response.status_code == 200 and response.json()["status"] == "published"
    wait_for_indexnow()
    assert indexnow.submit([f"{ORIGIN}/post/resilient?lang=zh"]) is False


def test_indexnow_payload(monkeypatch):
    monkeypatch.setattr(config(), "indexnow_key", KEY)
    captured = {}

    class Response:
        status_code = 200

    def fake_post(url, json, timeout):
        captured.update(url=url, json=json, timeout=timeout)
        return Response()

    monkeypatch.setattr(indexnow.httpx, "post", fake_post)
    assert indexnow.submit([f"{ORIGIN}/post/a?lang=zh", f"{ORIGIN}/post/a?lang=zh"]) is True
    assert captured["url"] == "https://api.indexnow.org/indexnow"
    assert captured["json"] == {"host": "agentic-ads.techmob.net", "key": KEY, "keyLocation": f"{ORIGIN}/{KEY}.txt",
                                "urlList": [f"{ORIGIN}/post/a?lang=zh"]}


def test_indexnow_key_must_be_well_formed():
    from pydantic import ValidationError
    from app.config import Config
    with pytest.raises(ValidationError):
        Config(indexnow_key="short")
    with pytest.raises(ValidationError):
        Config(indexnow_key="has spaces and slashes/../1234")
    assert Config(indexnow_key="").indexnow_key == ""


def test_feed_uses_rfc822_dates_and_self_link(client):
    add_posts()
    feed = ET.fromstring(client.get("/feed.xml").content)
    from email.utils import parsedate_to_datetime
    dates = [item.findtext("pubDate") for item in feed.findall("channel/item")]
    assert dates and all(parsedate_to_datetime(d).tzinfo is not None for d in dates)
    assert feed.find("channel/{http://www.w3.org/2005/Atom}link").get("href") == f"{ORIGIN}/feed.xml"
