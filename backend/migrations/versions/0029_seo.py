from alembic import op
import sqlalchemy as sa
revision='0029'
down_revision='0028'
branch_labels=None
depends_on=None

def upgrade():
    op.create_table('seo_entries',sa.Column('path',sa.String(180),primary_key=True),sa.Column('title',sa.String(180),nullable=False),sa.Column('description',sa.String(320),nullable=False),sa.Column('tags',sa.Text(),nullable=False),sa.Column('og_image',sa.String(1000),nullable=False),sa.Column('noindex',sa.Boolean(),nullable=False),sa.Column('updated_at',sa.DateTime(timezone=True),nullable=False))
def downgrade():op.drop_table('seo_entries')
