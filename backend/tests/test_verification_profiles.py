from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from sqlalchemy import select
from app.core.database import SessionLocal
from app.modules.users import EmailVerification, User
from app.core.config import get_settings


def make_account(client, email):
    res = client.post('/api/v1/auth/register', json={'name':'Learner One','email':email,'password':'securepass123','role':'admin','location':'Dhaka'})
    assert res.status_code == 202, res.text
    return res.json()['data']['development_verification_url'].split('#token=',1)[1]


def test_verification_blocks_login_and_is_single_use(client):
    token=make_account(client,'verify-one@test.dev')
    login={'email':'verify-one@test.dev','password':'securepass123'}
    assert client.post('/api/v1/auth/login',json=login).status_code == 403
    assert client.post('/api/v1/auth/verify-email',json={'token':token}).status_code == 200
    assert client.post('/api/v1/auth/verify-email',json={'token':token}).status_code == 400
    response=client.post('/api/v1/auth/login',json=login)
    assert response.status_code == 200
    assert response.json()['data']['user']['role']=='student'


def test_expired_and_replaced_tokens_rejected(client):
    token=make_account(client,'verify-expired@test.dev')
    with SessionLocal() as db:
        user=db.scalar(select(User).where(User.email=='verify-expired@test.dev'))
        row=db.scalar(select(EmailVerification).where(EmailVerification.user_id==user.id))
        row.expires_at=datetime.now(timezone.utc)-timedelta(seconds=1);db.commit()
    assert client.post('/api/v1/auth/verify-email',json={'token':token}).status_code == 400
    new=client.post('/api/v1/auth/resend-verification',json={'email':'verify-expired@test.dev'}).json()['data']['development_verification_url'].split('#token=',1)[1]
    assert client.post('/api/v1/auth/verify-email',json={'token':new}).status_code==200
    assert client.post('/api/v1/auth/resend-verification',json={'email':'does-not-exist@test.dev'}).status_code==200


def test_profile_is_self_only_and_validated(client,student_token):
    assert client.patch('/api/v1/auth/me',json={'name':'Other'}).status_code==401
    headers={'Authorization':f'Bearer {student_token}'}
    res=client.patch('/api/v1/auth/me',headers=headers,json={'name':'Learner','bio':'I build robots','location':'Dhaka','interests':'Robotics','role':'admin'})
    assert res.status_code==200
    assert res.json()['data']['role']=='student'
    assert client.get('/api/v1/auth/me',headers=headers).json()['data']['bio']=='I build robots'
    assert client.patch('/api/v1/auth/me',headers=headers,json={'name':'  '}).status_code==422
    assert client.get('/api/v1/auth/me/another-user',headers=headers).status_code==404


def test_brevo_adapter_uses_server_side_configuration():
    from app.core.email import send_verification
    settings=get_settings(); old=(settings.email_provider,settings.email_api_key)
    settings.email_provider='brevo';settings.email_api_key='test-key'
    try:
        with patch('app.core.email.httpx.post') as post:
            assert send_verification('person@test.dev','Person','https://example.com/verify#token=abc') is True
            assert post.call_args.kwargs['headers']['api-key']=='test-key'
            assert post.call_args.kwargs['json']['to'][0]['email']=='person@test.dev'
    finally: settings.email_provider,settings.email_api_key=old


def test_profile_updates_cannot_target_another_user(client, student_token):
    verification=make_account(client,'second-learner@test.dev')
    assert client.post('/api/v1/auth/verify-email',json={'token':verification}).status_code==200
    login=client.post('/api/v1/auth/login',json={'email':'second-learner@test.dev','password':'securepass123'})
    second_token=login.json()['data']['access_token']
    student_headers={'Authorization':f'Bearer {student_token}'}
    second_headers={'Authorization':f'Bearer {second_token}'}
    student_before=client.get('/api/v1/auth/me',headers=student_headers).json()['data']
    changed=client.patch('/api/v1/auth/me',headers=second_headers,json={
        'id':student_before['id'],'name':'Second Learner','bio':'Second only',
        'location':'','interests':'','role':'admin'})
    assert changed.status_code==200
    assert changed.json()['data']['id']!=student_before['id']
    assert changed.json()['data']['role']=='student'
    assert client.get('/api/v1/auth/me',headers=student_headers).json()['data']==student_before
