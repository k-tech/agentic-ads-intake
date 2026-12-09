"""Public edition URLs, structured data, sitemap and LLM-friendly text outputs."""
import json
import re
from urllib.parse import quote, urlencode
from xml.etree import ElementTree as ET

from app.config import config


def edition_urls(path, languages=("zh", "en"), section=None):
    base = config().public_url.rstrip("/") + path
    params = {"section": section} if section in ("research", "daily", "all") else {}
    return {lang: base + "?" + urlencode({**params, "lang": lang}) for lang in languages}


def default_edition_url(urls):
    if not urls:
        return None
    return urls.get("en") or urls.get("zh") or next(iter(urls.values()), None)


def alternate_links(urls):
    if not urls:
        return []
    links = list(urls.items())
    default_url = default_edition_url(urls)
    if default_url:
        links.append(("x-default", default_url))
    return links


def markdown_url(slug, lang):
    base = config().public_url.rstrip("/") + "/post/" + quote(slug, safe="") + ".md"
    return base + "?" + urlencode({"lang": lang})


# Historical posts have no translation-status field. Suppress explicit
# stand-ins as whole bodies, without rejecting articles discussing translation.
_PLACEHOLDERS = {
    "tbd", "coming soon", "summary pending", "translation pending",
    "english translation pending", "english translation coming soon",
    "english translation not available", "no english translation yet",
    "待翻译", "暂无英文翻译", "待补充", "待补充摘要",
    "this article is available in chinese. select the chinese edition above to read it",
    "this article is available in chinese. select 中 above to read it",
}


_HAN = re.compile(r"[\u3400-\u9fff]")
_EDITOR_NOTE = re.compile(r"[(（]\s*(?:待翻译|待补充摘要|待补充|暂无英文翻译)\s*[)）]$")
_URL = re.compile(r"https?://[^\s)]+")
_WORD = re.compile(r"[A-Za-z]+(?:[-'][A-Za-z]+)*")


def english_copy(text):
    """Catch untranslated editorial lines, while allowing original names in English prose."""
    if text.strip().casefold().rstrip(".") in _PLACEHOLDERS:
        return ""
    for line in text.splitlines():
        plain = _URL.sub("", line).strip()
        if _EDITOR_NOTE.search(plain):
            return ""
        han = len(_HAN.findall(plain))
        if han and han > len(_WORD.findall(plain)):
            return ""
    return text.strip()


def english_markdown(markdown):
    # Earlier daily briefs were prompted to use this bilingual heading verbatim.
    return re.sub(r"^(#{1,4}\s+)FeedMob 视角\s*/\s*What This Means for Ad Teams[^\S\n]*$",
                  r"\1What This Means for Ad Teams", markdown, flags=re.MULTILINE | re.IGNORECASE)


def english_body(markdown):
    # Verbatim quotations and code can retain their source language.
    lines = []
    fenced = False
    for line in english_markdown(markdown).splitlines():
        line = line.strip()
        if line.startswith("```"):
            fenced = not fenced
        elif not fenced and not line.startswith(">"):
            lines.append(line)
    prose = _URL.sub("", "\n".join(lines))
    return bool(_WORD.search(prose) and english_copy(prose))


def article_urls(post):
    def body_key(body):
        return " ".join(body.split()).casefold().strip(" #*_>.…!。！")

    zh = body_key(post.content_md)
    en = body_key(post.content_en_md)
    languages = []
    if zh and zh not in _PLACEHOLDERS:
        languages.append("zh")
    if en and en != zh and en not in _PLACEHOLDERS and english_body(post.content_en_md):
        languages.append("en")
    return edition_urls("/post/" + quote(post.slug, safe=""), languages)


def edition_title(post, lang):
    if lang == "zh":
        return post.title
    title = english_copy(post.title_en)
    if not title and not _HAN.search(post.title):
        title = post.title.strip()
    if title:
        return title
    excerpt = english_copy(post.excerpt_en)
    if len(excerpt) > 120:
        return excerpt[:117].rstrip() + "…"
    return excerpt or "Research brief"


