"""Bounded public-web fetches. Every redirect is revalidated and DNS is pinned."""
import asyncio
import hashlib
import ipaddress
import socket
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode, urljoin
import httpx
from bs4 import BeautifulSoup
from app.config import config


class FetchError(ValueError):
    pass


def canonical_url(value):
    try:
        u = urlsplit(value.strip())
        if u.scheme.lower() not in {"http", "https"} or not u.hostname or u.username or u.password:
            raise FetchError("只接受无登录凭据的公开 HTTP/HTTPS 链接")
        if u.port and u.port not in {80, 443}:
            raise FetchError("只允许公开网站的80/443端口")
        hostname = u.hostname.encode("idna").decode("ascii").lower().rstrip(".")
        path = u.path or "/"
        parts = path.strip('/').split('/')
        if hostname == 'github.com' and len(parts) >= 5 and parts[2] == 'blob':
            hostname = 'raw.githubusercontent.com'
            path = '/' + '/'.join(parts[:2] + parts[3:])
        host = f"[{hostname}]" if ":" in hostname else hostname
        if u.port and (u.scheme, u.port) not in {("http", 80), ("https", 443)}:
            host += f":{u.port}"
        query = urlencode([(k, v) for k, v in parse_qsl(u.query, keep_blank_values=True)
                           if not k.lower().startswith("utm_") and k.lower() not in {"fbclid", "gclid"}])
        return urlunsplit((u.scheme.lower(), host, path, query, ""))
    except (ValueError, UnicodeError) as exc:
        raise FetchError("链接格式无效") from exc


def resolve_public(host, port):
    try:
        try:
            addresses = [str(ipaddress.ip_address(host))]
        except ValueError:
            if config().public_dns_mode == "cloudflare_doh":
                # Explicit opt-in for environments using synthetic/private VPN DNS.
                # Bootstrap uses a fixed public IP with certificate validation enabled.
                with httpx.Client(timeout=10, trust_env=False) as client:
                    response = client.get("https://1.1.1.1/dns-query", params={"name": host, "type": "A"}, headers={"Accept":"application/dns-json"})
                    response.raise_for_status()
                    addresses = [a["data"] for a in response.json().get("Answer", []) if a.get("type") == 1]
            else:
                addresses = list(dict.fromkeys(r[4][0] for r in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)))
    except (OSError, httpx.HTTPError, KeyError) as exc:
        raise FetchError("域名解析失败") from exc
    if not addresses or any(not ipaddress.ip_address(a).is_global for a in addresses):
        raise FetchError("禁止抓取本机、私网、链路本地或保留地址")
    return addresses


def validate_public_url(value):
    url = canonical_url(value)
    u = urlsplit(url)
    resolve_public(u.hostname, u.port or (443 if u.scheme == "https" else 80))
    return url


@dataclass
class Fetched:
    url: str
    body: bytes
    content_type: str
    encoding: str = "utf-8"


async def fetch_public(value, agent="Mozilla/5.0 (compatible; FeedMob-Intake/0.1; industry-research)"):
    current = canonical_url(value)
    async with asyncio.timeout(45):
        async with httpx.AsyncClient(trust_env=False, timeout=httpx.Timeout(20, connect=10), follow_redirects=False) as client:
            for _ in range(6):
                u = urlsplit(current)
                addresses = await asyncio.to_thread(resolve_public, u.hostname, u.port or (443 if u.scheme == "https" else 80))
                pinned = httpx.URL(current).copy_with(host=addresses[0])
                async with client.stream("GET", pinned, headers={"Host": u.netloc, "User-Agent": agent, "Accept": "text/html,application/xml,text/xml,application/atom+xml,application/rss+xml,text/plain,application/json"},
                                         extensions={"sni_hostname": u.hostname}) as response:
                    if response.is_redirect:
                        location = response.headers.get("location")
                        if not location:
                            raise FetchError("重定向缺少目标")
                        current = canonical_url(urljoin(current, location))
                        continue
                    if response.status_code >= 400:
                        raise FetchError(f"来源返回 HTTP {response.status_code}")
                    content_type = response.headers.get("content-type", "").split(";")[0]
                    if not any(x in content_type for x in ("text/", "xml", "json")):
                        raise FetchError("不支持的来源内容类型")
                    body = bytearray()
                    async for chunk in response.aiter_bytes():
                        body.extend(chunk)
                        if len(body) > 5_000_000:
                            raise FetchError("来源内容超过5 MB限制")
                    return Fetched(current, bytes(body), content_type, response.encoding or "utf-8")
    raise FetchError("重定向次数超过限制")


