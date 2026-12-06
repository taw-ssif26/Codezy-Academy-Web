from alembic import op
import sqlalchemy as sa
revision='0026'
down_revision='0025'
branch_labels=None
depends_on=None

def upgrade():
    op.create_table('chat_settings',sa.Column('id',sa.Integer(),primary_key=True),sa.Column('enabled',sa.Boolean(),nullable=False),sa.Column('model',sa.String(100),nullable=False),sa.Column('instructions',sa.Text(),nullable=False),sa.Column('memory',sa.Text(),nullable=False),sa.Column('history_limit',sa.Integer(),nullable=False),sa.Column('encrypted_key',sa.Text(),nullable=True))
def downgrade():op.drop_table('chat_settings')
