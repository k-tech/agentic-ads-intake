import json
from datetime import datetime, timezone
from types import SimpleNamespace
from xml.etree import ElementTree as ET

from app import blog_seo
from app.config import config


def _sample_post(**overrides):
    defaults = dict(
        id="post-1",
        slug="agentic-advertising-2026-landscape",
        title="2026 智能体广告全景",
        title_en="Agentic Advertising in 2026",
        excerpt="中文摘要。",
        excerpt_en="English summary.",
        content_md="## 结论\n\n中文正文。",
        content_en_md="## Summary\n\nEnglish body prose.",
        category="market_map",
        author_name="FeedMob Research",
        reading_minutes=6,
        players=["Amazon Ads", "Meta"],
        tags=["MCP", "AdCP", "智能体广告"],
        published_at=datetime(2026, 11, 24, 9, 0, tzinfo=timezone.utc),
        updated_at=datetime(2026, 11, 24, 9, 0, tzinfo=timezone.utc),
        version=1,
    )
    defaults.update(overrides)
    return SimpleNamespace(**defaults)


def test_sitemap_includes_hub_pages_and_x_default(monkeypatch):
    monkeypatch.setattr(config(), "public_url", "https://agentic-ads.techmob.net")
    post = _sample_post()
    zh_only = _sample_post(slug="zh-only", title_en="", excerpt_en="", content_en_md="")

    xml_bytes = blog_seo.sitemap_xml([post, zh_only])
    root = ET.fromstring(xml_bytes)
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9", "xhtml": "http://www.w3.org/1999/xhtml"}

    entries = {el.find("sm:loc", ns).text: el for el in root.findall("sm:url", ns)}
    assert "https://agentic-ads.techmob.net/?lang=en" in entries
    assert "https://agentic-ads.techmob.net/?lang=zh" in entries
    assert "https://agentic-ads.techmob.net/?section=research&lang=en" in entries
    assert "https://agentic-ads.techmob.net/go/agentic-advertising/?lang=en" in entries
    assert "https://agentic-ads.techmob.net/post/agentic-advertising-2026-landscape?lang=zh" in entries
    assert "https://agentic-ads.techmob.net/post/agentic-advertising-2026-landscape?lang=en" in entries
    assert "https://agentic-ads.techmob.net/post/zh-only?lang=zh" in entries
    assert "https://agentic-ads.techmob.net/post/zh-only?lang=en" not in entries

    bilingual = entries["https://agentic-ads.techmob.net/post/agentic-advertising-2026-landscape?lang=zh"]
    hreflangs = {link.attrib["hreflang"]: link.attrib["href"] for link in bilingual.findall("xhtml:link", ns)}
    assert hreflangs["x-default"] == "https://agentic-ads.techmob.net/post/agentic-advertising-2026-landscape?lang=en"

    zh_entry = entries["https://agentic-ads.techmob.net/post/zh-only?lang=zh"]
    zh_hreflangs = {link.attrib["hreflang"]: link.attrib["href"] for link in zh_entry.findall("xhtml:link", ns)}
    assert zh_hreflangs["x-default"] == "https://agentic-ads.techmob.net/post/zh-only?lang=zh"


def test_llms_txt_lists_deep_dives_daily_briefs_and_markdown_links(monkeypatch):
    monkeypatch.setattr(config(), "public_url", "https://agentic-ads.techmob.net")
    deep_dive = _sample_post()
    daily = _sample_post(
        slug="daily-briefing-2026-12-09",
        title="2026-12-09 日报",
        title_en="Daily Briefing 2026-12-09",
        author_name="FeedMob AI Daily",
    )

    text = blog_seo.llms_txt([deep_dive, daily])
    assert "# Agentic Ads Insights · 智能体广告洞察" in text
    assert "## Deep Dives / 深度研究" in text
    assert "## Recent Daily Briefs / 近期每日简报" in text
    assert "https://agentic-ads.techmob.net/post/agentic-advertising-2026-landscape.md?lang=en" in text
    assert "https://agentic-ads.techmob.net/post/agentic-advertising-2026-landscape.md?lang=zh" in text
    assert "https://agentic-ads.techmob.net/post/daily-briefing-2026-12-09.md?lang=en" in text


def test_article_markdown_includes_metadata_body_and_safe_references(monkeypatch):
    monkeypatch.setattr(config(), "public_url", "https://agentic-ads.techmob.net")
    post = _sample_post()
    refs = [
        {"title": "IAB Tech Lab AAMP", "url": "https://iabtechlab.com/aamp", "meta": "IAB Tech Lab · Nov 24, 2026"},
        {"title": "Unsafe", "url": "javascript:alert(1)", "meta": ""},
    ]

    md_en = blog_seo.article_markdown(post, refs, "en")
    assert md_en.startswith("# Agentic Advertising in 2026\n")
    assert "Canonical URL: https://agentic-ads.techmob.net/post/agentic-advertising-2026-landscape?lang=en" in md_en
    assert "Tags: MCP, AdCP\n" in md_en
    assert "## Primary Sources" in md_en
    assert "[IAB Tech Lab AAMP](https://iabtechlab.com/aamp)" in md_en
    assert "javascript:" not in md_en

    md_zh = blog_seo.article_markdown(post, refs, "zh")
    assert md_zh.startswith("# 2026 智能体广告全景\n")
    assert "Tags: MCP, AdCP, 智能体广告\n" in md_zh
    assert "## 原文出处" in md_zh


