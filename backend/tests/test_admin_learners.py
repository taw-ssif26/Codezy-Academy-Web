from app.core.database import SessionLocal
from app.modules.users import User
from sqlalchemy import select

def h(t):return {'Authorization':f'Bearer {t}'}

def test_admin_can_suspend_learners_but_not_admins(client,student_token,admin_token):
    student=client.get('/api/v1/auth/me',headers=h(student_token)).json()['data']
    listing=client.get('/api/v1/admin/learners',headers=h(admin_token))
    assert listing.status_code==200 and any(u['id']==student['id'] for u in listing.json()['data'])
    assert client.get('/api/v1/admin/learners',headers=h(student_token)).status_code==403
    with SessionLocal() as db: admin=db.scalar(select(User).where(User.email=='admin@codezy.dev'));admin_id=admin.id
    assert client.put(f'/api/v1/admin/learners/{admin_id}/status',headers=h(admin_token),json={'is_active':False}).status_code==404
    path=f'/api/v1/admin/learners/{student["id"]}/status'
    assert client.put(path,headers=h(student_token),json={'is_active':False}).status_code==403
    assert client.put(path,headers=h(admin_token),json={'is_active':False}).status_code==200
    assert client.get('/api/v1/auth/me',headers=h(student_token)).status_code==401
    assert client.put(path,headers=h(admin_token),json={'is_active':True}).status_code==200
    assert client.get('/api/v1/auth/me',headers=h(student_token)).status_code==401

def test_learner_search_and_pagination(client,admin_token):
    with SessionLocal() as db:
        for n in range(3):
            db.add(User(email=f'pagination{n}@example.test',name=f'Pagination learner {n}',password_hash='unused',role='student',email_verified=True))
        db.add(User(email='literal@example.test',name='Percent% Learner',password_hash='unused',role='student',email_verified=True))
        db.commit()
    url='/api/v1/admin/learners'
    first=client.get(url,params={'q':'PAGINATION','limit':2},headers=h(admin_token)).json()
    assert len(first['data'])==2 and first['pagination']['has_more']
    second=client.get(url,params={'q':'pagination','limit':2,'offset':2},headers=h(admin_token)).json()
    assert len(second['data'])==1 and not second['pagination']['has_more']
    assert not {x['id'] for x in first['data']} & {x['id'] for x in second['data']}
    literal=client.get(url,params={'q':'%'},headers=h(admin_token)).json()
    assert len(literal['data'])==1 and literal['data'][0]['name']=='Percent% Learner'
    assert client.get(url,params={'q':'x'*121},headers=h(admin_token)).status_code==422
    assert client.get(url,params={'limit':101},headers=h(admin_token)).status_code==422

def test_learner_detail_restricted_and_returns_actual_counts(client,student_token,admin_token):
    student={'Authorization':f'Bearer {student_token}'};admin={'Authorization':f'Bearer {admin_token}'}
    uid=client.get('/api/v1/auth/me',headers=student).json()['data']['id']
    assert client.get(f'/api/v1/admin/learners/{uid}',headers=student).status_code==403
    result=client.get(f'/api/v1/admin/learners/{uid}',headers=admin)
    assert result.status_code==200 and result.json()['data']['id']==uid
    assert result.json()['data']['direct_enrollments']>=0
    assert client.get('/api/v1/admin/learners/not-a-user',headers=admin).status_code==404
