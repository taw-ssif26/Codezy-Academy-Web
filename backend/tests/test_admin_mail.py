import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timedelta,timezone
import httpx
from sqlalchemy import select
from app.core.database import SessionLocal
from app.modules.admin_mail import AdminMailDelivery
from app.modules.users import User
from app.services import admin_mail as worker

def auth(t):return {'Authorization':f'Bearer {t}'}
def payload(**kwargs):return {'request_id':str(uuid.uuid4()),'audience':'single','email':'outside@example.com','name':'Visitor','subject':'Hello {{name}}','body':'Hello {{name}}, your email is {{email}}.','confirmed':True,**kwargs}
def configure(monkeypatch):
    from app.core.config import get_settings
    s=get_settings();monkeypatch.setattr(s,'email_provider','brevo');monkeypatch.setattr(s,'email_api_key','test-key');monkeypatch.setattr(s,'email_from_address','staff@codezy.example')

def test_admin_mail_access_configuration_validation_and_idempotency(client,student_token,admin_token,monkeypatch):
    url='/api/v1/admin/mail/campaigns';body=payload()
    assert client.post(url,json=body).status_code==401
    assert client.post(url,json=body,headers=auth(student_token)).status_code==403
    assert client.post(url,json=body,headers=auth(admin_token)).status_code==503
    configure(monkeypatch)
    assert client.post(url,json={**body,'body':'Your password is {{password}}'},headers=auth(admin_token)).status_code==422
    assert client.post(url,json={**body,'confirmed':False},headers=auth(admin_token)).status_code==422
    result=client.post(url,json=body,headers=auth(admin_token));assert result.status_code==201 and result.json()['data']['queued']==1
    assert client.post(url,json=body,headers=auth(admin_token)).status_code==409
    assert client.get(url,headers=auth(student_token)).status_code==403
    result=client.get(url,headers=auth(admin_token));assert any(r['id']==body['request_id'] for r in result.json()['data'])
    assert client.get(f"{url}/{body['request_id']}/deliveries",headers=auth(admin_token)).json()['data'][0]['status']=='pending'

def test_worker_personalizes_once_and_records_acceptance(client,admin_token,monkeypatch):
    configure(monkeypatch);body=payload();sent=[]
    def fake(url,headers,json,timeout):sent.append(json);return httpx.Response(201)
    monkeypatch.setattr(worker.httpx,'post',fake)
    assert client.post('/api/v1/admin/mail/campaigns',json=body,headers=auth(admin_token)).status_code==201
    with ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(lambda _:worker.process_one(body['request_id'],'outside@example.com'),range(2)))
    assert len(sent)==1 and sent[0]['subject']=='Hello Visitor' and sent[0]['textContent']=='Hello Visitor, your email is outside@example.com.'
    with SessionLocal() as db: assert db.get(AdminMailDelivery,(body['request_id'],'outside@example.com')).status=='accepted'

def test_unknown_never_auto_retries_and_all_users_use_separate_messages(client,student_token,admin_token,monkeypatch):
    configure(monkeypatch)
    body=payload(audience='all_users',email=None,name='');r=client.post('/api/v1/admin/mail/campaigns',json=body,headers=auth(admin_token));assert r.status_code==201 and r.json()['data']['queued']>=2
    with SessionLocal() as db:
        user=db.scalar(select(User).where(User.email=='student@test.dev'));email=user.email;uid=user.id
        assert db.get(AdminMailDelivery,(body['request_id'],email)).user_id==uid
    calls=[]
    def failure(*a,**kw):calls.append(1);raise httpx.ReadTimeout('timeout')
    monkeypatch.setattr(worker.httpx,'post',failure)
    worker.process_one(body['request_id'],email);worker.process_one(body['request_id'],email)
    assert len(calls)==1
    with SessionLocal() as db: assert db.get(AdminMailDelivery,(body['request_id'],email)).status=='unknown'
    export=client.get('/api/v1/auth/export',headers=auth(student_token)).json()['data']['admin_email_records']
    assert any(e['status']=='unknown' for e in export)

def test_disabled_user_skipped_before_send(client,student_token,admin_token,monkeypatch):
    configure(monkeypatch);body=payload(email='student@test.dev')
    assert client.post('/api/v1/admin/mail/campaigns',json=body,headers=auth(admin_token)).status_code==201
    with SessionLocal() as db:
        user=db.scalar(select(User).where(User.email=='student@test.dev'));user.is_active=False;db.commit()
    monkeypatch.setattr(worker.httpx,'post',lambda *a,**k: (_ for _ in ()).throw(AssertionError('must not send')))
    worker.process_one(body['request_id'],'student@test.dev')
    with SessionLocal() as db:
        assert db.get(AdminMailDelivery,(body['request_id'],'student@test.dev')).status=='skipped'
        user=db.scalar(select(User).where(User.email=='student@test.dev'));user.is_active=True;db.commit()

def test_account_delete_removes_personal_delivery_record(client,admin_token,monkeypatch):
    email='mail-privacy@example.com';password='securePass123!'
    signup=client.post('/api/v1/auth/register',json={'name':'Mail Privacy','email':email,'password':password})
    code=signup.json()['data']['development_verification_url'].split('#token=')[1]
    assert client.post('/api/v1/auth/verify-email',json={'token':code}).status_code==200
    token=client.post('/api/v1/auth/login',json={'email':email,'password':password}).json()['data']['access_token']
    configure(monkeypatch)
    body=payload(email=email);assert client.post('/api/v1/admin/mail/campaigns',json=body,headers=auth(admin_token)).status_code==201
    assert any(r['status']=='pending' for r in client.get('/api/v1/auth/export',headers=auth(token)).json()['data']['admin_email_records'])
    assert client.post('/api/v1/auth/delete-account',headers=auth(token),json={'password':password}).status_code==200
    with SessionLocal() as db: assert db.get(AdminMailDelivery,(body['request_id'],email)) is None
