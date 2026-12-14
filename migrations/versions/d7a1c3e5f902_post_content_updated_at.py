"""post_content_updated_at"""
from alembic import op
import sqlalchemy as sa

revision = 'd7a1c3e5f902'
down_revision = 'b9e4d2f1a034'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('posts', sa.Column('content_updated_at', sa.DateTime(timezone=True), nullable=True))
    # Best available estimate for existing posts: the last row change, never before publication.
    op.execute("UPDATE posts SET content_updated_at = GREATEST(published_at, updated_at) WHERE status = 'published'")


def downgrade():
    op.drop_column('posts', 'content_updated_at')
