"""post_content_updated_at"""
from alembic import op
import sqlalchemy as sa

revision = 'd7a1c3e5f902'
down_revision = 'b9e4d2f1a034'
branch_labels = None
depends_on = None

# Frozen copy of the reader-visible post fields (see app.service.READER_VISIBLE_POST_FIELDS).
READER_FIELDS = ("slug", "title", "title_en", "excerpt", "excerpt_en", "content_md", "content_en_md",
                 "players", "tags", "author_name", "source_item_ids")


def backfill(connection):
    """Set content_updated_at on published posts.

    updated_at also moves on pinning, imports and status changes, so it is not used. The audit trail keeps a
    snapshot of every change: the newest snapshot whose reader-visible fields differ from the previous one is the
    last text edit. If the trail does not end in the post's current text (edited outside the app, history
    missing) it cannot be trusted and the publication time is used.
    """
    posts = connection.execute(sa.text(
        "SELECT id, published_at, " + ", ".join(READER_FIELDS) + " FROM posts "
        "WHERE status = 'published' AND published_at IS NOT NULL")).mappings().all()
    for post in posts:
        trail = connection.execute(sa.text(
            "SELECT created_at, snapshot FROM audit WHERE entity_id = :id ORDER BY created_at, id"),
            {"id": post["id"]}).all()
        current = [post[field] for field in READER_FIELDS]
        last_edit = None
        previous = None
        for created_at, snapshot in trail:
            if not isinstance(snapshot, dict) or "content_md" not in snapshot:
                continue
            signature = [snapshot.get(field) for field in READER_FIELDS]
            if previous is not None and signature != previous:
                last_edit = created_at
            previous = signature
        reliable = last_edit is not None and previous == current and last_edit > post["published_at"]
        connection.execute(sa.text("UPDATE posts SET content_updated_at = :value WHERE id = :id"),
                           {"value": last_edit if reliable else post["published_at"], "id": post["id"]})


def upgrade():
    # Fail fast instead of queueing behind a long transaction and stalling live reads and writes.
    op.execute("SET LOCAL lock_timeout = '5s'")
    op.add_column('posts', sa.Column('content_updated_at', sa.DateTime(timezone=True), nullable=True))
    backfill(op.get_bind())


def downgrade():
    op.execute("SET LOCAL lock_timeout = '5s'")
    op.drop_column('posts', 'content_updated_at')
