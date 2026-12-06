from datetime import datetime,timedelta,timezone
from sqlalchemy import select
from app.core.database import SessionLocal
from app.modules.users import PasswordReset

def h(t):return {'Authorization':f'Bearer {t}'}

def test_password_reset_is_single_use_and_revokes_all_sessions(client):
    email='reset-test@test.dev';old='oldPassword123!';new='newPassword456!'
    r=client.post('/api/v1/auth/register',json={'name':'Reset Test','email':email,'password':old})
    token=r.json()['data']['development_verification_url'].split('#token=')[1]
    assert client.post('/api/v1/auth/verify-email',json={'token':token}).status_code==200
    def login(p):return client.post('/api/v1/auth/login',json={'email':email,'password':p})
    first=login(old).json()['data']['access_token'];second=login(old).json()['data']['access_token']
    r=client.post('/api/v1/auth/request-password-reset',json={'email':email})
    assert r.status_code==202
    reset=r.json()['data']['development_reset_url'].split('#token=')[1]
    assert client.post('/api/v1/auth/reset-password',json={'token':reset,'password':new}).status_code==200
    assert client.post('/api/v1/auth/reset-password',json={'token':reset,'password':new}).status_code==400
    assert client.get('/api/v1/auth/me',headers=h(first)).status_code==401
    assert client.get('/api/v1/auth/me',headers=h(second)).status_code==401
    assert login(old).status_code==401 and login(new).status_code==200

def test_reset_unknown_user_is_generic_and_expired_link_fails(client):
    assert client.post('/api/v1/auth/request-password-reset',json={'email':'missing-reset@test.dev'}).json()['data']=={'message':'If an eligible account exists, check your inbox for a reset link.'}
    r=client.post('/api/v1/auth/request-password-reset',json={'email':'reset-test@test.dev'})
    token=r.json()['data']['development_reset_url'].split('#token=')[1]
    import hashlib
    with SessionLocal() as db:
        row=db.get(PasswordReset,hashlib.sha256(token.encode()).hexdigest());row.expires_at=datetime.now(timezone.utc)-timedelta(seconds=1);db.commit()
    assert client.post('/api/v1/auth/reset-password',json={'token':token,'password':'newPassword456!'}).status_code==400
