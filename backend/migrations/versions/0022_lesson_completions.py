"""Persistent learner-marked lesson completions."""
from alembic import op
import sqlalchemy as sa
revision = '0022'
down_revision = '0021'
branch_labels = None
depends_on = None

def upgrade():
    op.create_table('lesson_completions',
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('lesson_id', sa.String(36), sa.ForeignKey('lessons.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=False))
    op.create_index('ix_lesson_completions_lesson_id', 'lesson_completions', ['lesson_id'])

def downgrade():
    op.drop_index('ix_lesson_completions_lesson_id', table_name='lesson_completions')
    op.drop_table('lesson_completions')
