"""Bootcamp cohorts have immutable start time identities and independent terms."""
import uuid
from sqlalchemy import Boolean,DateTime,ForeignKey,Integer,String,UniqueConstraint
from sqlalchemy.orm import Mapped,mapped_column
from datetime import datetime
from app.core.database import Base

class Cohort(Base):
    __tablename__='bootcamp_cohorts'
    __table_args__=(UniqueConstraint('bootcamp_slug','starts_at',name='uq_cohort_start'),)
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=lambda:str(uuid.uuid4()))
    bootcamp_slug:Mapped[str]=mapped_column(ForeignKey('bootcamps.slug',ondelete='CASCADE'),nullable=False,index=True)
    starts_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),nullable=False)
    seats:Mapped[int]=mapped_column(Integer,nullable=False)
    price_cents:Mapped[int]=mapped_column(Integer,nullable=False)
    published:Mapped[bool]=mapped_column(Boolean,nullable=False,default=False)

from sqlalchemy import Text,JSON
class CohortContent(Base):
    __tablename__='cohort_content'
    cohort_id:Mapped[str]=mapped_column(ForeignKey('bootcamp_cohorts.id',ondelete='CASCADE'),primary_key=True)
    schedule:Mapped[str]=mapped_column(Text,nullable=False,default='')
    instructors:Mapped[str]=mapped_column(Text,nullable=False,default='')
    announcement:Mapped[str]=mapped_column(Text,nullable=False,default='')
    resources:Mapped[list]=mapped_column(JSON,nullable=False,default=list)
    updated_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),nullable=False)
