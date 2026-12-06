"""Private, bounded profile images."""
from alembic import op
import sqlalchemy as sa
revision='0030'
down_revision='0029'
branch_labels=None
depends_on=None

def upgrade():
    op.add_column('users',sa.Column('avatar_version',sa.String(32),nullable=True))
    op.create_table('user_avatars',sa.Column('user_id',sa.String(36),sa.ForeignKey('users.id',ondelete='CASCADE'),primary_key=True),sa.Column('image',sa.LargeBinary(),nullable=False),sa.Column('updated_at',sa.DateTime(timezone=True),nullable=False))
def downgrade():
    op.drop_table('user_avatars');op.drop_column('users','avatar_version')
