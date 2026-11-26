"""Read publisher listings without a browser or a paid search service.

Adapters only follow same-host public links/forms advertised by the source page.
Source URLs and their approval state remain controlled by the normal service.
"""
import re
from urllib.parse import urljoin, urlsplit, urlencode, urlunsplit
from bs4 import BeautifulSoup
from app.fetch import canonical_url


# Article paths keep navigation, category pages and off-site links out of the queue.
ARTICLE_PATHS = {
    'www.viantinc.com': r'^/company/news/press-releases/[^/]+/?$',
    'www.yahooinc.com': r'^/press/[^/]+/?$',
    'www.magnite.com': r'^/(?:blog|press|case-studies)/[^/]+/?$',
    'pubmatic.com': r'^/(?:news|press-releases)/[^/]+/?$',
    'advertising.amazon.com': r'^/(?:[a-z]{2}-[a-z]{2}/)?library/news/[^/]+/?$',
    'openai.com': r'^/index/[^/]+/?$',
    'ads.tiktok.com': r'^/business/en/blog/[^/]+/?$',
    'x.com': r'^/[^/]+/status/\d+/?$',
    'twitter.com': r'^/[^/]+/status/\d+/?$',
}


def article_links(document):
    soup = BeautifulSoup(document.body, 'html.parser', from_encoding=document.encoding)
    host = urlsplit(document.url).hostname
    pattern = ARTICLE_PATHS.get(host)
    selector = 'a[href]' if pattern else 'article a[href], main h2 a[href], main h3 a[href]'
    links = {}
    for a in soup.select(selector):
        try:
            link = canonical_url(urljoin(document.url, a['href']))
        except ValueError:
            continue
        u = urlsplit(link)
        if u.hostname != host or (pattern and not re.fullmatch(pattern, u.path)):
            continue
        # Amazon adds distinct referral query strings to the same article link.
        if host == 'advertising.amazon.com':
            link = urlunsplit((u.scheme, u.netloc, u.path, '', ''))
        title = a.get_text(' ', strip=True)
        if not title:
            continue
        if link not in links or len(title) > len(links[link]):
            links[link] = title
    return [(url, title, None) for url, title in links.items()]


async def html_entries(document, fetch):
    soup = BeautifulSoup(document.body, 'html.parser', from_encoding=document.encoding)
    host = urlsplit(document.url).hostname
    # The former Amazon news listing redirects to the home page. Follow its
    # advertised newsroom link, rather than treating the home page as an article.
    if host == 'advertising.amazon.com' and urlsplit(document.url).path == '/':
        for a in soup.select('a[href]'):
            try:
                link = canonical_url(urljoin(document.url, a['href']))
            except ValueError:
                continue
            u = urlsplit(link)
            if u.hostname == host and u.path == '/library/newsroom':
                document = await fetch(urlunsplit((u.scheme,u.netloc,u.path,'','')))
                soup = BeautifulSoup(document.body, 'html.parser', from_encoding=document.encoding)
                break
    # Viant publishes its list via a read-only WordPress filter. Derive the
    # endpoint and action from the page, never execute the publisher's JavaScript.
    if host == 'www.viantinc.com':
        form = soup.select_one('form[data-js-form="press_release_filter"]')
        endpoint = re.search(r'var\s+ajaxUrl_press_release\s*=\s*[\"\']([^\"\']+)', str(soup))
        if form and endpoint:
            action = form.select_one('input[name="action"]')
            url = canonical_url(urljoin(document.url, endpoint.group(1)))
            if urlsplit(url).hostname == host and action and action.get('value') == 'filter_press_release':
                query = urlencode({'action':'filter_press_release','paged':1,'post_per_page':20,'order':'DESC','order_by':'date'})
                document = await fetch(url + '?' + query)
                return article_links(document)
    # X/Twitter SSR profile pages render each post inside <article>; extract only
    # canonical status links (excluding /photo/, /hashtag/, reply/compose actions)
    # and build a readable headline from the post text instead of the timestamp label.
    if host in ('x.com', 'twitter.com'):
        entries = {}
        for art in soup.find_all('article'):
            status_link = None
            for a in art.select('a[href]'):
                try:
                    link = canonical_url(urljoin(document.url, a['href']))
                except ValueError:
                    continue
                u = urlsplit(link)
                if u.hostname == host and re.fullmatch(ARTICLE_PATHS[host], u.path):
                    status_link = urlunsplit((u.scheme, u.netloc, u.path.rstrip('/'), '', ''))
                    break
            if not status_link or status_link in entries:
                continue
            snippet = re.sub(r'\s+', ' ', art.get_text(' ', strip=True))
            snippet = re.sub(r"\s+([’'.,!?;:])", r'\1', snippet)
            entries[status_link] = (snippet[:140] if snippet else status_link)
        if entries:
            return [(url, title, None) for url, title in entries.items()]
    links = article_links(document)
    if links:
        return links
    if soup.find('meta', property='article:published_time'):
        return [(document.url, None, None)]
    raise ValueError('未识别到文章链接，请检查来源栏目或解析规则')
