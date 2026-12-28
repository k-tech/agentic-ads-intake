"""performance_records"""
from alembic import op
import sqlalchemy as sa

revision = 'f3b7d2a9c814'
down_revision = 'e4c2b8d6a710'
branch_labels = None
depends_on = None


def upgrade():
    # New table only; nothing existing is read or changed.
    op.create_table(
        'performance_records',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('key', sa.String(length=320), nullable=False),
        sa.Column('kind', sa.String(length=20), nullable=False),
        sa.Column('engine', sa.String(length=30), nullable=False),
        sa.Column('variant', sa.String(length=20), nullable=False),
        sa.Column('slug', sa.String(length=160), nullable=False),
        sa.Column('measured_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('data', sa.JSON(), nullable=False),
        sa.Column('reported_by', sa.String(length=200), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('key'),
    )
    op.create_index('ix_performance_records_slug', 'performance_records', ['slug'])
    op.create_index('ix_performance_lookup', 'performance_records', ['kind', 'engine', 'variant', 'slug', 'measured_at'])


def downgrade():
    op.drop_table('performance_records')
