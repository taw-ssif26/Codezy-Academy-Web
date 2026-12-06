"""Add cohort-specific participant information."""
from alembic import op
import sqlalchemy as sa
revision='0018'
down_revision='0017'
branch_labels=None
depends_on=None

def upgrade():
    op.create_table('cohort_content',sa.Column('cohort_id',sa.String(36),sa.ForeignKey('bootcamp_cohorts.id',ondelete='CASCADE'),primary_key=True),sa.Column('schedule',sa.Text(),nullable=False),sa.Column('instructors',sa.Text(),nullable=False),sa.Column('announcement',sa.Text(),nullable=False),sa.Column('resources',sa.JSON(),nullable=False),sa.Column('updated_at',sa.DateTime(timezone=True),nullable=False))
def downgrade():op.drop_table('cohort_content')