def article_text(document: Fetched):
    soup = BeautifulSoup(document.body, "html.parser", from_encoding=document.encoding)
    host = urlsplit(document.url).hostname
    if host in {"accounts.google.com", "login.microsoftonline.com"} or (
        soup.find('input', attrs={'type':'password'}) and not soup.find('article')
    ):
        raise FetchError("来源需要登录，尚未取得可核验原文")
    title = soup.find("meta", property="og:title")
    title = title.get("content") if title else soup.title.get_text(" ", strip=True) if soup.title else document.url
    if str(title).strip().lower() in {"just a moment...", "checking your browser", "access denied"}:
        raise FetchError("来源要求访问校验，尚未取得可核验原文")
    if title == document.url and "text/plain" in document.content_type:
        markdown = document.body.decode("utf-8", errors="replace")
        heading = re.search(r"(?m)^title:\s*['\"]?([^\n'\"]+)", markdown) or re.search(r"(?m)^#\s+(.+)$", markdown)
        if heading:
            title = heading.group(1).strip()
    published_at = None
    published_date = None
    date = soup.find("meta", property="article:published_time") or soup.find("meta", attrs={"name": "date"})
    if date:
        try:
            raw_date = date.get("content", "")
            published_at = datetime.fromisoformat(raw_date.replace("Z", "+00:00"))
            published_date = published_at.date().isoformat()
            if published_at.tzinfo is None:
                published_at = None
        except ValueError:
            pass
    jsonld_bodies = []
    jsonld_dates = []
    for script in soup.find_all("script", attrs={"type": re.compile(r"ld\+json", re.I)}):
        raw_ld = script.string or script.get_text()
        if not raw_ld:
            continue
        try:
            parsed_ld = __import__("json").loads(raw_ld)
        except Exception:
            continue
        stack = parsed_ld if isinstance(parsed_ld, list) else [parsed_ld]
        while stack:
            node = stack.pop()
            if isinstance(node, list):
                stack.extend(node)
            elif isinstance(node, dict):
                if isinstance(node.get("@graph"), list):
                    stack.extend(node["@graph"])
                for key in ("articleBody", "description"):
                    val = node.get(key)
                    if isinstance(val, str) and len(val.strip()) >= 80:
                        jsonld_bodies.append(BeautifulSoup(val, "html.parser").get_text("\n", strip=True))
                dp = node.get("datePublished")
                if isinstance(dp, str) and dp.strip():
                    jsonld_dates.append(dp.strip())
    if published_at is None and jsonld_dates:
        for raw_date in jsonld_dates:
            try:
                published_at = datetime.fromisoformat(raw_date.replace("Z", "+00:00"))
                published_date = published_at.date().isoformat()
                if published_at.tzinfo is None:
                    published_at = None
                break
            except ValueError:
                continue
    meta_desc_tag = soup.find("meta", attrs={"name": "description"}) or soup.find("meta", property="og:description")
    meta_desc = (meta_desc_tag.get("content") or "").strip() if meta_desc_tag else ""
    for tag in soup(["script", "style", "nav", "footer", "noscript", "svg"]):
        tag.decompose()
    # Some publisher templates use divs instead of semantic article/main tags.
    # Prefer their complete article wrapper over menus elsewhere in the body.
    publisher_body = None
    if host == "pubmatic.com":
        publisher_body = soup.select_one(".news-single")
    elif host == "ads.tiktok.com":
        publisher_body = soup.select_one(".article-detail-page")
    main = publisher_body or soup.find("article") or soup.find("main") or soup.body or soup
    if host in {"x.com", "twitter.com"}:
        raw_text = re.sub(r"\s+", " ", main.get_text(" ", strip=True))
        text = re.sub(r"\s+([’'.,!?;:])", r"\1", raw_text)[:60000]
        if meta_desc:
            clean_desc = " ".join(meta_desc.split())
            if len(clean_desc) >= 20:
                prefix = re.sub(r"\s+on\s+(?:X|Twitter)$", "", str(title).strip(), flags=re.I)
                if prefix and prefix != document.url:
                    title = f"{prefix}: {clean_desc[:110]}"
                else:
                    title = clean_desc[:110]
            if len(text) < 100 and len(clean_desc) >= 30:
                text = clean_desc[:60000]
    else:
        text = main.get_text("\n", strip=True)[:60000]
    if len(text) < 100 and jsonld_bodies:
        best_ld = max(jsonld_bodies, key=len)
        if len(best_ld) >= 100:
            text = best_ld[:60000]
    if len(text) < 100 and len(meta_desc) >= 100:
        text = meta_desc[:60000]
    min_len = 30 if host in {"x.com", "twitter.com"} and meta_desc else 100
    if len(text) < min_len:
        raise FetchError("原文内容不足，可能需要登录或动态加载")
    return title[:1000], text, published_at, published_date


def fingerprint(text):
    return hashlib.sha256(" ".join(text.split()).encode()).hexdigest()
