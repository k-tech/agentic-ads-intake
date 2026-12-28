"""rivals"""
from alembic import op
import sqlalchemy as sa

revision = 'a4c8e1f6b725'
down_revision = 'f3b7d2a9c814'
branch_labels = None
depends_on = None


def upgrade():
    # New tables only; nothing existing is read or changed.
    op.create_table(
        'rival_sites',
        sa.Column('site', sa.String(length=120), nullable=False),
        sa.Column('since', sa.DateTime(timezone=True), nullable=False),
        sa.Column('tried_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('checked_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('error', sa.String(length=200), nullable=False),
        sa.Column('state', sa.JSON(), nullable=False),
        sa.PrimaryKeyConstraint('site'),
    )
    op.create_table(
        'rival_pages',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('site', sa.String(length=120), nullable=False),
        sa.Column('url', sa.String(length=1000), nullable=False),
        sa.Column('section', sa.String(length=80), nullable=False),
        sa.Column('article', sa.Boolean(), nullable=False),
        sa.Column('title', sa.String(length=500), nullable=False),
        sa.Column('published_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('modified_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('first_seen_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('read_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('gone_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('baseline', sa.Boolean(), nullable=False),
        sa.Column('stale', sa.Boolean(), nullable=False),
        sa.Column('failures', sa.Integer(), nullable=False),
        sa.Column('retry_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('hash', sa.String(length=64), nullable=False),
        sa.Column('data', sa.JSON(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('url'),
    )
    op.create_index('ix_rival_pages_published', 'rival_pages', ['site', 'published_at'])
    op.create_table(
        'rival_changes',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('site', sa.String(length=120), nullable=False),
        sa.Column('kind', sa.String(length=20), nullable=False),
        sa.Column('at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('url', sa.String(length=1000), nullable=False),
        sa.Column('title', sa.String(length=500), nullable=False),
        sa.Column('data', sa.JSON(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_rival_changes_at', 'rival_changes', ['site', 'at'])


def downgrade():
    op.drop_table('rival_changes')
    op.drop_table('rival_pages')
    op.drop_table('rival_sites')
