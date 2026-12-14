"""post_prompt_version"""
from alembic import op
import sqlalchemy as sa

revision = 'e4c2b8d6a710'
down_revision = 'd7a1c3e5f902'
branch_labels = None
depends_on = None


def upgrade():
    # Nullable column with no default: a metadata-only change, no table rewrite. Existing posts stay NULL because
    # the prompt that wrote them was never recorded.
    op.execute("SET LOCAL lock_timeout = '5s'")
    op.add_column('posts', sa.Column('prompt_version', sa.String(length=40), nullable=True))


def downgrade():
    op.execute("SET LOCAL lock_timeout = '5s'")
    op.drop_column('posts', 'prompt_version')
