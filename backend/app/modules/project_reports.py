"""Learner reports against public showcase entries."""
import uuid
from datetime import datetime,timezone
from sqlalchemy import DateTime,ForeignKey,String,Text,Index
from sqlalchemy.orm import Mapped,mapped_column
from app.core.database import Base

class ProjectReport(Base):
    __tablename__='project_reports'
    __table_args__=(Index('ix_project_reports_status_created','status','created_at'),)
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=lambda:str(uuid.uuid4()))
    reporter_id:Mapped[str]=mapped_column(ForeignKey('users.id',ondelete='CASCADE'),index=True,nullable=False)
    project_slug:Mapped[str]=mapped_column(ForeignKey('projects.slug',ondelete='CASCADE'),index=True,nullable=False)
    reason:Mapped[str]=mapped_column(Text,nullable=False)
    status:Mapped[str]=mapped_column(String(20),nullable=False,default='open')
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),nullable=False,default=lambda:datetime.now(timezone.utc))
    resolved_at:Mapped[datetime|None]=mapped_column(DateTime(timezone=True),nullable=True)
