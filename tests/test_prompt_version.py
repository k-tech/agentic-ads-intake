"""Generated posts record which prompt version wrote them, and a prompt edit cannot ship without a version bump."""
import hashlib

from sqlalchemy import select

from app import pipeline
from app.config import config
from app.models import BlogPost, Session, Settings
from app.pipeline import add_line
from app.schemas import DailyBriefing

# Fingerprint of each prompt version. If you change a prompt's wording, bump its *_PROMPT_VERSION in
# app/pipeline.py and replace the entry here (old versions stay in posts.prompt_version for comparison).
FINGERPRINTS = {
    "briefing-v1": "f0d46d53c42f9ae193078e900645a4fb02a67af5f7e213b6e699b74006b8e4ee",
    "article-v1": "d9bfcd3d9762a9a6d6bc22f8f32b5ac7d5028c6557624b9fec8ff5bb2f3b0b66",
}


def _sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def test_prompt_text_matches_its_version():
    briefing = _sha(pipeline.BRIEFING_SYSTEM_PROMPT)
    article = _sha(pipeline.article_system_prompt(1) + "\x00" + pipeline.article_system_prompt(2))
    assert FINGERPRINTS.get(pipeline.BRIEFING_PROMPT_VERSION) == briefing, (
        "The daily-briefing prompt changed: bump BRIEFING_PROMPT_VERSION and update FINGERPRINTS")
    assert FINGERPRINTS.get(pipeline.ARTICLE_PROMPT_VERSION) == article, (
        "The AI-article prompt changed: bump ARTICLE_PROMPT_VERSION and update FINGERPRINTS")


def _brief(item_id):
    return DailyBriefing(title="智能体广告简报", title_en="Agentic ads briefing", excerpt="智能体广告当日动态的简要汇总。",
                         excerpt_en="A short summary of the day's agentic advertising signals.",
                         content_md="## 正文\n\n" + "智能体参与投放流程的进展说明。" * 10,
                         content_en_md="## Body\n\n" + "Agents taking part in ad workflows. " * 5,
                         players=[], tags=[], reading_minutes=3, cited_item_ids=[item_id])


async def test_generated_posts_record_prompt_version(monkeypatch):
    with Session.begin() as db:
        item, _ = add_line(db, "https://example.com/agent-1", title="Agent", raw_text="text " * 50)
        item.status, item.category = "candidate", "protocol"
        item_id = item.id
        cfg = db.get(Settings, 1); cfg.data = {**cfg.data, "briefing_auto_publish": False}
    seen_systems = []

    async def model(run_id, system, user):
        seen_systems.append(system)
        return _brief(item_id)

    monkeypatch.setattr(pipeline, "_invoke_article_model", model)
    monkeypatch.setattr(config(), "model_api_key", "k")
    monkeypatch.setattr(config(), "model_name", "m")
    monkeypatch.setattr(pipeline.indexnow, "queue_post", lambda db, post: None)

    briefing = await pipeline.generate_daily_briefing("run-brief")
    article = await pipeline.generate_ai_article("run-article", {"item_ids": [item_id], "auto_publish": False})

    assert seen_systems[0].startswith(pipeline.BRIEFING_SYSTEM_PROMPT)
    assert seen_systems[1].startswith(pipeline.article_system_prompt(1))
    with Session() as db:
        versions = {p.slug: p.prompt_version for p in db.scalars(select(BlogPost))}
    assert versions[briefing["slug"]] == pipeline.BRIEFING_PROMPT_VERSION
    assert versions[article["slug"]] == pipeline.ARTICLE_PROMPT_VERSION


def test_hand_written_posts_have_no_prompt_version(human):
    r = human.post("/api/v1/posts", json={"slug": "hand-written", "title": "人工稿", "content_md": "正文" * 20})
    assert r.status_code == 201, r.text
    assert r.json()["prompt_version"] is None
