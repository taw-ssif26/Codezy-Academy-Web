"""Metadata only: binary content lives in a private object store."""
import uuid
from datetime import datetime,timezone
from sqlalchemy import DateTime,Integer,String
from sqlalchemy.orm import Mapped,mapped_column
from app.core.database import Base

class MediaAsset(Base):
    __tablename__='media_assets'
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=lambda:str(uuid.uuid4()))
    object_key:Mapped[str]=mapped_column(String(100),nullable=False,unique=True)
    label:Mapped[str]=mapped_column(String(160),nullable=False)
    content_type:Mapped[str]=mapped_column(String(30),nullable=False)
    width:Mapped[int]=mapped_column(Integer,nullable=False)
    height:Mapped[int]=mapped_column(Integer,nullable=False)
    size_bytes:Mapped[int]=mapped_column(Integer,nullable=False)
    state:Mapped[str]=mapped_column(String(20),nullable=False,default='pending',index=True)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),nullable=False,default=lambda:datetime.now(timezone.utc))
