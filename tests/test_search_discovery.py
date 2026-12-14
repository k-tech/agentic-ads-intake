from datetime import datetime, timedelta, timezone
from xml.etree import ElementTree as ET

from bs4 import BeautifulSoup
from sqlalchemy import select
from app.config import config
from app.models import BlogPost, Item, Session, Source


NS = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9", "xhtml": "http://www.w3.org/1999/xhtml"}
ORIGIN = "https://agentic-ads.techmob.net"
SLUG = "ai-article-20261202-2218a6"


def head_links(response):
    head = BeautifulSoup(response.text, "html.parser").head
    canonical = head.select_one('link[rel="canonical"]')
    return (canonical["href"] if canonical else None,
            {tag["hreflang"]: tag["href"] for tag in head.select('link[rel="alternate"][hreflang]')})


def test_anonymous_sitemap_and_canonical_editions(client, monkeypatch):
    monkeypatch.setattr(config(), "public_url", ORIGIN + "/")
    date = datetime(2026, 12, 2, 12, tzinfo=timezone.utc)
    with Session.begin() as db:
        db.add_all([
            BlogPost(slug=SLUG, title="IAB 指南", title_en="IAB guide", content_md="中文内容",
                     content_en_md="The published English guide.", status="published", published_at=date),
            BlogPost(slug="no-en", title="中文", content_md="中文内容", content_en_md=" \n", status="published"),
            BlogPost(slug="placeholder", title="待翻译", content_md="中文内容", content_en_md="Translation pending.",
                     status="published"),
            BlogPost(slug="copied", title="原文", content_md="中文内容", content_en_md="中文内容", status="published"),
            BlogPost(slug="empty", title="仅标题", status="published"),
            BlogPost(slug="draft", title="草稿", content_md="草稿内容", status="draft"),
            BlogPost(slug="archived", title="撤下", content_md="曾经可见", status="archived"),
            BlogPost(slug="deleted", title="回收站", content_md="已删除", status="published", deleted_at=date),
        ])
    editions = {code: f"{ORIGIN}/post/{SLUG}?lang={code}" for code in ("zh", "en")}
    response = client.get("/sitemap.xml")
    assert response.status_code == 200 and response.headers["content-type"].startswith("application/xml")
    entries = {url.findtext("sm:loc", namespaces=NS): url
               for url in ET.fromstring(response.content).findall("sm:url", NS)}
    static_pages = {
        f"{ORIGIN}{path}{code}"
        for path in ("/?lang=", "/?section=research&lang=", "/?section=daily&lang=", "/?section=all&lang=",
                     "/go/agentic-advertising/?lang=", "/about?lang=")
        for code in ("zh", "en")
    }
    zh_only = {f"{ORIGIN}/post/{slug}?lang=zh" for slug in ("no-en", "placeholder", "copied")}
    assert set(entries) == static_pages | set(editions.values()) | zh_only
    alternates = {**editions, "x-default": editions["en"]}
    for code, loc in editions.items():
        assert {t.get("hreflang"): t.get("href") for t in entries[loc].findall("xhtml:link", NS)} == alternates
        assert datetime.fromisoformat(entries[loc].findtext("sm:lastmod", namespaces=NS)) == date
        response = client.get(f"/post/{SLUG}?lang={code}&utm_source=qa")
        assert response.status_code == 200 and head_links(response) == (loc, alternates)
    assert head_links(client.get(f"/post/{SLUG}?utm_source=qa")) == (editions["en"], alternates)
    assert client.get(f"/api/public/posts/{SLUG}").json()["edition_urls"] == editions
    with Session() as db:
        fallback = {slug: db.scalar(select(BlogPost.updated_at).where(BlogPost.slug == slug))
                    for slug in ("no-en", "placeholder", "copied")}
    for slug in ("no-en", "placeholder", "copied"):
        zh = f"{ORIGIN}/post/{slug}?lang=zh"
        # No publication or edit time: the row's own update time is the only date there is.
        assert datetime.fromisoformat(entries[zh].findtext("sm:lastmod", namespaces=NS)) == fallback[slug]
        assert head_links(client.get(f"/post/{slug}?lang=en")) == (zh, {"zh": zh, "x-default": zh})
    def lastmod(path):
        value = entries[f"{ORIGIN}{path}"].findtext("sm:lastmod", namespaces=NS)
        return datetime.fromisoformat(value) if value else None

    # Listing pages follow the newest article of their own language and section.
    assert lastmod("/?lang=en") == lastmod("/?section=all&lang=en") == lastmod("/?section=research&lang=en") == date
    assert lastmod("/?lang=zh") == max([date, *fallback.values()])
    assert lastmod("/?section=daily&lang=en") is None and lastmod("/?section=daily&lang=zh") is None
    assert lastmod("/about?lang=en") == lastmod("/about?lang=zh") is not None
    for slug in ("missing", "draft", "archived", "deleted"):
        page = client.get(f"/post/{slug}")
        assert page.status_code == 404 and head_links(page) == (None, {})
        assert client.get(f"/api/public/posts/{slug}").status_code == 404
    assert f"Sitemap: {ORIGIN}/sitemap.xml" in client.get("/robots.txt").text.splitlines()
    sections = {code: f"{ORIGIN}/?section=daily&lang={code}" for code in ("zh", "en")}
    response = client.get("/?section=daily&lang=en&utm_source=qa")
    assert "&amp;lang=en" in response.text
    assert head_links(response) == (sections["en"], {**sections, "x-default": sections["en"]})


