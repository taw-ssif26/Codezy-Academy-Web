"""Durable in-app notifications."""
from alembic import op
import sqlalchemy as sa
revision='0019'
down_revision='0018'
branch_labels=None
depends_on=None

def upgrade():
    op.create_table('notifications',sa.Column('id',sa.String(36),primary_key=True),sa.Column('user_id',sa.String(36),sa.ForeignKey('users.id',ondelete='CASCADE'),nullable=False),sa.Column('kind',sa.String(50),nullable=False),sa.Column('message',sa.Text(),nullable=False),sa.Column('target',sa.String(200),nullable=False),sa.Column('created_at',sa.DateTime(timezone=True),nullable=False),sa.Column('read_at',sa.DateTime(timezone=True),nullable=True))
    op.create_index('ix_notifications_user_id','notifications',['user_id'])
    op.create_index('ix_notifications_user_created','notifications',['user_id','created_at'])
def downgrade():
    op.drop_index('ix_notifications_user_created',table_name='notifications');op.drop_index('ix_notifications_user_id',table_name='notifications');op.drop_table('notifications')
