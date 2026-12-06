"""Attendance on confirmed event reservations."""
from alembic import op
import sqlalchemy as sa
revision='0012'
down_revision='0011'
branch_labels=None
depends_on=None

def upgrade():
    op.add_column('event_registrations',sa.Column('attended_at',sa.DateTime(timezone=True),nullable=True))

def downgrade():
    op.drop_column('event_registrations','attended_at')