def test_sitemap_follows_publish_and_withdrawal(human):
    created = human.post("/api/v1/posts", json={"slug": "lifecycle", "title": "测试文章",
                         "content_md": "文章内容", "content_en_md": "English copy."}).json()
    path = "/api/v1/posts/" + created["id"]
    assert "lifecycle" not in human.get("/sitemap.xml").text
    published = human.post(path + "/publish", json={"version": created["version"]}).json()
    assert "lifecycle?lang=en" in human.get("/sitemap.xml").text
    updated = human.patch(path, json={"version": published["version"], "content_en_md": ""}).json()
    xml = human.get("/sitemap.xml").text
    assert "lifecycle?lang=zh" in xml and "lifecycle?lang=en" not in xml
    lastmods = {url.findtext("sm:loc", namespaces=NS): url.findtext("sm:lastmod", namespaces=NS)
                for url in ET.fromstring(xml.encode()).findall("sm:url", NS)}
    origin = config().public_url.rstrip("/")
    edited = datetime.fromisoformat(updated["content_updated_at"])
    assert edited > datetime.fromisoformat(published["published_at"])
    assert datetime.fromisoformat(lastmods[f"{origin}/post/lifecycle?lang=zh"]) == edited
    assert datetime.fromisoformat(lastmods[f"{origin}/?lang=zh"]) == edited
    assert lastmods[f"{origin}/?lang=en"] is None  # no English article left: no date rather than a made-up one
    human.post(path + "/unpublish", json={"version": updated["version"]}).raise_for_status()
    assert "lifecycle" not in human.get("/sitemap.xml").text
    assert head_links(human.get("/post/lifecycle")) == (None, {})


def test_sitemap_includes_articles_beyond_public_list_page_limit(client, monkeypatch):
    monkeypatch.setattr(config(), "public_url", ORIGIN)
    with Session.begin() as db:
        db.add_all(BlogPost(slug=f"story-{i}", title=f"文章 {i}", content_md="存档正文",
                            status="published") for i in range(55))
    xml = ET.fromstring(client.get("/sitemap.xml").content)
    article_urls = [loc.text for loc in xml.findall("sm:url/sm:loc", NS) if loc.text.startswith(f"{ORIGIN}/post/")]
    assert sorted(article_urls) == sorted(f"{ORIGIN}/post/story-{i}?lang=zh" for i in range(55))


