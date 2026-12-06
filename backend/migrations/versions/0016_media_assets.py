"""Media metadata for private S3-compatible object storage."""
from alembic import op
import sqlalchemy as sa
revision='0016'
down_revision='0015'
branch_labels=None
depends_on=None

def upgrade():
    op.create_table('media_assets',sa.Column('id',sa.String(36),primary_key=True),sa.Column('object_key',sa.String(100),nullable=False,unique=True),sa.Column('label',sa.String(160),nullable=False),sa.Column('content_type',sa.String(30),nullable=False),sa.Column('width',sa.Integer(),nullable=False),sa.Column('height',sa.Integer(),nullable=False),sa.Column('size_bytes',sa.Integer(),nullable=False),sa.Column('state',sa.String(20),nullable=False),sa.Column('created_at',sa.DateTime(timezone=True),nullable=False))
    op.create_index('ix_media_assets_state','media_assets',['state'])
def downgrade():
    op.drop_index('ix_media_assets_state',table_name='media_assets');op.drop_table('media_assets')
