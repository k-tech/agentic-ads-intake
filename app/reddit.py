"""Read subreddit listings and full post text through TikHub."""
import asyncio
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from urllib.parse import urlsplit

import httpx

from app.fetch import FetchError


FEED_URL = "https://api.tikhub.io/api/v1/reddit/app/fetch_subreddit_feed"
DETAIL_URL = "https://api.tikhub.io/api/v1/reddit/app/fetch_post_details"
REDDIT_HOSTS = {"www.reddit.com", "reddit.com", "old.reddit.com"}
SUBREDDIT = r"[a-zA-Z0-9_]{2,21}"
POST_PATH = re.compile(rf"/r/({SUBREDDIT})/comments/([a-zA-Z0-9]+)(?:/[^/]+)?/?")


@dataclass(frozen=True)
class RedditPost:
    url: str
    title: str
    published_at: datetime | None
    text: str

    @property
    def fullname(self) -> str:
        return "t3_" + self.url.rstrip("/").rsplit("/", 1)[-1]


def subreddit_name(url: str) -> str:
    parsed = urlsplit(url)
    match = re.fullmatch(rf"/r/({SUBREDDIT})/?", parsed.path)
    if (parsed.scheme != "https" or parsed.netloc.lower() not in REDDIT_HOSTS
            or parsed.query or not match):
        raise FetchError("TikHub Reddit 来源需要公开版块链接，例如 https://www.reddit.com/r/adops/")
    return match[1].lower()


def _date(value):
    try:
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            seconds = value / 1000 if value > 10_000_000_000 else value
            return datetime.fromtimestamp(seconds, timezone.utc)
        if isinstance(value, str) and not value.isdecimal():
            date = datetime.fromisoformat(value)
            return date.astimezone(timezone.utc) if date.tzinfo else None
        if isinstance(value, str):
            return _date(int(value))
    except (ValueError, OverflowError, OSError):
        return None


def _is_flagged(node: dict) -> bool:
    if any(node.get(key) is True for key in (
        "over_18", "isNsfw", "isNSFW", "nsfw", "isRemoved", "isDeleted",
    )):
        return True
    indicators = node.get("statusIndicators")
    if isinstance(indicators, list):
        for item in indicators:
            text = item.get("type") if isinstance(item, dict) else str(item)
            if str(text).lower() in {"nsfw", "over_18", "removed", "deleted"}:
                return True
    return False


def _parse_cell_group(node: dict, subreddit: str) -> RedditPost | None:
    if node.get("adPayload"):
        return None
    post_id = node.get("groupId") or node.get("id")
    if not isinstance(post_id, str):
        return None
    if post_id.startswith("t3_"):
        post_id = post_id[3:]
    if not re.fullmatch(r"[a-zA-Z0-9]+", post_id):
        return None
    group = node.get("subreddit")
    if isinstance(group, dict):
        group = group.get("name")
    if isinstance(group, str) and group.lower() != subreddit:
        return None
    title, body, stamp = "", "", None
    for cell in node.get("cells") or []:
        if not isinstance(cell, dict):
            continue
        typename = cell.get("__typename")
        if typename == "AdMetadataCell" or _is_flagged(cell):
            return None
        stamp = stamp or cell.get("createdAt") or cell.get("created_at") or cell.get("created_utc")
        if isinstance(cell.get("title"), str) and not title:
            title = cell["title"]
        if typename == "PreviewTextCell" and isinstance(cell.get("text"), str) and not body:
            body = cell["text"]
        if typename == "TitleWithThumbnailCell" or "titleCell" in cell or "previewTextCell" in cell:
            tc = cell.get("titleCell")
            if isinstance(tc, dict) and isinstance(tc.get("title"), str) and not title:
                title = tc["title"]
            pc = cell.get("previewTextCell")
            if isinstance(pc, dict) and isinstance(pc.get("text"), str) and not body:
                body = pc["text"]
            ic = cell.get("indicatorsCell")
            if isinstance(ic, dict) and _is_flagged(ic):
                return None
    title = title.strip()
    body = body.strip()
    if not title or body in {"[deleted]", "[removed]"}:
        return None
    url = f"https://www.reddit.com/r/{subreddit}/comments/{post_id.lower()}/"
    return RedditPost(url, title, _date(stamp), f"{title}\n\n{body}".strip()[:60000])