def test_first_response_and_feed_use_the_public_edition(client, monkeypatch):
    monkeypatch.setattr(config(), "public_url", ORIGIN)
    titles = {"zh": 'IAB <测试> & "受众"', "en": 'IAB <study> & "audiences"'}
    excerpts = {"zh": '摘要 <script>示例</script> & "说明"', "en": 'Summary <script>example</script> & "notes"'}
    source_url = "https://example.org/source?a=1&b=2"
    bodies = {
        "zh": f"## 中文正文\n\n只有这版有的分析。\n\n[原文链接]({source_url})",
        "en": f"## English analysis\n\nFull body only.\n\n[Read the original]({source_url})",
    }
    for language in bodies:
        bodies[language] += '\n\n<script>alert(1)</script> [Invalid](javascript:alert(1))\n\n| A | B |\n| --- | --- |\n| C | D |'
    with Session.begin() as db:
        source = Source(name="AdCP 官方版本记录", url="https://example.org/feed", proposed_by="tester")
        db.add(source)
        db.flush()
        cited = Item(title="Original source title", url=source_url, dedupe_key="cited", status="candidate",
                     source_id=source.id, summary_en="Source summary", evidence="<script>original quote</script>")
        dismissed = Item(title="Dismissed source", url="https://example.org/dismissed", dedupe_key="dismissed", status="dismissed")
        db.add_all([cited, dismissed])
        db.flush()
        db.add(BlogPost(slug=SLUG, title=titles["zh"], title_en=titles["en"], excerpt=excerpts["zh"],
                        excerpt_en=excerpts["en"], content_md=bodies["zh"], content_en_md=bodies["en"],
                        source_item_ids=[cited.id, dismissed.id], status="published"))

    for code, brand in (("zh", "智能体广告洞察"), ("en", "Agentic Ads Insights")):
        loc = f"{ORIGIN}/post/{SLUG}?lang={code}"
        home = BeautifulSoup(client.get("/?lang=" + code).text, "html.parser")
        assert home.main.find("a", href=loc).get_text() == titles[code]
        response = client.get(f"/post/{SLUG}?lang={code}&utm_source=qa")
        page = BeautifulSoup(response.text, "html.parser")
        assert response.status_code == 200
        assert page.html["lang"] == ("zh-CN" if code == "zh" else "en")
        assert page.main.h1.get_text() == titles[code]
        assert page.select_one("main .post-lede").get_text() == excerpts[code]
        assert not page.main.find("script") and not page.head.find("study")
        assert page.title.string == f"{titles[code]} · {brand}"
        assert page.select_one('meta[property="og:title"]')["content"] == page.title.string
        assert page.select_one('meta[name="twitter:title"]')["content"] == page.title.string
        for selector in ('[name="description"]', '[property="og:description"]', '[name="twitter:description"]'):
            assert page.select_one("meta" + selector)["content"] == excerpts[code]
        assert page.select_one('meta[property="og:image"]')["content"] == ORIGIN + "/static/edition-cover.webp"
        assert page.select_one('link[rel="canonical"]')["href"] == loc
        assert {link["hreflang"] for link in page.select('head link[hreflang]')} == {"zh", "en", "x-default"}
        prose = page.select_one("main .prose")
        expected, other = ("Full body only.", "只有这版有的分析。") if code == "en" else ("只有这版有的分析。", "Full body only.")
        assert expected in prose.get_text() and other not in prose.get_text()
        assert prose.select_one("#sec-1").name == "h2"
        assert prose.select_one(".table-wrap tbody td").get_text() == "C"
        assert [link["href"] for link in prose.select("a")] == [source_url]
        refs = page.select("main .refs .ref-title")
        assert [link["href"] for link in refs] == [source_url]
        assert refs[0].get_text(strip=True).startswith("Original source title")
        assert page.select_one(".ref-meta").get_text() == ("AdCP Official Release Notes" if code == "en" else "AdCP 官方版本记录")

    feed = ET.fromstring(client.get("/feed.xml").content)
    item = feed.find("./channel/item")
    zh_page = client.get(f"/post/{SLUG}?lang=zh")
    assert item.findtext("link") == head_links(zh_page)[0] == f"{ORIGIN}/post/{SLUG}?lang=zh"
    assert item.findtext("title") == titles["zh"] and item.findtext("description") == excerpts["zh"]
    assert item.find("guid").get("isPermaLink") == "true"
    assert item.findtext("guid") == f"{ORIGIN}/post/{SLUG}"


