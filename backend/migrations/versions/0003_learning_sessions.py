"""Persist revocable sessions, free enrollments and lessons."""
from alembic import op
import sqlalchemy as sa
revision="0003"
down_revision="0002"
branch_labels=None
depends_on=None

def upgrade():
    op.create_table("auth_sessions", sa.Column("id",sa.String(36),primary_key=True), sa.Column("user_id",sa.String(36),sa.ForeignKey("users.id",ondelete="CASCADE"),nullable=False), sa.Column("expires_at",sa.DateTime(timezone=True),nullable=False), sa.Column("revoked_at",sa.DateTime(timezone=True)))
    op.create_index("ix_auth_sessions_user_id","auth_sessions",["user_id"])
    op.create_table("enrollments", sa.Column("user_id",sa.String(36),sa.ForeignKey("users.id",ondelete="CASCADE"),primary_key=True), sa.Column("course_slug",sa.String(120),sa.ForeignKey("courses.slug",ondelete="CASCADE"),primary_key=True), sa.Column("created_at",sa.DateTime(timezone=True),nullable=False))
    op.create_table("lessons", sa.Column("id",sa.String(36),primary_key=True), sa.Column("course_slug",sa.String(120),sa.ForeignKey("courses.slug",ondelete="CASCADE"),nullable=False), sa.Column("slug",sa.String(120),nullable=False), sa.Column("title",sa.String(200),nullable=False), sa.Column("body",sa.Text(),nullable=False), sa.Column("position",sa.Integer(),nullable=False), sa.Column("published",sa.Boolean(),nullable=False), sa.UniqueConstraint("course_slug","slug",name="uq_lesson_course_slug"))
    op.create_index("ix_lessons_course_slug","lessons",["course_slug"])

def downgrade():
    op.drop_index("ix_lessons_course_slug",table_name="lessons");op.drop_table("lessons")
    op.drop_table("enrollments")
    op.drop_index("ix_auth_sessions_user_id",table_name="auth_sessions");op.drop_table("auth_sessions")