def _parse_posts(data, subreddit: str) -> list[RedditPost]:
    # Reddit's app feed wraps posts in CellGroup feed elements or flat post nodes.
    entries = {}
    pending = [data]
    found_feed = isinstance(data, list)
    while pending:
        node = pending.pop()
        if isinstance(node, list):
            pending.extend(reversed(node))
            continue
        if not isinstance(node, dict):
            continue
        if node.get("__typename") == "CellGroup" or (
            isinstance(node.get("cells"), list) and isinstance(node.get("groupId"), str)
        ):
            found_feed = True
            post = _parse_cell_group(node, subreddit)
            if post is not None:
                entries.setdefault(post.url, post)
            continue
        title = node.get("title")
        permalink = node.get("permalink")
        post_id = node.get("name") or node.get("id")
        if isinstance(title, str) and (permalink or post_id):
            path = urlsplit(permalink) if isinstance(permalink, str) else None
            match = POST_PATH.fullmatch(path.path) if path and (
                not path.netloc or path.netloc.lower() in REDDIT_HOSTS) else None
            group = node.get("subreddit")
            if isinstance(group, dict):
                group = group.get("name")
            if match:
                found_feed = True
                group, post_id = match[1], match[2]
            if isinstance(post_id, str) and post_id.startswith("t3_"):
                post_id = post_id[3:]
            if (isinstance(group, str) and isinstance(post_id, str)
                    and re.fullmatch(r"[a-zA-Z0-9]+", post_id)):
                found_feed = True
                if group.lower() != subreddit or not title.strip() or _is_flagged(node):
                    continue
                content = node.get("content")
                content = content if isinstance(content, dict) else {}
                body = node.get("selftext") or content.get("markdown") or content.get("preview")
                title = title.strip()
                body = body.strip() if isinstance(body, str) else ""
                if body in {"[deleted]", "[removed]"}:
                    continue
                stamp = node.get("created_utc") or node.get("createdAt") or node.get("created_at")
                url = f"https://www.reddit.com/r/{subreddit}/comments/{post_id.lower()}/"
                entries.setdefault(url, RedditPost(url, title, _date(stamp), f"{title}\n\n{body}".strip()[:60000]))
                continue
        for key, value in reversed(list(node.items())):
            if isinstance(value, (dict, list)):
                pending.append(value)
            if key in {"posts", "children", "edges", "elements"} and value == []:
                found_feed = True
    if not found_feed:
        raise FetchError("TikHub Reddit 返回无法识别的帖子列表")
    return list(entries.values())


async def _fetch(url: str, params: dict, api_key: str) -> dict | list:
    headers = {"Authorization": f"Bearer {api_key}", "Accept": "application/json"}
    try:
        async with asyncio.timeout(65):
            async with httpx.AsyncClient(timeout=httpx.Timeout(55, connect=10), trust_env=False) as client:
                response = await client.get(url, params=params, headers=headers)
        if response.status_code in {401, 403}:
            raise FetchError("TikHub Reddit 鉴权失败，请检查 API Key")
        if response.status_code == 402:
            raise FetchError("TikHub Reddit 余额不足或此接口需要付费额度")
        if response.status_code != 200:
            raise FetchError(f"TikHub Reddit 返回 HTTP {response.status_code}")
        payload = response.json()
    except (TimeoutError, httpx.TimeoutException) as exc:
        raise FetchError("TikHub Reddit 请求超时") from exc
    except httpx.RequestError as exc:
        raise FetchError("TikHub Reddit 网络请求失败") from exc
    except ValueError as exc:
        if isinstance(exc, FetchError):
            raise
        raise FetchError("TikHub Reddit 返回无效 JSON") from exc
    if not isinstance(payload, dict) or payload.get("code") != 200 or payload.get("data") is None:
        raise FetchError("TikHub Reddit 未返回有效帖子数据")
    return payload["data"]


async def fetch_reddit_posts(
    subreddit: str, api_key: str, after: str | None = None,
) -> tuple[list[RedditPost], str | None]:
    params = {"subreddit_name": subreddit, "sort": "NEW", "need_format": "false"}
    if after:
        params["after"] = after
    data = await _fetch(FEED_URL, params, api_key)
    posts = _parse_posts(data, subreddit)
    subreddit_data = data.get("subredditV3") or {} if isinstance(data, dict) else {}
    elements = subreddit_data.get("elements") or {}
    page_info = (elements or {}).get("pageInfo") or {}
    cursor = page_info.get("endCursor") if page_info.get("hasNextPage") is not False else None
    return posts, cursor if isinstance(cursor, str) and cursor else None


async def fetch_reddit_post_details(post: RedditPost, api_key: str) -> RedditPost | None:
    data = await _fetch(DETAIL_URL, {
        "post_id": post.fullname, "include_comment_id": "false", "need_format": "false",
    }, api_key)
    rows = data.get("postsInfoByIds") if isinstance(data, dict) else None
    if not isinstance(rows, list):
        raise FetchError("TikHub Reddit 返回无法识别的帖子详情")
    if not rows:  # The post may have been deleted between the feed and detail calls.
        return None
    row = next((row for row in rows if isinstance(row, dict) and row.get("id") == post.fullname), None)
    if row is None:
        raise FetchError("TikHub Reddit 帖子详情 ID 不匹配")
    if _is_flagged(row) or row.get("removedByCategory"):
        return None
    content = row.get("content") or {}
    body = content.get("markdown") if isinstance(content, dict) else None
    if body is None and (post.text != post.title or isinstance(content, dict) and content.get("preview")):
        raise FetchError("TikHub Reddit 帖子详情缺少全文")
    if body is not None and not isinstance(body, str):
        raise FetchError("TikHub Reddit 帖子详情正文格式无效")
    body = (body or "").strip()
    if body.casefold() in {"[deleted]", "[removed]"}:
        return None
    title = row.get("postTitle") or post.title
    return RedditPost(post.url, title, _date(row.get("createdAt")) or post.published_at,
                      f"{title}\n\n{body}".strip()[:60000])
