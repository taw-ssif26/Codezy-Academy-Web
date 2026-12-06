"""Enforced administrator MFA and recovery codes."""
from alembic import op
import sqlalchemy as sa
revision='0008'
down_revision='0007'
branch_labels=None
depends_on=None

def upgrade():
    op.add_column('auth_sessions',sa.Column('mfa_verified',sa.Boolean(),nullable=False,server_default=sa.false()))
    op.create_table('admin_mfa',sa.Column('user_id',sa.String(36),sa.ForeignKey('users.id',ondelete='CASCADE'),primary_key=True),sa.Column('secret_cipher',sa.Text(),nullable=False),sa.Column('enabled',sa.Boolean(),nullable=False),sa.Column('setup_expires_at',sa.DateTime(timezone=True)),sa.Column('last_step',sa.Integer(),nullable=False))
    op.create_table('mfa_recovery_codes',sa.Column('code_hash',sa.String(64),primary_key=True),sa.Column('user_id',sa.String(36),sa.ForeignKey('users.id',ondelete='CASCADE'),nullable=False))
    op.create_index('ix_mfa_recovery_codes_user_id','mfa_recovery_codes',['user_id'])

def downgrade():
    op.drop_index('ix_mfa_recovery_codes_user_id',table_name='mfa_recovery_codes');op.drop_table('mfa_recovery_codes');op.drop_table('admin_mfa');op.drop_column('auth_sessions','mfa_verified')
