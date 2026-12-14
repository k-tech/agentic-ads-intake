"""Regression tests for the review of the SEO pass: IndexNow coverage, content dates, migration, sitemap, front-end data."""
import importlib.util
import json
import re
import subprocess
import sys
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from xml.etree import ElementTree as ET

import pytest
from bs4 import BeautifulSoup
from sqlalchemy import event, select, text

from app import blog_seo, indexnow, pipeline, service
from app.config import config
from app.models import Audit, BlogPost, Session, engine
from app.pipeline import add_line
from app.schemas import DailyBriefing

ROOT = Path(__file__).resolve().parent.parent
NS = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
KEY = "0123456789abcdef0123456789abcdef"
T0 = datetime(2026, 12, 1, 9, tzinfo=timezone.utc)
ORIGIN = "https://agentic-ads.techmob.net"


@pytest.fixture(autouse=True)
def public_origin(request, monkeypatch):
    global ORIGIN
    if "human" in request.fixturenames:
        ORIGIN = config().public_url.rstrip("/")
    else:
        ORIGIN = "https://agentic-ads.techmob.net"
        monkeypatch.setattr(config(), "public_url", ORIGIN)


@pytest.fixture
def sent(monkeypatch):
    """Turn IndexNow on and record every submission (each background thread is joined before reading)."""
    monkeypatch.setattr(config(), "indexnow_key", KEY)
    calls = []
    monkeypatch.setattr(indexnow, "submit", lambda urls: calls.append(list(urls)))

    return SimpleNamespace(settled=lambda: _join(calls))


def _join(calls):
    for thread in threading.enumerate():
        if thread.name == "indexnow":
            thread.join(5)
    return calls


def new_post(human, slug="lifecycle", **fields):
    body = {"slug": slug, "title": "标题", "content_md": "正文", "content_en_md": "English text here.", **fields}
    return human.post("/api/v1/posts", json=body).json()


def publish(human, post):
    return human.post(f"/api/v1/posts/{post['id']}/publish", json={"version": post["version"]}).json()


def patch(human, post, **fields):
    response = human.patch(f"/api/v1/posts/{post['id']}", json={"version": post["version"], **fields})
    assert response.status_code == 200, response.text
    return response.json()


def urls_of(slug):
    return [f"{ORIGIN}/post/{slug}?lang=zh", f"{ORIGIN}/post/{slug}?lang=en"]


# ---- 1. worker auto-publish reaches IndexNow ----

async def test_daily_briefing_auto_publish_is_submitted(sent, monkeypatch):
    with Session.begin() as db:
        item, _ = add_line(db, "https://example.com/daily-1", title="Meta Ads MCP")
        item.status, item.category = "candidate", "mcp_tools"
        item_id = item.id
        settings = db.get(pipeline.Settings, 1)
        settings.data = {**settings.data, "briefing_auto_publish": True}
    brief = DailyBriefing(title="智能体广告日报", title_en="Daily briefing", excerpt="今日汇总平台与协议的最新动态。",
                          excerpt_en="Today's summary of platform and protocol news.",
                          content_md="## 动态\n\n" + "平台与协议的新动态说明。" * 10,
                          content_en_md="## Highlights\n\n" + "Platform and protocol news in prose. " * 5,
                          players=["Meta"], tags=["MCP"], reading_minutes=3, cited_item_ids=[item_id])

    async def model(run_id, system, user):
        return brief

    monkeypatch.setattr(pipeline, "_invoke_article_model", model)
    monkeypatch.setattr(config(), "model_api_key", "k")
    monkeypatch.setattr(config(), "model_name", "m")
    with Session.begin() as db:
        run = pipeline.Run(kind="briefing", requested_by="tester", state="running", params={})
        db.add(run)
        db.flush()
        run_id = run.id
    result = await pipeline.generate_daily_briefing(run_id)
    assert result["status"] == "published"
    submitted = sent.settled()
    assert len(submitted) == 1 and submitted[0] == [u for u in submitted[0] if "/post/daily-briefing-" in u] and len(submitted[0]) == 2
    with Session() as db:
        post = db.scalar(select(BlogPost))
        assert post.content_updated_at == post.published_at


