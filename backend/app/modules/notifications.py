"""Private, durable in-app notifications; not an email delivery queue."""
import uuid
from datetime import datetime,timezone
from sqlalchemy import DateTime,ForeignKey,String,Text,Index
from sqlalchemy.orm import Mapped,mapped_column
from app.core.database import Base

class Notification(Base):
    __tablename__='notifications'
    __table_args__=(Index('ix_notifications_user_created','user_id','created_at'),)
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=lambda:str(uuid.uuid4()))
    user_id:Mapped[str]=mapped_column(ForeignKey('users.id',ondelete='CASCADE'),nullable=False,index=True)
    kind:Mapped[str]=mapped_column(String(50),nullable=False)
    message:Mapped[str]=mapped_column(Text,nullable=False)
    target:Mapped[str]=mapped_column(String(200),nullable=False,default='')
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),nullable=False,default=lambda:datetime.now(timezone.utc))
    read_at:Mapped[datetime|None]=mapped_column(DateTime(timezone=True),nullable=True)
