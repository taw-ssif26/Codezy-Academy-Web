"""Pending authenticated administrator factor replacement."""
from alembic import op
import sqlalchemy as sa
revision='0009'
down_revision='0008'
branch_labels=None
depends_on=None

def upgrade():
    op.create_table('pending_mfa_replacements',
        sa.Column('user_id',sa.String(36),sa.ForeignKey('users.id',ondelete='CASCADE'),primary_key=True),
        sa.Column('session_id',sa.String(36),sa.ForeignKey('auth_sessions.id',ondelete='CASCADE'),nullable=False),
        sa.Column('secret_cipher',sa.Text(),nullable=False),
        sa.Column('expires_at',sa.DateTime(timezone=True),nullable=False))

def downgrade():
    op.drop_table('pending_mfa_replacements')