async def test_ai_article_auto_publish_is_submitted_but_draft_is_not(sent, monkeypatch):
    with Session.begin() as db:
        item, _ = add_line(db, "https://example.com/deep-1", title="Deep", raw_text="text " * 50)
        item.status, item.category = "candidate", "protocol"
        item_id = item.id
    brief = DailyBriefing(title="智能体广告深度", title_en="Deep dive", excerpt="对协议进展的深度解读与影响。",
                          excerpt_en="An in-depth look at protocol progress.",
                          content_md="## 正文\n\n" + "协议进展与影响的深度说明。" * 10,
                          content_en_md="## Body\n\n" + "Protocol progress and what it means. " * 5,
                          players=[], tags=[], reading_minutes=3, cited_item_ids=[item_id])

    async def model(run_id, system, user):
        return brief

    monkeypatch.setattr(pipeline, "_invoke_article_model", model)
    monkeypatch.setattr(config(), "model_api_key", "k")
    monkeypatch.setattr(config(), "model_name", "m")
    draft = await pipeline.generate_ai_article("run-draft", {"item_ids": [item_id], "auto_publish": False})
    assert draft["status"] == "draft" and sent.settled() == []
    published = await pipeline.generate_ai_article("run-pub1", {"item_ids": [item_id], "auto_publish": True})
    assert published["status"] == "published"
    submitted = sent.settled()
    assert len(submitted) == 1 and all(f"/post/{published['slug']}?lang=" in u for u in submitted[0]) and len(submitted[0]) == 2


# ---- 2. republishing after an edit while withdrawn ----

def test_republish_after_edit_while_withdrawn_updates_content_time(human):
    post = new_post(human)
    draft_edit = patch(human, post, content_md="草稿期修改")
    assert draft_edit["content_updated_at"] is None  # never published: nothing to compare with yet
    published = publish(human, draft_edit)
    assert published["content_updated_at"] == published["published_at"]
    withdrawn = human.post(f"/api/v1/posts/{published['id']}/unpublish", json={"version": published["version"]}).json()
    pinned = patch(human, withdrawn, featured=True)
    assert datetime.fromisoformat(pinned["content_updated_at"]) == datetime.fromisoformat(published["content_updated_at"])
    edited = patch(human, pinned, content_md="撤回期间重写")
    assert datetime.fromisoformat(edited["content_updated_at"]) > datetime.fromisoformat(published["published_at"])
    republished = publish(human, edited)
    assert datetime.fromisoformat(republished["content_updated_at"]) == datetime.fromisoformat(edited["content_updated_at"])
    assert datetime.fromisoformat(republished["published_at"]) == datetime.fromisoformat(published["published_at"])
    page = BeautifulSoup(human.get(f"/post/{post['slug']}?lang=zh").text, "html.parser")
    graph = json.loads(page.select_one('script[type="application/ld+json"]').string)["@graph"]
    article = next(n for n in graph if n["@type"] == "TechArticle")
    assert datetime.fromisoformat(article["dateModified"]) == datetime.fromisoformat(edited["content_updated_at"])
    assert datetime.fromisoformat(article["datePublished"]) == datetime.fromisoformat(published["published_at"])
    assert datetime.fromisoformat(page.select_one('meta[property="article:modified_time"]')["content"]) == datetime.fromisoformat(edited["content_updated_at"])
    assert blog_seo.modified_at(SimpleNamespace(published_at=datetime.fromisoformat(republished["published_at"]),
                                                content_updated_at=datetime.fromisoformat(republished["content_updated_at"]),
                                                updated_at=T0)) == datetime.fromisoformat(edited["content_updated_at"])


# ---- 3. which changes are submitted ----

def test_only_reader_visible_changes_publication_withdrawal_and_slug_changes_are_submitted(human, sent):
    post = new_post(human)
    assert sent.settled() == []  # draft
    published = publish(human, post)
    assert sent.settled() == [urls_of("lifecycle")]
    sent.settled().clear()

    pinned = patch(human, published, featured=True)
    categorised = patch(human, pinned, category="protocol", reading_minutes=5)
    assert sent.settled() == []  # administrative edits are not submitted

    edited = patch(human, categorised, content_md="新正文")
    assert sent.settled() == [urls_of("lifecycle")]
    sent.settled().clear()

    renamed = patch(human, edited, slug="renamed")
    batch = sent.settled()
    assert len(batch) == 1 and set(batch[0]) == set(urls_of("lifecycle")) | set(urls_of("renamed"))  # old URLs too
    sent.settled().clear()

    dropped = patch(human, renamed, content_en_md="")
    assert set(sent.settled()[0]) == set(urls_of("renamed"))  # the vanished English URL is in the batch
    sent.settled().clear()

    withdrawn = human.post(f"/api/v1/posts/{post['id']}/unpublish", json={"version": dropped["version"]}).json()
    assert sent.settled() == [[urls_of("renamed")[0]]]  # the URL that just stopped working
    sent.settled().clear()

    patch(human, withdrawn, content_md="草稿里再改")
    assert sent.settled() == []  # withdrawn posts have no public URL


