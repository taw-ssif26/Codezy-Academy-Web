"""Switch assistant provider; old provider credentials must never be sent to xAI."""
from alembic import op
import sqlalchemy as sa
revision='0027'
down_revision='0026'
branch_labels=None
depends_on=None

def upgrade():
    op.execute(sa.text("UPDATE chat_settings SET enabled = :disabled, encrypted_key = NULL, model = :model" ).bindparams(disabled=False,model='grok-4.7'))
def downgrade():
    op.execute(sa.text("UPDATE chat_settings SET enabled = :disabled, encrypted_key = NULL, model = :model" ).bindparams(disabled=False,model='gpt-4o-mini'))
