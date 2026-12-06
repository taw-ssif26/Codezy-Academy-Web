"""Support stable, ordered event pagination."""
from alembic import op
revision='0028'
down_revision='0027'
branch_labels=None
depends_on=None

def upgrade():op.create_index('ix_events_published_start_slug','events',['published','starts_at','slug'])
def downgrade():op.drop_index('ix_events_published_start_slug',table_name='events')
