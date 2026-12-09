import json
from pathlib import Path
from urllib.parse import urlsplit

import pytest

from app.config import config
from app.models import BlogPost, Item, Session


def test_server_rendered_article_is_available_without_the_body_api(client, monkeypatch):
    playwright = pytest.importorskip("playwright.sync_api")
    monkeypatch.setattr(config(), "gtm_container_id", "GTM-TVFLK72R")
    source = "https://example.com/reference"
    with Session.begin() as db:
        cited = Item(title="Original article", url=source, dedupe_key="original", status="candidate")
        db.add(cited)
        db.flush()
        db.add(BlogPost(slug="first-response", title="文章标题", title_en="Article headline",
                        excerpt_en="The article summary.", content_md="中文正文。",
                        content_en_md=f"## Analysis\n\nThe full article body. [Original]({source})\n\n## Next steps",
                        source_item_ids=[cited.id], status="published"))
        db.add(BlogPost(slug="second-article", title="第二篇", title_en="Second article",
                        content_md="另一篇正文。", content_en_md="The second article's body.", status="published"))
        source_id = cited.id

    article_path = "/post/first-response"
    origin = "http://localhost:8001"
    requests = []
    deny_overview = True
    fail_next_chinese = True

    def respond(route):
        nonlocal fail_next_chinese
        url = urlsplit(route.request.url)
        if url.netloc != "localhost:8001":
            route.abort()
            return
        requests.append((url.path, url.query))
        if url.path.startswith("/api/public/posts/") or (deny_overview and url.path == "/api/public/overview"):
            route.fulfill(status=503)
            return
        if url.path == article_path and url.query.startswith("lang=zh") and fail_next_chinese:
            fail_next_chinese = False
            route.fulfill(status=503)
            return
        response = client.get(url.path + ("?" + url.query if url.query else ""))
        route.fulfill(status=response.status_code, content_type=response.headers["content-type"], body=response.content)

    expect = playwright.expect

    def assert_article_metadata(page, path, language, headline):
        expected_url = f"{origin}{path}?lang={language}"
        expect(page.locator('link[rel="canonical"]')).to_have_attribute("href", expected_url)
        expect(page.locator('link[rel="alternate"][hreflang="x-default"]')).to_have_count(1)
        expect(page.locator('link[rel="alternate"][hreflang="x-default"]')).to_have_attribute(
            "href", f"{origin}{path}?lang=en"
        )
        expect(page.locator('meta[property="og:type"]')).to_have_attribute("content", "article")
        expect(page.locator('meta[property="og:url"]')).to_have_attribute("content", expected_url)
        structured_data = json.loads(page.locator('script[type="application/ld+json"]').text_content())
        article = next(node for node in structured_data["@graph"] if node["@type"] == "TechArticle")
        assert article["headline"] == headline and article["url"] == expected_url

    def assert_first_response(page):
        expect(page).to_have_title("Article headline · Agentic Ads Insights")
        expect(page.get_by_role("heading", name="Article headline")).to_be_visible()
        expect(page.locator(".prose")).to_contain_text("The full article body.")
        expect(page.locator(".refs a.ref-title")).to_have_attribute("href", source)
        assert_article_metadata(page, article_path, "en", "Article headline")

    with playwright.sync_playwright() as browser_tools:
        chromium = browser_tools.chromium
        if not Path(chromium.executable_path).is_file():
            pytest.skip("Playwright Chromium is not installed")
        with chromium.launch(executable_path=chromium.executable_path) as browser:
            mobile = browser.new_page(java_script_enabled=False, viewport={"width": 390, "height": 844})
            mobile.route("**/*", respond)
            mobile.goto(origin + article_path + "?lang=en")
            assert_first_response(mobile)
            assert mobile.locator(".prose").bounding_box()["width"] < 390
            mobile.close()

            page = browser.new_page(viewport={"width": 1280, "height": 900})
            page.route("**/*", respond)
            page.goto(origin + article_path + "?lang=en&utm_source=qa")
            assert_first_response(page)
            expect(page.locator(".post-aside .toc")).to_be_visible()
            expect(page.locator(".prose a")).to_have_attribute("data-source-id", source_id)
            page.locator(".prose a").dispatch_event("click", {"button": 0})
            assert page.evaluate("window.dataLayer.filter(row => row.event).map(row => row.event)") == [
                "aa_page_view", "aa_source_click",
            ]
            assert sum(path == article_path for path, _ in requests) == 2
            assert not any(path.startswith("/api/public/posts/") for path, _ in requests)

            # A client-side language change can be retried using the same public HTML.
            page.get_by_role("link", name="中文").click()
            retry = page.get_by_role("button", name="重新加载")
            expect(retry).to_be_enabled()
            expect(page.locator('script[type="application/ld+json"]')).to_have_count(0)
            expect(page.locator('meta[property="og:url"]')).to_have_count(0)
            deny_overview = False
            retry.click()
            expect(page.get_by_text("中文正文。")).to_be_visible()
            expect(page).to_have_title("文章标题 · 智能体广告洞察")
            expect(page.locator('link[type="application/rss+xml"]')).to_have_attribute("title", "智能体广告洞察")
            assert_article_metadata(page, article_path, "zh", "文章标题")
            page.locator(".post-nav a").click()
            expect(page.get_by_text("另一篇正文。")).to_be_visible()
            expect(page).to_have_title("第二篇 · 智能体广告洞察")
            assert_article_metadata(page, "/post/second-article", "zh", "第二篇")
            page.go_back()
            expect(page.get_by_text("中文正文。")).to_be_visible()
            page.get_by_role("link", name="全部文章", exact=True).first.click()
            expect(page.get_by_role("heading", name="全部文章", exact=True)).to_be_visible()
            expect(page.locator('script[type="application/ld+json"]')).to_have_count(0)
            expect(page.locator('meta[property="og:type"]')).to_have_attribute("content", "website")
