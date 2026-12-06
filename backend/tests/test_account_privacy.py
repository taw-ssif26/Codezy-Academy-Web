from sqlalchemy import select
from app.core.database import SessionLocal
from app.modules.users import User

def h(t):return {'Authorization':f'Bearer {t}'}

def test_export_and_confirmed_deletion(client,admin_token):
    email='delete-me@test.dev';password='testPassword123!'
    r=client.post('/api/v1/auth/register',json={'name':'Delete Test','email':email,'password':password})
    verification=r.json()['data']['development_verification_url'].split('#token=')[1]
    assert client.post('/api/v1/auth/verify-email',json={'token':verification}).status_code==200
    token=client.post('/api/v1/auth/login',json={'email':email,'password':password}).json()['data']['access_token']
    assert client.post('/api/v1/courses/python-foundations/enroll',headers=h(token)).status_code==200
    data=client.get('/api/v1/auth/export',headers=h(token)).json()['data']
    assert data['profile']['email']==email and 'python-foundations' in data['enrolled_course_slugs']
    assert 'password_hash' not in str(data)
    assert client.post('/api/v1/auth/delete-account',headers=h(token),json={'password':'wrong'}).status_code==401
    assert client.post('/api/v1/auth/delete-account',headers=h(admin_token),json={'password':'admin12345'}).status_code==403
    assert client.post('/api/v1/auth/delete-account',headers=h(token),json={'password':password}).status_code==200
    assert client.get('/api/v1/auth/me',headers=h(token)).status_code==401
    with SessionLocal() as db: assert db.scalar(select(User).where(User.email==email)) is None
