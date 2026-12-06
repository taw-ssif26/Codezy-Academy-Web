"""Latest reviewer feedback and revision number for project submissions."""
from alembic import op
import sqlalchemy as sa
revision='0020'
down_revision='0019'
branch_labels=None
depends_on=None

def upgrade():
    op.add_column('project_submissions',sa.Column('reviewer_feedback',sa.Text(),nullable=False,server_default=''))
    op.add_column('project_submissions',sa.Column('revision',sa.Integer(),nullable=False,server_default='1'))

def downgrade():
    op.drop_column('project_submissions','revision');op.drop_column('project_submissions','reviewer_feedback')