def test_first_response_respects_visibility_and_missing_editions(client):
    with Session.begin() as db:
        db.add_all([
            BlogPost(slug="zh-only", title="真实标题", excerpt="  ", content_md="已有中文正文", status="published",
                     title_en="Stale translation", excerpt_en="Stale summary", content_en_md="Translation pending"),
            BlogPost(slug="withdrawn", title="Withdrawn headline", content_md="已撤下", status="draft"),
            BlogPost(slug="archived", title="Archived headline", content_md="已归档", status="archived"),
            BlogPost(slug="deleted", title="Deleted headline", content_md="已删除", status="published",
                     deleted_at=datetime.now(timezone.utc)),
        ])
    en = BeautifulSoup(client.get("/post/zh-only?lang=en").text, "html.parser")
    assert not en.main.h1 and en.title.string == "Agentic Ads Insights"
    assert "This edition is unavailable" in en.main.get_text()
    assert en.main.a["href"].endswith("/post/zh-only?lang=zh")
    assert "Stale" not in str(en) and not en.select('head link[hreflang="en"]')
    zh = BeautifulSoup(client.get("/post/zh-only").text, "html.parser")
    assert zh.main.h1.string == "真实标题" and not zh.select_one(".post-lede")
    assert "已有中文正文" in zh.select_one(".prose").get_text()
    assert zh.select_one('meta[name="description"]')["content"] == "来自 FeedMob 广告从业者的解读、判断与实践。"
    home = BeautifulSoup(client.get("/?lang=en").text, "html.parser")
    assert home.html["lang"] == "en" and "真实标题" not in home.main.get_text()
    assert "No English articles yet." in home.main.get_text()
    feed = ET.fromstring(client.get("/feed.xml").content)
    assert len(feed.findall("./channel/item")) == 1
    for slug in ("withdrawn", "deleted", "archived", "missing"):
        response = client.get("/post/" + slug)
        assert response.status_code == 404
        assert slug + " headline" not in response.text.lower()
        assert head_links(response) == (None, {})


def test_initial_home_list_is_bounded(client):
    with Session.begin() as db:
        db.add_all(BlogPost(slug=f"entry-{i}", title=f"文章 {i}", content_md="正文", status="published")
                   for i in range(20))
    home = BeautifulSoup(client.get("/?lang=zh").text, "html.parser")
    assert len(home.select("main a[href]")) == 12