def edition_excerpt(post, lang):
    return english_copy(post.excerpt_en) if lang == "en" else post.excerpt.strip()


def _append_sitemap_group(root, urls, lastmod=None):
    alternates = alternate_links(urls)
    for url in urls.values():
        entry = ET.SubElement(root, "url")
        ET.SubElement(entry, "loc").text = url
        if lastmod:
            ET.SubElement(entry, "lastmod").text = lastmod
        for lang, href in alternates:
            ET.SubElement(entry, "xhtml:link", rel="alternate", hreflang=lang, href=href)


def sitemap_xml(posts, landing_path="/go/agentic-advertising/"):
    root = ET.Element("urlset", {"xmlns": "http://www.sitemaps.org/schemas/sitemap/0.9",
                                 "xmlns:xhtml": "http://www.w3.org/1999/xhtml"})
    for static_urls in (
        edition_urls("/"),
        edition_urls("/", section="research"),
        edition_urls(landing_path),
    ):
        _append_sitemap_group(root, static_urls)

    for post in posts:
        urls = article_urls(post)
        if not urls:
            continue
        # updated_at also tracks administrative changes. Only use publication
        # time when no later revision could have changed the published text.
        lastmod = None
        if post.published_at and (post.version == 1 or post.updated_at <= post.published_at):
            lastmod = post.published_at.isoformat()
        _append_sitemap_group(root, urls, lastmod=lastmod)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def json_ld_script(data):
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return (
        raw.replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def _organization_ld(origin):
    return {
        "@type": "Organization",
        "@id": f"{origin}/#organization",
        "name": "FeedMob Research",
        "url": origin,
        "logo": {
            "@type": "ImageObject",
            "url": f"{origin}/static/milepost.svg",
        },
    }


def website_json_ld(lang, canonical, brand, description, origin):
    org = _organization_ld(origin)
    return {
        "@context": "https://schema.org",
        "@graph": [
            org,
            {
                "@type": "WebSite",
                "@id": f"{origin}/#website-{lang}",
                "name": brand,
                "description": description,
                "url": canonical or origin,
                "inLanguage": "zh-CN" if lang == "zh" else "en",
                "publisher": {"@id": org["@id"]},
            },
        ],
    }


def article_json_ld(post, lang, canonical, brand, title, description, references, origin, section_label):
    org = _organization_ld(origin)
    daily = "daily" in (post.author_name or "").lower()
    section_key = "daily" if daily else "research"
    article_node = {
        "@type": "TechArticle",
        "headline": title,
        "description": description,
        "url": canonical,
        "mainEntityOfPage": {"@type": "WebPage", "@id": canonical},
        "image": f"{origin}/static/edition-cover.webp",
        "inLanguage": "zh-CN" if lang == "zh" else "en",
        "author": {"@type": "Organization", "name": post.author_name or "FeedMob Research"},
        "publisher": {"@id": org["@id"]},
    }
    if post.published_at:
        article_node["datePublished"] = post.published_at.isoformat()
    modified = post.updated_at or post.published_at
    if modified:
        article_node["dateModified"] = modified.isoformat()
    tags = [tag for tag in (post.tags or []) if lang == "zh" or not _HAN.search(tag)]
    if tags:
        article_node["keywords"] = ", ".join(tags)
    players = [p for p in (post.players or []) if isinstance(p, str) and p.strip()]
    if players:
        article_node["about"] = [{"@type": "Thing", "name": p} for p in players]
    citations = [ref["url"] for ref in references if ref.get("url") and ref["url"].startswith(("https://", "http://"))]
    if citations:
        article_node["citation"] = citations

    home_url = edition_urls("/", languages=(lang,))[lang]
    section_url = edition_urls("/", languages=(lang,), section=section_key)[lang]
    breadcrumb = {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": brand, "item": home_url},
            {"@type": "ListItem", "position": 2, "name": section_label, "item": section_url},
            {"@type": "ListItem", "position": 3, "name": title, "item": canonical},
        ],
    }
    return {
        "@context": "https://schema.org",
        "@graph": [org, article_node, breadcrumb],
    }