def test_archive_and_delete_submit_the_old_urls(human, sent):
    first = publish(human, new_post(human, "to-archive"))
    sent.settled().clear()
    human.post(f"/api/v1/posts/{first['id']}/archive", json={"version": first["version"]}).raise_for_status()
    assert sent.settled() == [urls_of("to-archive")]
    sent.settled().clear()
    second = publish(human, new_post(human, "to-delete"))
    sent.settled().clear()
    human.post(f"/api/v1/posts/{second['id']}/delete", json={"version": second["version"]}).raise_for_status()
    assert sent.settled() == [urls_of("to-delete")]


def test_nothing_is_submitted_when_the_transaction_rolls_back(sent):
    with pytest.raises(RuntimeError):
        with Session.begin() as db:
            post = BlogPost(slug="rolled-back", title="t", content_md="正文", status="published", published_at=T0)
            db.add(post)
            db.flush()
            indexnow.queue_post(db, post)
            raise RuntimeError("fail after queueing")
    assert sent.settled() == []
    with Session.begin() as db:  # and nothing leaks into the next transaction of a reused session
        db.add(BlogPost(slug="quiet", title="t", content_md="正文"))
    assert sent.settled() == []


# ---- 4. thread start failure must not escape the commit ----

def test_indexnow_thread_start_failure_does_not_break_saving(human, monkeypatch, caplog):
    monkeypatch.setattr(config(), "indexnow_key", KEY)

    def broken_start(self):
        raise RuntimeError("can't start new thread")

    monkeypatch.setattr(threading.Thread, "start", broken_start)
    post = new_post(human, "no-threads")
    response = human.post(f"/api/v1/posts/{post['id']}/publish", json={"version": post["version"]})
    assert response.status_code == 200 and response.json()["status"] == "published"
    with Session() as db:
        assert db.scalar(select(BlogPost.status).where(BlogPost.slug == "no-threads")) == "published"
    assert any("not started: RuntimeError" in r.getMessage() for r in caplog.records)
    assert KEY not in caplog.text and "no-threads" not in caplog.text
    assert indexnow._slots._value == 4  # the slot was handed back


def test_indexnow_drops_excess_submissions_instead_of_piling_up_threads(monkeypatch, caplog):
    monkeypatch.setattr(config(), "indexnow_key", KEY)
    release = threading.Event()
    started = []
    monkeypatch.setattr(indexnow, "submit", lambda urls: (started.append(urls), release.wait(5)))
    try:
        for i in range(6):
            with Session.begin() as db:
                indexnow.queue_urls(db, [f"{ORIGIN}/post/p{i}?lang=zh"])
        time.sleep(0.2)
        assert len(started) == 4
        assert "too many in flight" in caplog.text
    finally:
        release.set()
        _join([])
    assert indexnow._slots._value == 4


# ---- 5. front end ----

def edition_meta(page):
    return json.loads(page.select_one("script#edition-meta").string)


def test_script_rendered_listing_meta_matches_what_the_server_sends(client):
    for lang in ("en", "zh"):
        home = BeautifulSoup(client.get(f"/?lang={lang}").text, "html.parser")
        meta = edition_meta(home)[lang]
        assert home.title.string == meta["home_title"]
        assert home.select_one('meta[name="description"]')["content"] == meta["home_description"]
        for section in ("research", "daily", "all"):
            page = BeautifulSoup(client.get(f"/?section={section}&lang={lang}").text, "html.parser")
            assert page.select_one('meta[name="description"]')["content"] == meta["section_descriptions"][section]
            heading = page.main.h1.get_text()
            assert page.title.string == f"{heading} · {page.select_one('#brand-name').get_text()}"


