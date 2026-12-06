"""One-use Turnstile token digests prevent cross-request replay."""
from alembic import op
import sqlalchemy as sa
revision='0025'
down_revision='0024'
branch_labels=None
depends_on=None

def upgrade():
    op.create_table('used_turnstile_tokens',sa.Column('digest',sa.String(64),primary_key=True),sa.Column('expires_at',sa.DateTime(timezone=True),nullable=False))
    op.create_index('ix_used_turnstile_tokens_expires_at','used_turnstile_tokens',['expires_at'])
def downgrade():
    op.drop_index('ix_used_turnstile_tokens_expires_at',table_name='used_turnstile_tokens');op.drop_table('used_turnstile_tokens')
