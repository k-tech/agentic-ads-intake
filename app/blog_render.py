"""Render the public blog's Markdown and reference labels without client JavaScript."""

from datetime import date, datetime
from html import escape
from itertools import groupby
import re
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from app.blog_seo import article_urls, edition_excerpt, edition_title, english_markdown, modified_at


_LINK = re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+)\)")
_FENCE = re.compile(r"(?m)^[^\S\n]*```[^\n]*(?:\n|$)")
_BLOCKS = {
    "heading": re.compile(r"^(#{1,4})\s+(.+)$"),
    "ul": re.compile(r"^[-*]\s+(.+)$"),
    "ol": re.compile(r"^\d+[.)]\s+(.+)$"),
    "rule": re.compile(r"^(-{3,}|\*{3,})$"),
}
_TABLE_SEPARATOR = re.compile(r"^\|?[\s:-]+\|[\s:|-]*$")
_HAN = re.compile(r"[\u3400-\u9fff\U00020000-\U000323af]")
_ENGLISH_SOURCES = {
    "AdCP 官方版本记录": "AdCP Official Release Notes",
    "Meta 广告动态": "Meta Ads News",
    "OpenAI 产品动态": "OpenAI Product News",
}
_CATEGORIES = {
    "protocol": ("协议标准", "Protocols"),
    "platform": ("平台动态", "Platforms"),
    "buy_sell_agent": ("买卖方 Agent", "Buy/sell agents"),
    "mcp_tools": ("MCP 工具", "MCP tools"),
    "market_map": ("市场地图", "Market map"),
}
_SHANGHAI = ZoneInfo("Asia/Shanghai")


def _safe_url(value):
    if not value or any(char.isspace() or ord(char) < 32 or char == "\\" for char in value):
        return "#"
    try:
        url = urlsplit(value)
        if url.scheme in {"https", "http"} and url.hostname:
            return value
    except ValueError:
        pass
    return "#"


def _inline(text):
    def format_text(value):
        value = re.sub(r"`([^`]+)`", r"<code>\1</code>", escape(value))
        value = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", value)
        return re.sub(r"\*([^*]+)\*", r"<em>\1</em>", value)

    parts = []
    end = 0
    for link in _LINK.finditer(text):
        label, url = link.groups()
        href = escape(_safe_url(url))
        parts.append(format_text(text[end:link.start()]))
        parts.append(f'<a href="{href}" target="_blank" rel="noopener noreferrer">{format_text(label)}</a>')
        end = link.end()
    return "".join(parts) + format_text(text[end:])


def _block_kind(line):
    if not line:
        return "blank"
    if line.startswith("|"):
        return "table"
    if line.startswith(">"):
        return "quote"
    return next((kind for kind, pattern in _BLOCKS.items() if pattern.match(line)), "paragraph")


def _table(lines):
    rows = [line[1:].removesuffix("|").split("|") for line in lines if not _TABLE_SEPARATOR.fullmatch(line)]
    if not rows:
        return ""

    def row_html(row, tag):
        return "<tr>" + "".join(f"<{tag}>{_inline(cell.strip())}</{tag}>" for cell in row) + "</tr>"

    return ('<div class="table-wrap"><table><thead>' + row_html(rows[0], "th") + "</thead><tbody>"
            + "".join(row_html(row, "td") for row in rows[1:]) + "</tbody></table></div>")


def render_markdown(markdown):
    html = []
    toc = []
    heading_count = 0
    sections = _FENCE.split(markdown.replace("\r\n", "\n"))
    for index, section in enumerate(sections):
        if index % 2:
            code = section.removesuffix("\n") if index < len(sections) - 1 else section
            html.append(f"<pre><code>{escape(code)}</code></pre>")
            continue
        for kind, lines in groupby(map(str.strip, section.split("\n")), _block_kind):
            if kind == "table":
                html.append(_table(lines))
            elif kind == "quote":
                quote = "<br>".join(_inline(line[1:].removeprefix(" ")) for line in lines)
                html.append(f"<blockquote>{quote}</blockquote>")
            elif kind in {"ul", "ol"}:
                items = "".join(f"<li>{_inline(_BLOCKS[kind].match(line)[1])}</li>" for line in lines)
                html.append(f"<{kind}>{items}</{kind}>")
            elif kind == "heading":
                for line in lines:
                    marks, title = _BLOCKS[kind].match(line).groups()
                    level = max(len(marks), 2)
                    title = title.replace("**", "")
                    heading_count += 1
                    anchor = f"sec-{heading_count}"
                    html.append(f'<h{level} id="{anchor}">{_inline(title)}</h{level}>')
                    if level <= 3:
                        toc.append((anchor, level, title))
            elif kind == "rule":
                html.extend("<hr>" for _ in lines)
            elif kind == "paragraph":
                html.extend(f"<p>{_inline(line)}</p>" for line in lines)
    return "\n".join(html), toc


