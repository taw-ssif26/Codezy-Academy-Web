"""Durable automatic waitlist promotion work."""
from alembic import op
import sqlalchemy as sa
revision='0023'
down_revision='0022'
branch_labels=None
depends_on=None

def upgrade():
    op.create_table('waitlist_promotion_jobs',sa.Column('event_slug',sa.String(120),sa.ForeignKey('events.slug',ondelete='CASCADE'),primary_key=True))
    op.execute('INSERT INTO waitlist_promotion_jobs (event_slug) SELECT DISTINCT event_slug FROM event_waitlist')

def downgrade():
    op.drop_table('waitlist_promotion_jobs')