def test_first_response_for_all_posts_lists_every_public_edition(client, monkeypatch):
    monkeypatch.setattr(config(), "public_url", ORIGIN)
    start = datetime(2026, 11, 1, 17, tzinfo=timezone.utc)
    with Session.begin() as db:
        db.add_all([
            BlogPost(slug=f"archive-{i}", title=f"文章 <{i}>", title_en=f"Article <{i}>",
                     content_md="中文正文", content_en_md="Published English body.", status="published",
                     published_at=start + timedelta(days=i), featured=i == 0)
            for i in range(25)
        ])
        db.add_all([
            BlogPost(slug="zh-only", title="仅中文", content_md="只有中文正文", content_en_md="Translation pending.",
                     status="published", published_at=start - timedelta(days=1)),
            BlogPost(slug="draft", title="草稿", content_md="草稿正文", status="draft"),
            BlogPost(slug="archived", title="已下架", content_md="曾发布的正文", status="archived"),
            BlogPost(slug="deleted", title="已删除", content_md="已删除的正文", status="published", deleted_at=start),
        ])

    for lang, heading, title_prefix, day in (
        ("zh", "全部文章", "文章", "11月26日"),
        ("en", "All posts", "Article", "Nov 26"),
    ):
        response = client.get(f"/?section=all&lang={lang}&utm_source=qa")
        assert response.status_code == 200
        page = BeautifulSoup(response.text, "html.parser")
        assert page.select_one("#archive h1").get_text() == heading
        assert page.select_one('.sections a[aria-current="page"]').get_text() == heading
        assert page.select_one("#archive time span").get_text() == day
        links = [(link.get_text(), link["href"]) for link in page.select("#post-list .row h3 a[href]")]
        expected = [(f"{title_prefix} <{i}>", f"{ORIGIN}/post/archive-{i}?lang={lang}") for i in reversed(range(25))]
        if lang == "zh":
            expected.append(("仅中文", f"{ORIGIN}/post/zh-only?lang={lang}"))
        assert links == expected
        assert "Published English body." not in page.main.get_text()
        assert head_links(response)[0] == f"{ORIGIN}/?section=all&lang={lang}"


def test_english_first_filters_untranslated_copy_and_preserves_attributions(client):
    with Session.begin() as db:
        db.add_all([
            BlogPost(slug="mixed", title="中文标题", title_en="中文标题", excerpt_en="IAB field notes",
                     content_md="中文正文", content_en_md="## FeedMob 视角 / What This Means for Ad Teams\n\n"
                     "We tested the Tencent (腾讯) integration.\n\n> Original quotation: 来自原文的引语。", status="published"),
            BlogPost(slug="untranslated", title="仅中文", title_en="Old English heading",
                     content_md="中文正文", content_en_md="## Overview\n\nCTV 关于广告效果的中文整段说明。",
                     featured=True, status="published"),
        ])
    home = BeautifulSoup(client.get("/?utm_source=qa").text, "html.parser")
    assert home.html["lang"] == "en"
    assert [a.get_text() for a in home.select("main a")] == ["IAB field notes"]
    assert [a["href"].split("?")[-1] for a in home.select("main a")] == ["lang=en"]
    zh = BeautifulSoup(client.get("/?lang=zh").text, "html.parser")
    assert sorted(a.get_text() for a in zh.select("main a")) == ["中文标题", "仅中文"]
    page = BeautifulSoup(client.get("/post/mixed?utm_source=qa").text, "html.parser")
    assert page.html["lang"] == "en" and page.h1.get_text() == "IAB field notes"
    assert BeautifulSoup(client.get("/post/untranslated").text, "html.parser").html["lang"] == "zh-CN"
    assert "Read in Chinese" in client.get("/post/untranslated?lang=en").text
    detail = client.get("/api/public/posts/mixed").json()
    assert list(detail["edition_urls"]) == ["zh", "en"]
    assert "FeedMob 视角" not in detail["content_en_md"] and "来自原文的引语" in detail["content_en_md"]
    overview = {p["slug"]: p for p in client.get("/api/public/overview").json()["posts"]}
    assert overview["mixed"]["display_title_en"] == detail["display_title_en"] == page.h1.get_text()
    assert list(overview["untranslated"]["edition_urls"]) == ["zh"]


def test_english_metadata_with_pending_editor_note_uses_clean_fallback(client):
    with Session.begin() as db:
        db.add(BlogPost(slug="pending-title", title="中文标题",
                        title_en="IAB Video Advertising Guidelines for Media Buyers（待翻译）",
                        excerpt_en="Findings from the IAB guide.", content_md="中文正文",
                        content_en_md="We compared the published guidelines.", status="published"))
    page = BeautifulSoup(client.get("/post/pending-title?lang=en").text, "html.parser")
    assert page.h1.get_text() == "Findings from the IAB guide."
    assert "待翻译" not in page.title.get_text()
    assert "待翻译" not in BeautifulSoup(client.get("/?lang=en").text, "html.parser").main.get_text()
