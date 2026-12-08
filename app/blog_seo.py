"""Public edition URLs shared by article pages, JSON responses and the sitemap."""
import re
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
