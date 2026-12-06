"""Atomic shared fixed-window throttles for sensitive authentication endpoints.

Keys are HMAC-pseudonymized. The peer address is used as received from the
ASGI server; untrusted forwarded headers are never parsed here. Deployments
must configure the trusted proxy chain or enforce IP throttles at the edge.
"""
import hashlib
import hmac
import time
from sqlalchemy import Column, Integer, String, delete
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from app.core.config import get_settings
from app.core.database import Base
from app.core.errors import ApiError

class AuthRateBucket(Base):
    __tablename__='auth_rate_buckets'
    key=Column(String(64),primary_key=True)
    window=Column(Integer,primary_key=True)
    count=Column(Integer,nullable=False)


def _increment(db, namespace: str, value: str, seconds: int, limit: int):
    settings=get_settings();now=int(time.time());window=now//seconds
    digest=hmac.new(settings.secret_key.encode(),f'{namespace}:{value}'.encode(),hashlib.sha256).hexdigest()
    dialect=db.get_bind().dialect.name
    if dialect not in ('sqlite','postgresql'):
        raise RuntimeError('Rate limiter requires PostgreSQL or SQLite')
    insert=pg_insert if dialect=='postgresql' else sqlite_insert
    statement=insert(AuthRateBucket).values(key=digest,window=window,count=1)
    statement=statement.on_conflict_do_update(index_elements=['key','window'],set_={'count':AuthRateBucket.count+1}).returning(AuthRateBucket.count)
    try:
        count=db.execute(statement).scalar_one()
        # All buckets use 60-second windows. Opportunistic cleanup limits retention.
        if secrets_cleanup(): db.execute(delete(AuthRateBucket).where(AuthRateBucket.window < window-2))
        db.commit()
    except Exception:
        db.rollback()
        raise ApiError(503,'rate_limit_unavailable','Security service unavailable. Please try again later.')
    if count>limit:
        raise ApiError(429,'rate_limited','Too many attempts. Please wait a minute and try again.')

def secrets_cleanup():
    import secrets
    return secrets.randbelow(100)==0

def limit_auth(request, db, action: str, identity: str | None = None):
    if not get_settings().auth_rate_limit_enabled: return
    # Conservative peer limits to protect the server from credential stuffing,
    # plus account-keyed limits to constrain distributed attacks on one account.
    peer = request.client.host if request.client else 'unknown'
    limits={'login':(120,10),'register':(30,5),'resend':(30,5),'verify':(60,20),'reset_request':(30,5),'reset_confirm':(60,20),'delete_account':(30,5),'admin_credentials':(30,5),'mfa_setup':(30,5),'mfa_confirm':(30,5),'mfa_replace':(30,5),'mfa_replace_confirm':(30,5),'event_registration':(60,20),'bootcamp_application':(30,5),'project_submission':(30,5),'media_upload':(30,10),'project_report':(30,5),'admin_mail':(20,10),'avatar_upload':(30,5)}
    ip_limit,account_limit=limits[action]
    _increment(db,action+':peer',peer,60,ip_limit)
    if identity is not None:
        _increment(db,action+':account',identity.strip().lower(),60,account_limit)
