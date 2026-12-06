"""Event waitlist and attendance surviving reservation cancellation."""
from alembic import op
import sqlalchemy as sa
revision='0013'
down_revision='0012'
branch_labels=None
depends_on=None

def upgrade():
    op.create_table('event_waitlist',sa.Column('user_id',sa.String(36),sa.ForeignKey('users.id',ondelete='CASCADE'),primary_key=True),sa.Column('event_slug',sa.String(120),sa.ForeignKey('events.slug',ondelete='CASCADE'),primary_key=True),sa.Column('joined_at',sa.DateTime(timezone=True),nullable=False))
    op.create_index('ix_event_waitlist_order','event_waitlist',['event_slug','joined_at','user_id'])
    op.create_table('event_attendance',sa.Column('user_id',sa.String(36),sa.ForeignKey('users.id',ondelete='CASCADE'),primary_key=True),sa.Column('event_slug',sa.String(120),sa.ForeignKey('events.slug',ondelete='CASCADE'),primary_key=True),sa.Column('attended_at',sa.DateTime(timezone=True),nullable=False))
    op.execute('INSERT INTO event_attendance (user_id,event_slug,attended_at) SELECT user_id,event_slug,attended_at FROM event_registrations WHERE attended_at IS NOT NULL')
    op.drop_column('event_registrations','attended_at')

def downgrade():
    op.add_column('event_registrations',sa.Column('attended_at',sa.DateTime(timezone=True),nullable=True))
    op.execute('UPDATE event_registrations SET attended_at = (SELECT event_attendance.attended_at FROM event_attendance WHERE event_attendance.user_id=event_registrations.user_id AND event_attendance.event_slug=event_registrations.event_slug)')
    op.drop_table('event_attendance')
    op.drop_index('ix_event_waitlist_order',table_name='event_waitlist')
    op.drop_table('event_waitlist')