def test_footer_about_link_is_addressable_and_both_languages_are_in_the_page_data(client):
    page = BeautifulSoup(client.get("/?lang=en").text, "html.parser")
    link = page.select_one("footer #about-link")
    assert link["href"] == "/about?lang=en" and link.get_text() == "About" and not link.has_attr("data-nav")
    assert edition_meta(page)["zh"]["about_nav"] == "关于" and edition_meta(page)["en"]["about_nav"] == "About"


def test_blog_js_uses_shared_helpers_and_no_hard_coded_listing_text():
    source = (ROOT / "app/static/blog.js").read_text()
    assert source.count("setMeta(t('siteName'), t('lede'))") == 1  # only the load-failure fallback
    assert "listingMeta(editionMeta" in source and "syncArticleTimes(document, page)" in source
    assert "syncAboutLink($('#about-link')" in source


def test_node_front_end_tests_pass():
    result = subprocess.run(["node", "--test", str(ROOT / "tests/test_seo_meta.mjs"), str(ROOT / "tests/test_analytics.mjs")],
                            capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stdout + result.stderr


# ---- 7, 8. /about ----

def test_about_describes_automatic_publication_truthfully(client):
    for lang, auto, contact in (("en", "compiled automatically by an AI pipeline", "feedmob.com"),
                                ("zh", "AI 流水线", "feedmob.com")):
        page = BeautifulSoup(client.get(f"/about?lang={lang}").text, "html.parser")
        body = page.main.get_text(" ")
        assert auto in body and contact in body
        assert not re.search(r"only after a FeedMob team member confirms|只有在 FeedMob 团队成员确认后", body)
        assert not re.search(r"AI\s*只协助|AI only help|only helps|by a person \(official|经人工批准", body)
        assert re.search(r"generated by AI from selected sources" if lang == "en" else r"也可能由 AI 根据选定信源生成", body)
        assert not re.search(r"\d+\s*(篇|articles|posts|people)", body)


def test_about_page_joins_the_existing_opt_in_analytics(client, monkeypatch):
    monkeypatch.setattr(config(), "gtm_container_id", "")
    page = BeautifulSoup(client.get("/about?lang=en").text, "html.parser")
    assert page.select_one('meta[name="aa-analytics"]')["data-gtm-container-id"] == ""
    monkeypatch.setattr(config(), "gtm_container_id", "GTM-TVFLK72R")
    page = BeautifulSoup(client.get("/about?lang=zh").text, "html.parser")
    meta = page.select_one('meta[name="aa-analytics"]')
    assert meta["data-gtm-container-id"] == "GTM-TVFLK72R" and meta["data-public-origin"] == ORIGIN
    assert [s["src"].split("?")[0] for s in page.find_all("script", src=True)] == ["/static/about.js"]
    assert "googletagmanager" not in client.get("/about?lang=zh").text  # the loader is added by the script, only on the production origin
    about_js = client.get("/static/about.js").text
    assert "createPublicAnalytics" in about_js and "pageType: 'about'" in about_js
    assert page.select_one("footer a[href='/about?lang=zh']")


# ---- 9. sitemap lastmod per section and language ----

def fake_post(slug, modified, *, zh=True, en=True, author="FeedMob Research"):
    return SimpleNamespace(slug=slug, content_md="中文正文" if zh else "", content_en_md="English prose body text." if en else "",
                           published_at=modified, content_updated_at=None, updated_at=modified, author_name=author)


def lastmods(xml):
    root = ET.fromstring(xml)
    return {u.findtext("sm:loc", namespaces=NS).replace(ORIGIN, ""): u.findtext("sm:lastmod", namespaces=NS)
            for u in root.findall("sm:url", NS)}


def test_listing_lastmod_is_per_section_and_language_and_empty_sections_have_none():
    posts = [fake_post("a", T0), fake_post("b", T0 + timedelta(days=2), en=False),
             fake_post("d", T0 + timedelta(days=5), author="FeedMob AI Daily", zh=False)]
    got = lastmods(blog_seo.sitemap_xml(iter(posts)))  # any iterable works, nothing is kept
    iso = lambda days: (T0 + timedelta(days=days)).isoformat()
    assert got["/?section=research&lang=zh"] == iso(2) and got["/?section=research&lang=en"] == iso(0)
    assert got["/?section=daily&lang=en"] == iso(5) and got["/?section=daily&lang=zh"] is None
    assert got["/?lang=zh"] == iso(2) and got["/?lang=en"] == iso(5)
    assert got["/?section=all&lang=zh"] == iso(2) and got["/?section=all&lang=en"] == iso(5)
    assert got["/about?lang=en"] == blog_seo.ABOUT_LASTMOD and got["/about?lang=zh"] == blog_seo.ABOUT_LASTMOD


def test_sitemap_with_no_articles_has_no_listing_lastmod():
    got = lastmods(blog_seo.sitemap_xml([]))
    for loc in ("/?lang=zh", "/?lang=en", "/?section=daily&lang=en", "/?section=research&lang=zh", "/?section=all&lang=en"):
        assert got[loc] is None
    assert got["/about?lang=en"] and got["/go/agentic-advertising/?lang=en"]


def test_sitemap_compares_instants_not_strings_across_utc_offsets():
    later_but_smaller_string = datetime(2026, 12, 10, 23, 0, tzinfo=timezone.utc)  # 2026-12-10T23:00+00:00
    earlier_but_larger_string = datetime(2026, 12, 11, 5, 0, tzinfo=timezone(timedelta(hours=8)))  # = 12-10T21:00Z
    got = lastmods(blog_seo.sitemap_xml([fake_post("x", later_but_smaller_string), fake_post("y", earlier_but_larger_string)]))
    assert datetime.fromisoformat(got["/?lang=en"]) == later_but_smaller_string
    naive = fake_post("n", datetime(2026, 12, 20, 1, 0))  # a naive value is read as UTC, not a TypeError
    assert datetime.fromisoformat(lastmods(blog_seo.sitemap_xml([naive, fake_post("x", later_but_smaller_string)]))["/?lang=en"]).tzinfo


# ---- 10. article pages and the sitemap do not read every body ----

def statements_during(action):
    seen = []

    def record(conn, cursor, statement, *args):
        seen.append(statement)

    event.listen(engine, "before_cursor_execute", record)
    try:
        action()
    finally:
        event.remove(engine, "before_cursor_execute", record)
    return seen


def test_related_articles_do_not_read_all_bodies(client, monkeypatch):
    with Session.begin() as db:
        db.add_all(BlogPost(slug=f"s{i:02d}", title=f"文章 {i}", title_en=f"Story {i}", content_md=f"正文 {i}",
                            content_en_md=f"English body {i} prose.", status="published", tags=["MCP"] if i % 2 else [],
                            players=["Meta"], category="platform", published_at=T0 + timedelta(days=i))
                   for i in range(40))
    inspected = []
    real = service.article_urls
    monkeypatch.setattr(service, "article_urls", lambda post: inspected.append(post.slug) or real(post))
    statements = statements_during(lambda: client.get("/post/s05?lang=en").raise_for_status())
    assert len(inspected) <= 8  # one small batch of the best-ranked candidates, not all 40
    ranking = [s for s in statements if "posts.id !=" in s]  # the candidate query
    assert ranking and not any("content_md" in s or "content_en_md" in s for s in ranking)
    page = BeautifulSoup(client.get("/post/s05?lang=en").text, "html.parser")
    assert len(page.select(".related a")) == 4


def test_related_articles_keep_looking_when_best_ranked_lack_the_language(client):
    with Session.begin() as db:
        db.add(BlogPost(slug="me", title="我", title_en="Me", content_md="正文", content_en_md="English prose here.",
                        status="published", tags=["MCP"], players=["Meta"], category="platform", published_at=T0))
        db.add_all(BlogPost(slug=f"zh{i:02d}", title=f"中文{i}", content_md="仅中文", status="published", tags=["MCP"],
                            players=["Meta"], category="platform", published_at=T0 + timedelta(days=i)) for i in range(1, 21))
        db.add(BlogPost(slug="far-en", title="远", title_en="Far", content_md="正文", content_en_md="English prose far.",
                        status="published", published_at=T0 + timedelta(days=300)))
    page = BeautifulSoup(client.get("/post/me?lang=en").text, "html.parser")
    assert [a["href"].split("/post/")[1] for a in page.select(".related a")] == ["far-en?lang=en"]


# ---- 6. migration ----

def load_migration():
    spec = importlib.util.spec_from_file_location("content_updated_at_migration",
                                                  ROOT / "migrations/versions/d7a1c3e5f902_post_content_updated_at.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def audit_trail(db, post, steps):
    """steps: [(time, {field: value})] applied to a copy of the post's snapshot, one audit row each."""
    snapshot = {field: getattr(post, field) for field in load_migration().READER_FIELDS}
    for when, change in steps:
        snapshot = {**snapshot, **change}
        db.add(Audit(actor="t", action="post.update", entity_id=post.id, snapshot=dict(snapshot), created_at=when))
    return snapshot


def seed_backfill_posts():
    with Session.begin() as db:
        seed = BlogPost(slug="seed", title="种子", content_md="旧", status="published", published_at=T0,
                        updated_at=T0 + timedelta(days=20))  # imported/pinned later: updated_at must not count
        edited = BlogPost(slug="edited", title="改过", content_md="新", status="published", published_at=T0,
                          updated_at=T0 + timedelta(days=30))
        offline = BlogPost(slug="offline", title="库里改", content_md="直接改库", status="published", published_at=T0,
                           updated_at=T0 + timedelta(days=9))
        withdrawn = BlogPost(slug="withdrawn", title="撤回", content_md="终", status="draft", published_at=T0)
        archived = BlogPost(slug="archived", title="归档", content_md="档", status="archived", published_at=T0)
        draft = BlogPost(slug="draft", title="草稿", content_md="x", status="draft")
        db.add_all([seed, edited, offline, withdrawn, archived, draft])
        db.flush()
        audit_trail(db, seed, [(T0, {}), (T0 + timedelta(days=20), {"featured": True})])  # pin only
        audit_trail(db, edited, [(T0, {"content_md": "旧"}), (T0 + timedelta(days=4), {"content_md": "中"}),
                                 (T0 + timedelta(days=6), {"content_md": "新"}), (T0 + timedelta(days=30), {})])
        audit_trail(db, offline, [(T0, {"content_md": "旧的"}), (T0 + timedelta(days=2), {"content_md": "更旧"})])
        audit_trail(db, withdrawn, [(T0, {"content_md": "初"}), (T0 + timedelta(days=3), {"content_md": "终"})])
        return {p.slug: p.id for p in (seed, edited, offline, withdrawn, archived, draft)}


def stored_times(ids):
    with engine.begin() as conn:
        return {slug: conn.scalar(text("SELECT content_updated_at FROM posts WHERE id = :i"), {"i": i}) for slug, i in ids.items()}


def test_migration_backfill_is_one_statement_published_at_for_every_ever_published_post():
    migration = load_migration()
    ids = seed_backfill_posts()
    statements = []
    with engine.begin() as conn:
        conn.execute(text("UPDATE posts SET content_updated_at = NULL"))
        listener = lambda c, cur, stmt, *a: statements.append(stmt)
        event.listen(engine, "before_cursor_execute", listener)
        try:
            migration.backfill(conn)
        finally:
            event.remove(engine, "before_cursor_execute", listener)
    assert len(statements) == 1 and "audit" not in statements[0].lower()
    got = stored_times(ids)
    assert all(got[slug] == T0 for slug in ("seed", "edited", "offline", "withdrawn", "archived"))  # withdrawn and archived too
    assert got["draft"] is None


def test_backfill_script_restores_real_edit_times_from_the_audit_trail():
    from scripts import backfill_content_updated_at as script
    ids = seed_backfill_posts()
    with engine.begin() as conn:
        conn.execute(text("UPDATE posts SET content_updated_at = published_at WHERE published_at IS NOT NULL"))
        before_updated_at = conn.scalar(text("SELECT updated_at FROM posts WHERE id = :i"), {"i": ids["edited"]})

    dry = script.run(dry_run=True, batch_size=2)
    assert {row[0] for row in dry} == {ids["edited"], ids["withdrawn"]}
    assert all(v == T0 for v in stored_times(ids).values() if v is not None)  # dry run wrote nothing

    script.run(batch_size=2)  # several small batches
    got = stored_times(ids)
    assert got["seed"] == T0  # publication time, not the pin / import time
    assert got["edited"] == T0 + timedelta(days=6)  # last real text change
    assert got["offline"] == T0  # trail does not end in the current text: not trusted
    assert got["withdrawn"] == T0 + timedelta(days=3)  # withdrawn posts are restored as well
    assert got["archived"] == T0 and got["draft"] is None
    with engine.begin() as conn:
        assert conn.scalar(text("SELECT updated_at FROM posts WHERE id = :i"), {"i": ids["edited"]}) == before_updated_at
    assert script.run() == []  # repeatable: nothing left to change
    # never moves a time earlier
    with engine.begin() as conn:
        conn.execute(text("UPDATE posts SET content_updated_at = :v WHERE id = :i"), {"v": T0 + timedelta(days=50), "i": ids["edited"]})
    script.run()
    assert stored_times(ids)["edited"] == T0 + timedelta(days=50)


def test_backfill_preserves_a_newer_timestamp_committed_after_reading_the_audit(monkeypatch):
    from scripts import backfill_content_updated_at as script

    ids = seed_backfill_posts()
    with engine.begin() as conn:
        conn.execute(text("UPDATE posts SET content_updated_at = published_at WHERE published_at IS NOT NULL"))
    latest = T0 + timedelta(days=50)
    last_text_edit = script.last_text_edit

    def edit_after_audit(db, post):
        edit = last_text_edit(db, post)
        if post.id == ids["edited"]:
            with engine.begin() as conn:
                conn.execute(text("UPDATE posts SET content_updated_at = :v WHERE id = :i"),
                             {"v": latest, "i": post.id})
        return edit

    monkeypatch.setattr(script, "last_text_edit", edit_after_audit)
    assert ids["edited"] not in {row[0] for row in script.run()}
    assert stored_times(ids)["edited"] == latest


def test_backfill_script_dry_run_from_the_command_line():
    ids = seed_backfill_posts()
    with engine.begin() as conn:
        conn.execute(text("UPDATE posts SET content_updated_at = published_at WHERE published_at IS NOT NULL"))
    result = subprocess.run([sys.executable, "-m", "scripts.backfill_content_updated_at", "--dry-run"],
                            capture_output=True, text=True, cwd=ROOT)
    assert result.returncode == 0, result.stderr
    assert ids["edited"] in result.stdout and ids["seed"] not in result.stdout
    assert stored_times(ids)["edited"] == T0


def alembic(*args, **kwargs):
    exe = str(Path(sys.executable).parent / "alembic")
    return subprocess.run([exe, *args], capture_output=True, text=True, cwd=ROOT, **kwargs)


def test_migration_upgrade_and_downgrade_with_existing_rows():
    try:
        assert alembic("downgrade", "b9e4d2f1a034").returncode == 0
        with engine.begin() as conn:
            assert conn.scalar(text("SELECT count(*) FROM information_schema.columns WHERE table_name='posts' AND column_name='content_updated_at'")) == 0
            conn.execute(text(
                "INSERT INTO posts (id, slug, title, title_en, excerpt, excerpt_en, content_md, content_en_md, category, players, tags, "
                "source_item_ids, author_name, reading_minutes, featured, status, published_at, created_at, updated_at, version) "
                "VALUES ('legacy-1', 'legacy', 't', '', '', '', '正文', '', 'briefing', '[]', '[]', '[]', 'x', 4, false, 'published', "
                ":p, :p, :u, 1)"), {"p": T0, "u": T0 + timedelta(days=11)})
        result = alembic("upgrade", "head")
        assert result.returncode == 0, result.stderr
        with engine.begin() as conn:
            assert conn.scalar(text("SELECT content_updated_at FROM posts WHERE id = 'legacy-1'")) == T0
        assert alembic("check").returncode == 0
        assert alembic("downgrade", "b9e4d2f1a034").returncode == 0
    finally:
        assert alembic("upgrade", "head").returncode == 0


def test_migration_gives_up_quickly_when_the_posts_table_is_locked():
    try:
        assert alembic("downgrade", "b9e4d2f1a034").returncode == 0
        with engine.connect() as holder:
            holder.execute(text("BEGIN"))
            holder.execute(text("LOCK TABLE posts IN ACCESS EXCLUSIVE MODE"))
            started = time.monotonic()
            result = alembic("upgrade", "head")
            elapsed = time.monotonic() - started
            holder.execute(text("ROLLBACK"))
        assert result.returncode != 0 and "lock timeout" in result.stderr.lower()
        assert elapsed < 30
    finally:
        assert alembic("upgrade", "head").returncode == 0


# ---- 11 is the restored concrete lastmod assertions in tests/test_search_discovery.py ----
