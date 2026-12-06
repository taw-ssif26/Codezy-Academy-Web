"""Reports for moderation of public projects."""
from alembic import op
import sqlalchemy as sa
revision='0021'
down_revision='0020'
branch_labels=None
depends_on=None

def upgrade():
    op.create_table('project_reports',sa.Column('id',sa.String(36),primary_key=True),sa.Column('reporter_id',sa.String(36),sa.ForeignKey('users.id',ondelete='CASCADE'),nullable=False),sa.Column('project_slug',sa.String(120),sa.ForeignKey('projects.slug',ondelete='CASCADE'),nullable=False),sa.Column('reason',sa.Text(),nullable=False),sa.Column('status',sa.String(20),nullable=False),sa.Column('created_at',sa.DateTime(timezone=True),nullable=False),sa.Column('resolved_at',sa.DateTime(timezone=True)))
    op.create_index('ix_project_reports_reporter_id','project_reports',['reporter_id']);op.create_index('ix_project_reports_project_slug','project_reports',['project_slug']);op.create_index('ix_project_reports_status_created','project_reports',['status','created_at'])
def downgrade():
    op.drop_index('ix_project_reports_status_created',table_name='project_reports');op.drop_index('ix_project_reports_project_slug',table_name='project_reports');op.drop_index('ix_project_reports_reporter_id',table_name='project_reports');op.drop_table('project_reports')
