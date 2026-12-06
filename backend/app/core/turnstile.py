"""Cloudflare Turnstile verification; never trust a widget without Siteverify."""
import hashlib
import secrets
from datetime import datetime,timedelta,timezone
import httpx
from sqlalchemy import DateTime,String,delete
from sqlalchemy.orm import Mapped,mapped_column,Session
from sqlalchemy.exc import IntegrityError
from app.core.database import Base
from app.core.config import get_settings
from app.core.errors import ApiError

class UsedTurnstileToken(Base):
    __tablename__='used_turnstile_tokens'
    digest:Mapped[str]=mapped_column(String(64),primary_key=True)
    expires_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),nullable=False,index=True)

def verify_turnstile(db:Session,token:str|None,action:str)->None:
    settings=get_settings()
    if not settings.turnstile_enabled:return
    if not token or len(token)>2048:raise ApiError(400,'challenge_required','Complete the security check and try again.')
    digest=hashlib.sha256(token.encode('utf-8')).hexdigest()
    db.add(UsedTurnstileToken(digest=digest,expires_at=datetime.now(timezone.utc)+timedelta(minutes=10)))
    try:
        if secrets.randbelow(100)==0: db.execute(delete(UsedTurnstileToken).where(UsedTurnstileToken.expires_at<datetime.now(timezone.utc)))
        db.commit()
    except IntegrityError:
        db.rollback();raise ApiError(400,'challenge_expired','The security check has expired or was already used. Please try again.')
    try:
        response=httpx.post('https://challenges.cloudflare.com/turnstile/v0/siteverify',data={'secret':settings.turnstile_secret_key,'response':token},timeout=5.0)
        response.raise_for_status();result=response.json()
    except (httpx.HTTPError,ValueError):
        raise ApiError(503,'challenge_unavailable','Security verification is unavailable. Please try again.')
    allowed={host.strip().lower() for host in settings.turnstile_allowed_hostnames.split(',') if host.strip()}
    if not isinstance(result,dict) or result.get('success') is not True or result.get('action')!=action or str(result.get('hostname','')).lower() not in allowed:
        raise ApiError(400,'challenge_failed','Security verification failed. Please try again.')
