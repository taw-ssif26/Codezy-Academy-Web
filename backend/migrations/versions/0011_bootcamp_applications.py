"""Learner applications for an identified bootcamp cohort."""
from alembic import op
import sqlalchemy as sa
revision='0011'
down_revision='0010'
branch_labels=None
depends_on=None

def upgrade():
    op.create_table('bootcamp_applications',
        sa.Column('id',sa.String(36),primary_key=True),
        sa.Column('user_id',sa.String(36),sa.ForeignKey('users.id',ondelete='CASCADE'),nullable=False),
        sa.Column('bootcamp_slug',sa.String(120),sa.ForeignKey('bootcamps.slug',ondelete='CASCADE'),nullable=False),
        sa.Column('cohort_at',sa.DateTime(timezone=True),nullable=False),
        sa.Column('motivation',sa.Text(),nullable=False),
        sa.Column('status',sa.String(20),nullable=False),
        sa.Column('created_at',sa.DateTime(timezone=True),nullable=False),
        sa.Column('updated_at',sa.DateTime(timezone=True),nullable=False),
        sa.UniqueConstraint('user_id','bootcamp_slug','cohort_at',name='uq_bootcamp_application_cohort'))
    op.create_index('ix_bootcamp_applications_user_id','bootcamp_applications',['user_id'])
    op.create_index('ix_bootcamp_applications_bootcamp_slug','bootcamp_applications',['bootcamp_slug'])

def downgrade():
    op.drop_index('ix_bootcamp_applications_bootcamp_slug',table_name='bootcamp_applications')
    op.drop_index('ix_bootcamp_applications_user_id',table_name='bootcamp_applications')
    op.drop_table('bootcamp_applications')
