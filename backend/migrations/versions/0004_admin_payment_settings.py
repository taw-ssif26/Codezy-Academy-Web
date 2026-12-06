"""Provider preferences and administrative audit."""
from alembic import op
import sqlalchemy as sa
revision = '0004'
down_revision = '0003'
branch_labels = None
depends_on = None

def upgrade():
    op.create_table('payment_settings', sa.Column('provider', sa.String(24), primary_key=True), sa.Column('enabled', sa.Boolean(), nullable=False), sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False))
    op.create_table('admin_audit', sa.Column('id',sa.String(36), primary_key=True),sa.Column('actor_id',sa.String(36),sa.ForeignKey('users.id'),nullable=False),sa.Column('action',sa.String(80),nullable=False),sa.Column('target',sa.String(120),nullable=False),sa.Column('created_at',sa.DateTime(timezone=True),nullable=False))
    op.create_index('ix_admin_audit_actor_id','admin_audit',['actor_id'])

def downgrade():
    op.drop_index('ix_admin_audit_actor_id',table_name='admin_audit')
    op.drop_table('admin_audit')
    op.drop_table('payment_settings')
