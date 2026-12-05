from pathlib import Path
from urllib.parse import urlsplit

import pytest

from app.models import BlogPost, Session


def test_article_body_retries_preserve_the_first_response(client):
    playwright = pytest.importorskip("playwright.sync_api")
    with Session.begin() as db:
        db.add(BlogPost(slug="first-response", title="文章标题", title_en="Article headline",
                        excerpt_en="The article summary.", content_md="中文正文。",
                        content_en_md="The full article body.", status="published"))

    article_path = "/post/first-response"
    body_api = "/api/public/posts/first-response"
    origin = "http://localhost:8001"
    requests = []
    body_attempts = iter((503, 503, 200))

    def respond(route):
        url = urlsplit(route.request.url)
        if url.netloc != "localhost:8001":
            route.abort()
            return
        if url.path.startswith("/api/public/"):
            requests.append(url.path)
        if url.path == "/api/public/overview" or (url.path == body_api and next(body_attempts) == 503):
            route.fulfill(status=503)
            return
        response = client.get(url.path + ("?" + url.query if url.query else ""))
        route.fulfill(status=response.status_code, content_type=response.headers["content-type"],
                      body=response.content)

    def assert_first_response(page):
        expect = playwright.expect
        expect(page).to_have_title("Article headline · Agentic Ads Insights")
        expect(page.get_by_role("heading", name="Article headline")).to_be_visible()
        expect(page.get_by_text("The article summary.")).to_be_visible()
        expect(page.locator('meta[name="description"]')).to_have_attribute("content", "The article summary.")
        expect(page.locator('link[rel="canonical"]')).to_have_attribute("href", origin + article_path + "?lang=en")
        for code in ("en", "zh"):
            expect(page.locator(f'link[hreflang="{code}"]')).to_have_attribute("href", origin + article_path + "?lang=" + code)

    with playwright.sync_playwright() as browser_tools:
        chromium = browser_tools.chromium
        if not Path(chromium.executable_path).is_file():
            pytest.skip("Playwright Chromium is not installed")
        with chromium.launch(executable_path=chromium.executable_path) as browser:
            page = browser.new_page()
            page.route("**/*", respond)
            page.goto(origin + article_path + "?lang=en&utm_source=qa")
            retry = page.get_by_role("button", name="Try again")
            playwright.expect(retry).to_be_enabled()
            playwright.expect(page.get_by_text("The article body could not be loaded.")).to_be_visible()
            assert_first_response(page)

            with page.expect_response(lambda response: urlsplit(response.url).path == body_api) as response:
                retry.click()
            assert response.value.status == 503
            playwright.expect(retry).to_be_enabled()
            assert_first_response(page)

            retry.click()
            playwright.expect(page.get_by_text("The full article body.")).to_be_visible()
            playwright.expect(retry).to_have_count(0)
            assert_first_response(page)
            assert requests.count(body_api) == 3
            assert requests.count("/api/public/overview") == 1
