"""Administrative email queue. Provider acceptance is not delivery."""
import uuid
from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base

def now(): return datetime.now(timezone.utc)
class AdminMailCampaign(Base):
    __tablename__='admin_mail_campaigns'
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=lambda:str(uuid.uuid4()))
    actor_id:Mapped[str]=mapped_column(ForeignKey('users.id'),nullable=False)
    subject:Mapped[str]=mapped_column(String(180),nullable=False)
    body:Mapped[str]=mapped_column(Text,nullable=False)
    audience:Mapped[str]=mapped_column(String(20),nullable=False)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),nullable=False,default=now)
class AdminMailDelivery(Base):
    __tablename__='admin_mail_deliveries'
    __table_args__=(Index('ix_admin_mail_delivery_status','status'),Index('ix_admin_mail_delivery_user','user_id'))
    campaign_id:Mapped[str]=mapped_column(ForeignKey('admin_mail_campaigns.id',ondelete='CASCADE'),primary_key=True)
    email:Mapped[str]=mapped_column(String(255),primary_key=True)
    user_id:Mapped[str|None]=mapped_column(ForeignKey('users.id',ondelete='CASCADE'),nullable=True)
    name:Mapped[str]=mapped_column(String(120),nullable=False)
    status:Mapped[str]=mapped_column(String(20),nullable=False,default='pending')
    attempted_at:Mapped[datetime|None]=mapped_column(DateTime(timezone=True),nullable=True)
    finished_at:Mapped[datetime|None]=mapped_column(DateTime(timezone=True),nullable=True)
