"""Create cohorts and migrate the current displayed cohort without guessing historical terms."""
import uuid
from alembic import op
import sqlalchemy as sa
revision='0017'
down_revision='0016'
branch_labels=None
depends_on=None

def upgrade():
    op.create_table('bootcamp_cohorts',sa.Column('id',sa.String(36),primary_key=True),sa.Column('bootcamp_slug',sa.String(120),sa.ForeignKey('bootcamps.slug',ondelete='CASCADE'),nullable=False),sa.Column('starts_at',sa.DateTime(timezone=True),nullable=False),sa.Column('seats',sa.Integer(),nullable=False),sa.Column('price_cents',sa.Integer(),nullable=False),sa.Column('published',sa.Boolean(),nullable=False),sa.UniqueConstraint('bootcamp_slug','starts_at',name='uq_cohort_start'))
    op.create_index('ix_bootcamp_cohorts_bootcamp_slug','bootcamp_cohorts',['bootcamp_slug'])
    conn=op.get_bind();metadata=sa.MetaData()
    b=sa.Table('bootcamps',metadata,autoload_with=conn);c=sa.Table('bootcamp_cohorts',metadata,autoload_with=conn)
    rows=conn.execute(sa.select(b.c.slug,b.c.next_cohort,b.c.seats,b.c.price_cents,b.c.published)).all()
    if rows:conn.execute(c.insert(),[dict(id=str(uuid.uuid4()),bootcamp_slug=r.slug,starts_at=r.next_cohort,seats=r.seats,price_cents=r.price_cents,published=r.published) for r in rows])
def downgrade():
    op.drop_index('ix_bootcamp_cohorts_bootcamp_slug',table_name='bootcamp_cohorts');op.drop_table('bootcamp_cohorts')
