"""Durable admin email campaigns and individual delivery state."""
from alembic import op
import sqlalchemy as sa
revision='0024'
down_revision='0023'
branch_labels=None
depends_on=None

def upgrade():
    op.create_table('admin_mail_campaigns',sa.Column('id',sa.String(36),primary_key=True),sa.Column('actor_id',sa.String(36),sa.ForeignKey('users.id'),nullable=False),sa.Column('subject',sa.String(180),nullable=False),sa.Column('body',sa.Text(),nullable=False),sa.Column('audience',sa.String(20),nullable=False),sa.Column('created_at',sa.DateTime(timezone=True),nullable=False))
    op.create_table('admin_mail_deliveries',sa.Column('campaign_id',sa.String(36),sa.ForeignKey('admin_mail_campaigns.id',ondelete='CASCADE'),primary_key=True),sa.Column('email',sa.String(255),primary_key=True),sa.Column('user_id',sa.String(36),sa.ForeignKey('users.id',ondelete='CASCADE')),sa.Column('name',sa.String(120),nullable=False),sa.Column('status',sa.String(20),nullable=False),sa.Column('attempted_at',sa.DateTime(timezone=True)),sa.Column('finished_at',sa.DateTime(timezone=True)))
    op.create_index('ix_admin_mail_delivery_status','admin_mail_deliveries',['status']);op.create_index('ix_admin_mail_delivery_user','admin_mail_deliveries',['user_id'])
def downgrade():
    op.drop_index('ix_admin_mail_delivery_user',table_name='admin_mail_deliveries');op.drop_index('ix_admin_mail_delivery_status',table_name='admin_mail_deliveries');op.drop_table('admin_mail_deliveries');op.drop_table('admin_mail_campaigns')
