"""Read a subreddit feed from TikHub without fetching Reddit post pages."""
import asyncio
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from urllib.parse import urlsplit

import httpx

from app.fetch import FetchError


FEED_URL = "https://api.tikhub.io/api/v1/reddit/app/fetch_subreddit_feed"
REDDIT_HOSTS = {"www.reddit.com", "reddit.com", "old.reddit.com"}
SUBREDDIT = r"[a-zA-Z0-9_]{2,21}"
POST_PATH = re.compile(rf"/r/({SUBREDDIT})/comments/([a-zA-Z0-9]+)(?:/[^/]+)?/?")


@dataclass(frozen=True)
class RedditPost:
    url: str
    title: str
    published_at: datetime | None
    text: str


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


def _parse_posts(data, subreddit: str) -> list[RedditPost]:
    # Reddit's app feed wraps posts in feed elements. Only accept posts with
    # their own title and a permalink or explicit subreddit and post ID.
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
                if group.lower() != subreddit or not title.strip() or any(node.get(key) is True for key in (
                    "over_18", "isNsfw", "isNSFW", "nsfw", "isRemoved", "isDeleted",
                )):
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


async def fetch_reddit_posts(subreddit: str, api_key: str) -> list[RedditPost]:
    params = {"subreddit_name": subreddit, "sort": "NEW", "need_format": "false"}
    headers = {"Authorization": f"Bearer {api_key}", "Accept": "application/json"}
    try:
        async with asyncio.timeout(65):
            async with httpx.AsyncClient(timeout=httpx.Timeout(55, connect=10), trust_env=False) as client:
                response = await client.get(FEED_URL, params=params, headers=headers)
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
    return _parse_posts(payload["data"], subreddit)
