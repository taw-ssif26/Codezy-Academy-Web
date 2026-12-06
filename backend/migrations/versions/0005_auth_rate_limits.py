"""Atomic authentication rate limit windows."""
from alembic import op
import sqlalchemy as sa
revision='0005'
down_revision='0004'
branch_labels=None
depends_on=None

def upgrade():
    op.create_table('auth_rate_buckets',sa.Column('key',sa.String(64),primary_key=True),sa.Column('window',sa.Integer(),primary_key=True),sa.Column('count',sa.Integer(),nullable=False))

def downgrade():
    op.drop_table('auth_rate_buckets')