def reference_labels(signal, lang):
    host = (urlsplit(_safe_url(signal.get("url"))).hostname or "").removeprefix("www.")
    source = (signal.get("source_name") or "").strip()
    title = (signal.get("title") or "").strip()
    if lang == "zh":
        return source or host, title or host
    source = _ENGLISH_SOURCES.get(source) or (host if _HAN.search(source) else source) or host
    alternate = (signal.get("title_en") or "").strip()
    title = next((value for value in (title, alternate) if value and not _HAN.search(value)), "")
    return source, title or host or "Original source"


def _format_date(value, lang):
    if not value:
        return ""
    try:
        if isinstance(value, str):
            value = date.fromisoformat(value) if len(value) == 10 else datetime.fromisoformat(value)
        if isinstance(value, datetime) and value.tzinfo is not None:
            value = value.astimezone(_SHANGHAI)
    except ValueError:
        return ""
    return f"{value.year}年{value.month}月{value.day}日" if lang == "zh" else f"{value:%b} {value.day}, {value.year}"


def _section_and_kicker(post, lang):
    daily = "daily" in (post.author_name or "").lower()
    section = "daily" if daily else "research"
    labels = [("每日简报", "Daily briefs") if daily else ("深度研究", "Deep dives")]
    if post.category in _CATEGORIES:
        labels.append(_CATEGORIES[post.category])
    label_index = 1 if lang == "en" else 0
    return section, " · ".join(pair[label_index] for pair in labels)


def archive_rows(posts, lang):
    rows = []
    for post in sorted(posts, key=lambda post: post.published_at or post.updated_at, reverse=True):
        url = article_urls(post).get(lang)
        if not url:
            continue
        published = post.published_at or post.updated_at
        local_date = published.astimezone(_SHANGHAI)
        section, kicker = _section_and_kicker(post, lang)
        rows.append({
            "url": url, "title": edition_title(post, lang), "excerpt": edition_excerpt(post, lang),
            "published": published.isoformat(),
            "day": f"{local_date.month}月{local_date.day}日" if lang == "zh" else f"{local_date:%b} {local_date.day}",
            "year": f"{local_date.year}年" if lang == "zh" else str(local_date.year),
            "section": section, "kicker": kicker, "author": post.author_name, "minutes": post.reading_minutes or 1,
        })
    return rows


def rank_related(post, candidates):
    """Other posts ordered by relevance: shared players, tags and category first, nearest in time next.

    Needs no article body, so callers can pass rows loaded without content.
    """
    mine_tags = {tag.casefold() for tag in post.tags or [] if isinstance(tag, str)}
    mine_players = {p.casefold() for p in post.players or [] if isinstance(p, str)}
    daily = "daily" in (post.author_name or "").lower()
    when = post.published_at or post.updated_at
    ranked = []
    for other in candidates:
        if other.id == post.id or other.slug == post.slug:
            continue
        tags = {tag.casefold() for tag in other.tags or [] if isinstance(tag, str)}
        players = {p.casefold() for p in other.players or [] if isinstance(p, str)}
        score = 2 * len(mine_players & players) + len(mine_tags & tags)
        score += 1 if other.category and other.category == post.category else 0
        score += 1 if ("daily" in (other.author_name or "").lower()) == daily else 0
        gap = abs(((other.published_at or other.updated_at) - when).total_seconds())
        ranked.append((-score, gap, other))
    ranked.sort(key=lambda row: row[:2])
    return [other for _, _, other in ranked]


def related_cards(pairs, lang):
    """Template data for (post, url) pairs."""
    return [{"url": url, "title": edition_title(other, lang), "date": _format_date(other.published_at or other.updated_at, lang),
             "section": _section_and_kicker(other, lang)[0], "slug": other.slug}
            for other, url in pairs]


def related_posts(post, candidates, lang, limit=4):
    """Other published posts that have an edition in this language, most related first."""
    pairs = []
    for other in rank_related(post, candidates):
        url = article_urls(other).get(lang)
        if url:
            pairs.append((other, url))
            if len(pairs) == limit:
                break
    return related_cards(pairs, lang)


def article_context(post, signals, lang):
    markdown = english_markdown(post.content_en_md) if lang == "en" else post.content_md
    body, toc = render_markdown(markdown)
    references = []
    for signal in signals:
        source, title = reference_labels(signal, lang)
        published = _format_date(signal.get("published_at") or signal.get("published_date"), lang)
        summary = signal.get("display_summary_en") if lang == "en" else signal.get("summary_zh") or signal.get("summary_en")
        references.append({**signal, "url": _safe_url(signal["url"]), "title": title, "summary": summary,
                           "meta": " · ".join(filter(None, (source, published)))})

    section, kicker = _section_and_kicker(post, lang)
    published = post.published_at or post.updated_at
    modified = modified_at(post)
    date = _format_date(published, lang)
    modified_date = _format_date(modified, lang)
    return {"id": post.id, "slug": post.slug, "body": body, "toc": toc, "references": references,
            "author": post.author_name, "date": date,
            "date_iso": published.isoformat() if published else "",
            "modified": modified_date if modified_date != date else "",
            "modified_iso": modified.isoformat() if modified else "",
            "minutes": post.reading_minutes or 1, "section": section,
            "kicker": kicker, "players": post.players or [],
            "tags": [tag for tag in (post.tags or []) if lang == "zh" or not _HAN.search(tag)]}
