"""Tests for external pre-fetched item ingestion (POST /api/v1/items, MCP ingest_item, mark_source_checked)."""
from sqlalchemy import select
from app.models import Session, Source, Item, Run, Settings


def _seed_manual_source(status="approved", mode="manual", url="https://www.reddit.com/r/adops/"):
    with Session.begin() as db:
        s = Source(name="Reddit r/adops", url=url, mode=mode, channel="Reddit", status=status, proposed_by="seed")
        db.add(s)
        db.flush()
        return s.id


def _confirm_budget():
    with Session.begin() as db:
        cfg = db.get(Settings, 1)
        cfg.data = {**cfg.data, "budget_confirmed": True, "budget_limit_enabled": False}


def test_ingest_item_creates_dedupes_updates_source_and_queues_analysis(client, api_headers, monkeypatch):
    monkeypatch.setattr("app.service.validate_public_url", lambda u: u)
    _confirm_budget()
    source_id = _seed_manual_source()
    payload = {
        "url": "https://www.reddit.com/r/adops/comments/abc123/agentic_buying_discussion/",
        "title": "Anyone testing AdCP / agentic buying in production?",
        "raw_text": "We have been piloting an AdCP-compatible buying agent for CTV campaigns over the last three weeks with solid pacing control.",
        "source_id": source_id,
        "published_date": "2026-11-27",
        "analyze": True,
    }
    r1 = client.post("/api/v1/items", headers=api_headers, json=payload)
    assert r1.status_code == 201, r1.text
    body1 = r1.json()
    assert body1["created"] is True
    assert body1["item"]["source_id"] == source_id
    assert body1["item"]["published_date"] == "2026-11-27"
    assert body1["run"] is not None
    assert body1["run"]["kind"] == "import"
    assert body1["run"]["params"] == {"item_id": body1["item"]["id"]}

    with Session() as db:
        src = db.get(Source, source_id)
        assert src.last_success_at is not None
        item = db.get(Item, body1["item"]["id"])
        assert "AdCP-compatible buying agent" in item.raw_text

    # Second submission of same URL deduplicates cleanly without creating a duplicate item or run
    r2 = client.post("/api/v1/items", headers=api_headers, json=payload)
    assert r2.status_code == 201, r2.text
    body2 = r2.json()
    assert body2["created"] is False
    assert body2["item"]["id"] == body1["item"]["id"]
    assert body2["run"]["id"] == body1["run"]["id"]

    with Session() as db:
        assert len(list(db.scalars(select(Item)))) == 1
        assert len(list(db.scalars(select(Run)))) == 1


def test_ingest_item_rejects_unapproved_source_and_mark_checked_only_for_manual(client, api_headers, monkeypatch):
    monkeypatch.setattr("app.service.validate_public_url", lambda u: u)
    proposed_id = _seed_manual_source(status="proposed", url="https://www.instagram.com/metaforbusiness/")
    r = client.post("/api/v1/items", headers=api_headers, json={
        "url": "https://www.instagram.com/p/XYZ123/",
        "title": "Meta Business update",
        "raw_text": "Official Meta for Business announcement covering Advantage+ AI campaign automation features.",
        "source_id": proposed_id,
    })
    assert r.status_code == 409

    html_id = _seed_manual_source(status="approved", mode="html", url="https://x.com/IABTechLab")
    r_html = client.post(f"/api/v1/sources/{html_id}/checked", headers=api_headers, json={"note": "sweep"})
    assert r_html.status_code == 409

    manual_id = _seed_manual_source(status="approved", mode="manual", url="https://www.reddit.com/r/adops/")
    r_ok = client.post(f"/api/v1/sources/{manual_id}/checked", headers=api_headers, json={"note": "No new relevant posts"})
    assert r_ok.status_code == 200, r_ok.text
    assert r_ok.json()["last_success_at"] is not None
