"""Restore real text-edit times into posts.content_updated_at from the audit trail.

The migration only sets content_updated_at = published_at. Run this by hand after deployment (safe to repeat):

    python -m scripts.backfill_content_updated_at --dry-run
    python -m scripts.backfill_content_updated_at

updated_at also moves on pinning, imports and status changes, so it is not used. The audit trail keeps a snapshot of
every change: the newest snapshot whose reader-visible fields differ from the previous one is the last text edit. The
time is moved only when the trail is trustworthy (it ends in the post's current text) and the edit is later than the
value already stored; it is never moved earlier. Posts are handled in small batches, one short transaction each.
"""
import argparse
import importlib.util
from pathlib import Path

from sqlalchemy import select, text

from app.models import BlogPost, Session

_spec = importlib.util.spec_from_file_location(
    "content_updated_at_migration", Path(__file__).resolve().parent.parent / "migrations/versions/d7a1c3e5f902_post_content_updated_at.py")
_migration = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_migration)
READER_FIELDS = _migration.READER_FIELDS


def last_text_edit(db, post):
    """The time of the last confirmed text edit, or None when the audit trail cannot confirm one."""
    trail = db.execute(text("SELECT created_at, snapshot FROM audit WHERE entity_id = :id ORDER BY created_at, id"),
                       {"id": post.id}).all()
    current = [getattr(post, field) for field in READER_FIELDS]
    last_edit = previous = None
    for created_at, snapshot in trail:
        if not isinstance(snapshot, dict) or "content_md" not in snapshot:
            continue
        signature = [snapshot.get(field) for field in READER_FIELDS]
        if previous is not None and signature != previous:
            last_edit = created_at
        previous = signature
    return last_edit if last_edit is not None and previous == current else None


def run(dry_run=False, batch_size=50):
    """Returns the list of (post id, old value, new value) that were (or, with dry_run, would be) changed."""
    changed, after = [], ""
    while True:
        with Session.begin() as db:  # one short transaction per batch
            posts = db.scalars(select(BlogPost).where(BlogPost.published_at.is_not(None), BlogPost.id > after)
                               .order_by(BlogPost.id).limit(batch_size)).all()
            if not posts:
                return changed
            for post in posts:
                edit = last_text_edit(db, post)
                if edit is None or post.content_updated_at is None or edit <= post.content_updated_at:
                    continue
                if not dry_run:
                    # A live edit may have committed since this batch read the post and its audit trail.
                    updated = db.scalar(text(
                        "UPDATE posts SET content_updated_at = :edit "
                        "WHERE id = :id AND content_updated_at = :previous RETURNING id"
                    ), {"edit": edit, "id": post.id, "previous": post.content_updated_at})
                    if updated is None:
                        continue
                changed.append((post.id, post.content_updated_at, edit))
            after = posts[-1].id


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dry-run", action="store_true", help="show what would change without writing")
    parser.add_argument("--batch-size", type=int, default=50)
    args = parser.parse_args()
    for post_id, old, new in run(args.dry_run, args.batch_size):
        print(f"{post_id}: {old.isoformat()} -> {new.isoformat()}")
    print(("would update" if args.dry_run else "updated") + " done")


if __name__ == "__main__":
    main()
