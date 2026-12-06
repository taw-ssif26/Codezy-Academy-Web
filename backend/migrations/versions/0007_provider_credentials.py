"""Encrypted merchant configuration."""
from alembic import op
import sqlalchemy as sa
revision='0007'
down_revision='0006'
branch_labels=None
depends_on=None

def upgrade():
    op.create_table('provider_credentials',sa.Column('provider',sa.String(24),primary_key=True),sa.Column('encrypted_config',sa.String(8192),nullable=False),sa.Column('updated_at',sa.DateTime(timezone=True),nullable=False))

def downgrade():
    op.drop_table('provider_credentials')
