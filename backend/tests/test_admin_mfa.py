import uuid
from datetime import datetime,timedelta,timezone
import pyotp
from sqlalchemy import select
from app.core.database import SessionLocal
from app.core.security import hash_password
from app.modules.users import User,AdminMFA,MFARecoveryCode

def h(token):return {'Authorization':f'Bearer {token}'}

def test_admin_mfa_bootstrap_login_replay_and_recovery(client):
    email='mfa-admin@test.dev';password='MfaTest123!'
    with SessionLocal() as db:
        db.add(User(id=str(uuid.uuid4()),email=email,name='Test MFA Admin',role='admin',email_verified=True,is_active=True,password_hash=hash_password(password)));db.commit()
    def login(code=None):return client.post('/api/v1/auth/login',json={'email':email,'password':password,'mfa_code':code})
    before=login().json()['data']['access_token']
    assert client.get('/api/v1/admin/overview',headers=h(before)).status_code==403
    assert client.post('/api/v1/auth/mfa/setup',headers=h(before),json={'password':'wrong'}).status_code==401
    setup=client.post('/api/v1/auth/mfa/setup',headers=h(before),json={'password':password})
    assert setup.status_code==200
    secret=setup.json()['data']['secret']
    with SessionLocal() as db:
        user=db.scalar(select(User).where(User.email==email));factor=db.get(AdminMFA,user.id)
        assert secret not in factor.secret_cipher and not factor.enabled
    assert client.post('/api/v1/auth/mfa/confirm',headers=h(before),json={'code':'abcdef'}).status_code==422
    totp=pyotp.TOTP(secret).now()
    result=client.post('/api/v1/auth/mfa/confirm',headers=h(before),json={'code':totp})
    assert result.status_code==200,result.text
    recovery=result.json()['data']['recovery_codes'];assert len(recovery)==10 and len(set(recovery))==10
    assert client.get('/api/v1/auth/me',headers=h(before)).status_code==401
    assert login().status_code==403
    assert login('000000' if totp!='000000' else '000001').status_code==401
    assert login(totp).status_code==401 # setup code cannot be replayed
    authenticated=login(recovery[0]);assert authenticated.status_code==200
    token=authenticated.json()['data']['access_token']
    assert client.get('/api/v1/admin/overview',headers=h(token)).status_code==200
    assert login(recovery[0]).status_code==401 # single-use recovery
    assert client.post('/api/v1/auth/mfa/setup',headers=h(token),json={'password':password}).status_code==409
    with SessionLocal() as db:
        user=db.scalar(select(User).where(User.email==email));rows=db.scalars(select(MFARecoveryCode).where(MFARecoveryCode.user_id==user.id)).all()
        assert len(rows)==9 and all(recovery[1] not in x.code_hash for x in rows)

def test_mfa_setup_rejects_students_and_missing_key(client,student_token,monkeypatch):
    from app.core.config import get_settings
    assert client.post('/api/v1/auth/mfa/setup',headers=h(student_token),json={'password':'password123'}).status_code==403
    monkeypatch.setattr(get_settings(),'mfa_encryption_key','')
    with SessionLocal() as db:
        db.add(User(email='no-key-mfa@test.dev',name='No Key Admin',role='admin',email_verified=True,password_hash=hash_password('password123')));db.commit()
    t=client.post('/api/v1/auth/login',json={'email':'no-key-mfa@test.dev','password':'password123'}).json()['data']['access_token']
    assert client.post('/api/v1/auth/mfa/setup',headers=h(t),json={'password':'password123'}).status_code==503

def test_admin_factor_replacement_keeps_old_factor_until_confirm(client):
    email='replace-admin@test.dev';password='MfaTest123!'
    with SessionLocal() as db:
        db.add(User(id=str(uuid.uuid4()),email=email,name='Replace Admin',role='admin',email_verified=True,is_active=True,password_hash=hash_password(password)));db.commit()
    def login(code=None):return client.post('/api/v1/auth/login',json={'email':email,'password':password,'mfa_code':code})
    t=login().json()['data']['access_token']
    secret=client.post('/api/v1/auth/mfa/setup',headers=h(t),json={'password':password}).json()['data']['secret']
    codes=client.post('/api/v1/auth/mfa/confirm',headers=h(t),json={'code':pyotp.TOTP(secret).now()}).json()['data']['recovery_codes']
    a=login(codes[0]).json()['data']['access_token']; b=login(codes[1]).json()['data']['access_token']
    start='/api/v1/auth/mfa/replace-start';confirm='/api/v1/auth/mfa/replace-confirm'
    assert client.post(start,headers=h(a),json={'password':'wrong','code':codes[2]}).status_code==401
    assert client.post(start,headers=h(a),json={'password':password,'code':'bad'}).status_code==401
    result=client.post(start,headers=h(a),json={'password':password,'code':codes[2]});assert result.status_code==200
    new=result.json()['data']['secret']; assert new!=secret
    assert client.get('/api/v1/admin/overview',headers=h(a)).status_code==200
    assert client.post(confirm,headers=h(b),json={'code':pyotp.TOTP(new).now()}).status_code==409
    invalid='000000' if pyotp.TOTP(new).now()!='000000' else '000001'
    assert client.post(confirm,headers=h(a),json={'code':invalid}).status_code==400
    assert client.get('/api/v1/admin/overview',headers=h(a)).status_code==200
    result=client.post(confirm,headers=h(a),json={'code':pyotp.TOTP(new).now()});assert result.status_code==200
    new_codes=result.json()['data']['recovery_codes'];assert len(new_codes)==10
    assert client.get('/api/v1/auth/me',headers=h(a)).status_code==401
    assert client.get('/api/v1/auth/me',headers=h(b)).status_code==401
    assert login(codes[3]).status_code==401
    assert login(pyotp.TOTP(new).now()).status_code==401
    assert login(new_codes[0]).status_code==200
