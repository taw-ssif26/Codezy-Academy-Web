"""Learner-owned showcase submissions and their published copy."""
import uuid
from datetime import datetime,timezone
from sqlalchemy import DateTime,ForeignKey,String,Text
from sqlalchemy.orm import Mapped,mapped_column
from app.core.database import Base

class ProjectSubmission(Base):
    __tablename__='project_submissions'
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=lambda:str(uuid.uuid4()))
    user_id:Mapped[str]=mapped_column(ForeignKey('users.id',ondelete='CASCADE'),nullable=False,index=True)
    title:Mapped[str]=mapped_column(String(200),nullable=False)
    summary:Mapped[str]=mapped_column(Text,nullable=False)
    authors:Mapped[str]=mapped_column(String(300),nullable=False)
    path:Mapped[str]=mapped_column(String(30),nullable=False)
    status:Mapped[str]=mapped_column(String(20),nullable=False,default='pending',index=True)
    reviewer_feedback:Mapped[str]=mapped_column(Text,nullable=False,default='')
    revision:Mapped[int]=mapped_column(nullable=False,default=1)
    project_slug:Mapped[str|None]=mapped_column(ForeignKey('projects.slug',ondelete='SET NULL'),nullable=True,unique=True)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),nullable=False,default=lambda:datetime.now(timezone.utc))
    updated_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),nullable=False,default=lambda:datetime.now(timezone.utc))
