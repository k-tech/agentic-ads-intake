"""post_content_updated_at"""
from alembic import op
import sqlalchemy as sa

revision = 'd7a1c3e5f902'
down_revision = 'b9e4d2f1a034'
branch_labels = None
depends_on = None

# Frozen copy of the reader-visible post fields (see app.service.READER_VISIBLE_POST_FIELDS).
# scripts/backfill_content_updated_at.py uses the same list to restore real edit times after deployment.
READER_FIELDS = ("slug", "title", "title_en", "excerpt", "excerpt_en", "content_md", "content_en_md",
                 "players", "tags", "author_name", "source_item_ids")


def backfill(connection):
    """One batch UPDATE: every post that was ever published (including withdrawn or archived ones) starts at its
    publication time. Restoring real edit times from the audit trail is done afterwards by
    scripts/backfill_content_updated_at.py, in small transactions, so the migration holds its lock only briefly."""
    connection.execute(sa.text(
        "UPDATE posts SET content_updated_at = published_at WHERE published_at IS NOT NULL"))


def upgrade():
    # Fail fast instead of queueing behind a long transaction and stalling live reads and writes.
    op.execute("SET LOCAL lock_timeout = '5s'")
    op.add_column('posts', sa.Column('content_updated_at', sa.DateTime(timezone=True), nullable=True))
    backfill(op.get_bind())


def downgrade():
    op.execute("SET LOCAL lock_timeout = '5s'")
    op.drop_column('posts', 'content_updated_at')