def test_article_json_ld_is_valid_and_escapes_script_breakout(monkeypatch):
    monkeypatch.setattr(config(), "public_url", "https://agentic-ads.techmob.net")
    post = _sample_post(title_en="Agentic </script><script>alert(1)</script> Ads")
    refs = [{"title": "Source", "url": "https://example.com/primary"}]

    data = blog_seo.article_json_ld(
        post, "en", "https://agentic-ads.techmob.net/post/agentic-advertising-2026-landscape?lang=en",
        "Agentic Ads Insights", post.title_en, "English summary.", refs,
        "https://agentic-ads.techmob.net", "Deep dives",
    )
    rendered = blog_seo.json_ld_script(data)
    assert "</script>" not in rendered
    parsed = json.loads(rendered)
    nodes = {node["@type"]: node for node in parsed["@graph"]}
    assert nodes["TechArticle"]["headline"] == post.title_en
    assert nodes["TechArticle"]["citation"] == ["https://example.com/primary"]
    assert nodes["TechArticle"]["keywords"] == "MCP, AdCP"
    assert [a["name"] for a in nodes["TechArticle"]["about"]] == ["Amazon Ads", "Meta"]
    assert len(nodes["BreadcrumbList"]["itemListElement"]) == 3


def test_blog_and_landing_templates_render_json_ld_x_default_and_crawlable_lang_links(monkeypatch):
    from pathlib import Path
    from bs4 import BeautifulSoup
    from mako.lookup import TemplateLookup
    from mako.template import Template
    from app import blog_render

    monkeypatch.setattr(config(), "public_url", "https://agentic-ads.techmob.net")
    templates_dir = Path(__file__).resolve().parent.parent / "app" / "templates"
    lookup = TemplateLookup(directories=[str(templates_dir)], input_encoding="utf-8",
                            default_filters=["h"], strict_undefined=True)
    blog_tpl = lookup.get_template("blog.html")

    post = _sample_post()
    urls = blog_seo.article_urls(post)
    article = blog_render.article_context(post, [{"id": "sig-1", "title": "Ref", "url": "https://example.com/ref", "source_name": "Example", "evidence": "Verified quote."}], "en")
    json_ld = blog_seo.json_ld_script(blog_seo.article_json_ld(
        post, "en", urls["en"], "Agentic Ads Insights", post.title_en, post.excerpt_en,
        article["references"], "https://agentic-ads.techmob.net", "Deep dives",
    ))
    html = blog_tpl.render(
        html_lang="en", brand="Agentic Ads Insights", highlights="Highlights", research="Deep dives",
        daily="Daily briefs", archive="All posts", unavailable="Unavailable.", sections="Sections",
        loading="Loading…", en_pressed="true", zh_pressed="false",
        subtitle="Sub", description=post.excerpt_en, footer_desc="Footer", about_nav="About",
        current_section=None, related=[], edition_meta="{}",
        page_title=f"{post.title_en} · Agentic Ads Insights",
        edition_urls=urls, alternate_links=blog_seo.alternate_links(urls),
        lang_links={"zh": urls["zh"], "en": urls["en"]}, canonical=urls["en"], json_ld=json_ld,
        lang="en", stories=None, archive_rows=None, headline=post.title_en, summary=post.excerpt_en,
        article=article, article_route=True, message=None,
        gtm_container_id="", public_origin="https://agentic-ads.techmob.net",
    )
    doc = BeautifulSoup(html, "html.parser")
    assert doc.select_one('meta[property="og:type"]')["content"] == "article"
    assert doc.select_one('meta[property="og:url"]')["content"] == urls["en"]
    assert doc.select_one('meta[name="twitter:card"]')["content"] == "summary_large_image"
    hreflangs = {el["hreflang"]: el["href"] for el in doc.select('link[rel="alternate"][hreflang]')}
    assert hreflangs["x-default"] == urls["en"]
    lang_anchors = {a["data-lang"]: a for a in doc.select(".lang-switch a[data-lang]")}
    assert set(lang_anchors) == {"zh", "en"}
    assert lang_anchors["zh"]["href"] == urls["zh"]
    assert lang_anchors["en"]["aria-current"] == "page"
    assert "aria-current" not in lang_anchors["zh"].attrs
    ld_data = json.loads(doc.select_one('script[type="application/ld+json"]').string)
    assert any(node["@type"] == "TechArticle" for node in ld_data["@graph"])

    landing_tpl = Template(filename=str(templates_dir / "landing.html"), input_encoding="utf-8",
                           default_filters=["h"], strict_undefined=True)
    landing_copy = json.loads((templates_dir / "landing-copy.json").read_text(encoding="utf-8"))
    landing_urls = blog_seo.edition_urls("/go/agentic-advertising/")
    landing_html = landing_tpl.render(
        lang="en", other="zh", copy=landing_copy, urls=landing_urls,
        alternate_links=blog_seo.alternate_links(landing_urls),
        origin="https://agentic-ads.techmob.net", container_id="",
    )
    landing_doc = BeautifulSoup(landing_html, "html.parser")
    landing_hreflangs = {el["hreflang"]: el["href"] for el in landing_doc.select('link[rel="alternate"][hreflang]')}
    assert landing_hreflangs["x-default"] == landing_urls["en"]