def llms_txt(posts, landing_path="/go/agentic-advertising/", max_daily=20):
    origin = config().public_url.rstrip("/")
    home = edition_urls("/")
    research_section = edition_urls("/", section="research")
    landing = edition_urls(landing_path)

    research_posts = []
    daily_posts = []
    for post in posts:
        urls = article_urls(post)
        if not urls:
            continue
        if "daily" in (post.author_name or "").lower():
            if len(daily_posts) < max_daily:
                daily_posts.append((post, urls))
        else:
            research_posts.append((post, urls))

    def format_entry(post, urls):
        lines = []
        for lang in ("en", "zh"):
            if lang not in urls:
                continue
            title = edition_title(post, lang)
            excerpt = edition_excerpt(post, lang)
            md_href = markdown_url(post.slug, lang)
            suffix = f" — {excerpt}" if excerpt else ""
            lines.append(f"- [{title}]({md_href}) ([HTML]({urls[lang]}), `{lang}`){suffix}")
        return lines

    out = [
        "# Agentic Ads Insights · 智能体广告洞察",
        "",
        "> Bilingual research publication by FeedMob Research tracking AI agents in digital advertising: "
        "open protocols (AdCP, IAB Tech Lab AAMP/ARTF), platform-native MCP servers (Meta, Amazon, Google, TikTok), "
        "buy/sell-side DSP agents, and CTV execution — grounded in verified primary sources.",
        "",
        "## Site & Feeds",
        "",
        f"- [Homepage (English)]({home['en']}): Highlights, deep dives, and daily briefs on agentic advertising.",
        f"- [首页（中文）]({home['zh']}): 来自 FeedMob 广告从业者的智能体广告深度研究与每日简报。",
        f"- [Deep Dives (English)]({research_section['en']}) | [深度研究（中文）]({research_section['zh']})",
        f"- [Overview / Landing (EN)]({landing['en']}) | [概览页（中文）]({landing['zh']})",
        f"- [RSS Feed]({origin}/feed.xml)",
        f"- [Sitemap]({origin}/sitemap.xml)",
    ]

    if research_posts:
        out.extend(["", "## Deep Dives / 深度研究", ""])
        for post, urls in research_posts:
            out.extend(format_entry(post, urls))

    if daily_posts:
        out.extend(["", "## Recent Daily Briefs / 近期每日简报", ""])
        for post, urls in daily_posts:
            out.extend(format_entry(post, urls))

    return "\n".join(out) + "\n"


def article_markdown(post, references, lang):
    urls = article_urls(post)
    canonical = urls.get(lang) or default_edition_url(urls) or ""
    title = edition_title(post, lang)
    excerpt = edition_excerpt(post, lang)
    body = (english_markdown(post.content_en_md) if lang == "en" else post.content_md).strip()
    published = (post.published_at or post.updated_at).isoformat() if (post.published_at or post.updated_at) else ""

    lines = [f"# {title}", ""]
    if canonical:
        lines.append(f"- Canonical URL: {canonical}")
    if post.author_name:
        lines.append(f"- Author: {post.author_name}")
    if published:
        lines.append(f"- Published: {published}")
    lines.append(f"- Language: {'zh-CN' if lang == 'zh' else 'en'}")
    players = [p for p in (post.players or []) if isinstance(p, str) and p.strip()]
    if players:
        lines.append(f"- Players: {', '.join(players)}")
    tags = [tag for tag in (post.tags or []) if lang == "zh" or not _HAN.search(tag)]
    if tags:
        lines.append(f"- Tags: {', '.join(tags)}")

    if excerpt:
        lines.extend(["", f"> {excerpt}"])

    if body:
        lines.extend(["", body])

    valid_refs = [r for r in references if r.get("url") and r["url"].startswith(("https://", "http://"))]
    if valid_refs:
        heading = "## Primary Sources" if lang == "en" else "## 原文出处"
        lines.extend(["", heading, ""])
        for ref in valid_refs:
            meta = f" ({ref['meta']})" if ref.get("meta") else ""
            lines.append(f"- [{ref['title']}]({ref['url']}){meta}")

    return "\n".join(lines) + "\n"
