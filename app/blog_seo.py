"""Public edition URLs shared by article pages, JSON responses and the sitemap."""
from html import escape
from urllib.parse import quote, urlencode
from xml.etree import ElementTree as ET

from app.config import config


def edition_urls(path, languages=("zh", "en"), section=None):
    base = config().public_url.rstrip("/") + path
    params = {"section": section} if section in ("research", "daily", "all") else {}
    return {lang: base + "?" + urlencode({**params, "lang": lang}) for lang in languages}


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


def article_urls(post):
    def body_key(body):
        return " ".join(body.split()).casefold().strip(" #*_>.…!。！")

    zh = body_key(post.content_md)
    en = body_key(post.content_en_md)
    languages = []
    if zh and zh not in _PLACEHOLDERS:
        languages.append("zh")
    if en and en != zh and en not in _PLACEHOLDERS and any("a" <= c <= "z" for c in en):
        languages.append("en")
    return edition_urls("/post/" + quote(post.slug, safe=""), languages)


def head_links(urls, lang):
    if not urls:
        return ""
    canonical = urls.get(lang) or next(iter(urls.values()))
    tags = [f'<link rel="canonical" href="{escape(canonical)}">']
    tags.extend(f'<link rel="alternate" hreflang="{code}" href="{escape(url)}">'
                for code, url in urls.items())
    return "\n  ".join(tags)


def sitemap_xml(posts):
    root = ET.Element("urlset", {"xmlns": "http://www.sitemaps.org/schemas/sitemap/0.9",
                                 "xmlns:xhtml": "http://www.w3.org/1999/xhtml"})
    for post in posts:
        urls = article_urls(post)
        for url in urls.values():
            entry = ET.SubElement(root, "url")
            ET.SubElement(entry, "loc").text = url
            # updated_at also tracks administrative changes. Only use publication
            # time when no later revision could have changed the published text.
            if post.published_at and (post.version == 1 or post.updated_at <= post.published_at):
                ET.SubElement(entry, "lastmod").text = post.published_at.isoformat()
            for lang, href in urls.items():
                ET.SubElement(entry, "xhtml:link", rel="alternate", hreflang=lang, href=href)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)
