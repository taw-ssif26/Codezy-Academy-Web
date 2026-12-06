"""Add learner-owned submissions for moderated showcase publication."""
from alembic import op
import sqlalchemy as sa
revision='0015'
down_revision='0014'
branch_labels=None
depends_on=None

def upgrade():
    op.create_table('project_submissions',sa.Column('id',sa.String(36),primary_key=True),sa.Column('user_id',sa.String(36),sa.ForeignKey('users.id',ondelete='CASCADE'),nullable=False),sa.Column('title',sa.String(200),nullable=False),sa.Column('summary',sa.Text(),nullable=False),sa.Column('authors',sa.String(300),nullable=False),sa.Column('path',sa.String(30),nullable=False),sa.Column('status',sa.String(20),nullable=False),sa.Column('project_slug',sa.String(120),sa.ForeignKey('projects.slug',ondelete='SET NULL'),unique=True),sa.Column('created_at',sa.DateTime(timezone=True),nullable=False),sa.Column('updated_at',sa.DateTime(timezone=True),nullable=False))
    op.create_index('ix_project_submissions_user_id','project_submissions',['user_id'])
    op.create_index('ix_project_submissions_status','project_submissions',['status'])
def downgrade():
    op.drop_index('ix_project_submissions_status',table_name='project_submissions');op.drop_index('ix_project_submissions_user_id',table_name='project_submissions');op.drop_table('project_submissions')
