from unittest.mock import patch
from sqlalchemy import delete,select
from app.core.config import get_settings, Settings
from app.core.database import SessionLocal
from app.core.rate_limit import AuthRateBucket
from app.core.security import hash_password,verify_password
import pytest

def test_bcrypt_rejects_truncated_password():
    password='a'*72
    digest=hash_password(password)
    assert verify_password(password,digest)
    assert not verify_password(password+'attacker-extra',digest)

def test_validation_error_never_reflects_password(client):
    password='secret_marker_12345'
    result=client.post('/api/v1/auth/register',json={'email':'bad','name':'X','password':password})
    assert result.status_code==422 and password not in result.text
    assert result.headers['cache-control']=='no-store'

def test_auth_limits_and_ignores_spoofed_forwarded_ips(client,monkeypatch):
    settings=get_settings();monkeypatch.setattr(settings,'auth_rate_limit_enabled',True)
    with SessionLocal() as db:db.execute(delete(AuthRateBucket));db.commit()
    with patch('app.api.auth.verify_password',return_value=False):
        for i in range(10):
            r=client.post('/api/v1/auth/login',headers={'X-Forwarded-For':f'203.0.113.{i}'},json={'email':'limiter@example.com','password':'not-the-password'})
            assert r.status_code==401
        r=client.post('/api/v1/auth/login',headers={'X-Forwarded-For':'198.51.100.7'},json={'email':'limiter@example.com','password':'not-the-password'})
        assert r.status_code==429
        r=client.post('/api/v1/auth/login',json={'email':'other@example.com','password':'not-the-password'})
        assert r.status_code==401
    with SessionLocal() as db:
        keys=list(db.scalars(select(AuthRateBucket.key)))
        assert keys and all('limiter@example.com' not in k and len(k)==64 for k in keys)

def test_production_does_not_allow_disabled_auth_throttling():
    config=Settings(environment='production',auth_rate_limit_enabled=False)
    with pytest.raises(RuntimeError,match='rate limiting'):config.validate_for_startup()
