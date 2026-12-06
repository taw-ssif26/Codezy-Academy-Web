"""Record free admission basis and bootcamp-to-course access links."""
from alembic import op
import sqlalchemy as sa
revision='0014'
down_revision='0013'
branch_labels=None
depends_on=None

def upgrade():
    op.add_column('bootcamp_applications',sa.Column('admission_basis',sa.String(20),nullable=True))
    # Existing admissions could only be created for a free cohort.
    op.execute("UPDATE bootcamp_applications SET admission_basis='free' WHERE status='admitted'")
    op.create_table('bootcamp_courses',sa.Column('bootcamp_slug',sa.String(120),sa.ForeignKey('bootcamps.slug',ondelete='CASCADE'),primary_key=True),sa.Column('course_slug',sa.String(120),sa.ForeignKey('courses.slug',ondelete='CASCADE'),primary_key=True))

def downgrade():
    op.drop_table('bootcamp_courses')
    op.drop_column('bootcamp_applications','admission_basis')
