from datetime import datetime, timezone
from xml.etree import ElementTree as ET

from bs4 import BeautifulSoup
from app.config import config
from app.models import BlogPost, Session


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
    assert set(entries) == {*editions.values(), *(f"{ORIGIN}/post/{slug}?lang=zh"
                            for slug in ("no-en", "placeholder", "copied"))}
    for code, loc in editions.items():
        alternates = {t.get("hreflang"): t.get("href") for t in entries[loc].findall("xhtml:link", NS)}
        assert alternates == editions
        assert datetime.fromisoformat(entries[loc].findtext("sm:lastmod", namespaces=NS)) == date
        response = client.get(f"/post/{SLUG}?lang={code}&utm_source=qa")
        assert response.status_code == 200 and head_links(response) == (loc, editions)
    assert head_links(client.get(f"/post/{SLUG}?utm_source=qa")) == (editions["zh"], editions)
    assert client.get(f"/api/public/posts/{SLUG}").json()["edition_urls"] == editions
    for slug in ("no-en", "placeholder", "copied"):
        zh = f"{ORIGIN}/post/{slug}?lang=zh"
        assert entries[zh].find("sm:lastmod", NS) is None
        assert head_links(client.get(f"/post/{slug}?lang=en")) == (zh, {"zh": zh})
    for slug in ("missing", "draft", "archived", "deleted"):
        page = client.get(f"/post/{slug}")
        assert page.status_code == 404 and head_links(page) == (None, {})
        assert client.get(f"/api/public/posts/{slug}").status_code == 404
    assert f"Sitemap: {ORIGIN}/sitemap.xml" in client.get("/robots.txt").text.splitlines()
    sections = {code: f"{ORIGIN}/?section=daily&lang={code}" for code in ("zh", "en")}
    response = client.get("/?section=daily&lang=en&utm_source=qa")
    assert "&amp;lang=en" in response.text and head_links(response) == (sections["en"], sections)


def test_sitemap_follows_publish_and_withdrawal(human):
    created = human.post("/api/v1/posts", json={"slug": "lifecycle", "title": "测试文章",
                         "content_md": "文章内容", "content_en_md": "English copy."}).json()
    path = "/api/v1/posts/" + created["id"]
    assert "lifecycle" not in human.get("/sitemap.xml").text
    published = human.post(path + "/publish", json={"version": created["version"]}).json()
    assert "lifecycle?lang=en" in human.get("/sitemap.xml").text
    updated = human.patch(path, json={"version": published["version"], "content_en_md": ""}).json()
    xml = human.get("/sitemap.xml").text
    assert "lifecycle?lang=zh" in xml and "lifecycle?lang=en" not in xml and "lastmod" not in xml
    human.post(path + "/unpublish", json={"version": updated["version"]}).raise_for_status()
    assert "lifecycle" not in human.get("/sitemap.xml").text
    assert head_links(human.get("/post/lifecycle")) == (None, {})


def test_sitemap_includes_articles_beyond_public_list_page_limit(client):
    with Session.begin() as db:
        db.add_all(BlogPost(slug=f"story-{i}", title=f"文章 {i}", content_md="存档正文",
                            status="published") for i in range(55))
    xml = ET.fromstring(client.get("/sitemap.xml").content)
    assert len(xml.findall("sm:url", NS)) == 55
