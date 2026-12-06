from sqlalchemy import select
from app.core.database import SessionLocal
from app.modules.admin import AdminAudit

def h(t):return {'Authorization':f'Bearer {t}'}

def test_team_management_publication_validation_and_audit(client,admin_token,student_token):
    url='/api/v1/admin/team'
    profile={'name':'Editorial test','role':'Test role','intro':'A sample biography for testing.','focus':'Quality checks','skills':['Testing'],'links':[{'label':'Website','href':'https://example.org/profile'}],'portrait':'https://example.org/portrait.jpg','order':1,'published':False,'placeholder':True}
    assert client.post(url,headers=h(student_token),json=profile).status_code==403
    for field,value in [('portrait','javascript:alert(1)'),('links',[{'label':'bad','href':'javascript:alert(1)'}]),('order',-1),('skills',[' '])]:
        assert client.post(url,headers=h(admin_token),json={**profile,field:value}).status_code==422
    created=client.post(url,headers=h(admin_token),json=profile);assert created.status_code==201
    uid=created.json()['data']['id']
    assert uid not in [m['id'] for m in client.get('/api/v1/team').json()['data']]
    assert client.patch(f'{url}/{uid}',headers=h(admin_token),json={'name':None}).status_code==422
    assert client.patch(f'{url}/{uid}',headers=h(admin_token),json={'published':True,'order':0}).status_code==200
    public=client.get('/api/v1/team').json()['data'];assert any(m['id']==uid and m['placeholder'] for m in public)
    assert client.patch(f'{url}/{uid}',headers=h(admin_token),json={'portrait':None}).status_code==200
    assert client.delete(f'{url}/{uid}',headers=h(admin_token)).status_code==200
    assert uid not in [m['id'] for m in client.get('/api/v1/team').json()['data']]
    with SessionLocal() as db:
        actions=list(db.scalars(select(AdminAudit.action).where(AdminAudit.target==uid)).all())
        assert 'team_created' in actions and 'team_updated' in actions and 'team_deleted' in actions

def test_audit_log_access_and_pagination(client,admin_token,student_token):
    from app.modules.users import User
    with SessionLocal() as db:
        admin=db.scalar(select(User).where(User.email=='admin@codezy.dev'))
        db.add_all([AdminAudit(actor_id=admin.id,action='test_action',target=f'test-{n}') for n in range(2)]); db.commit()
    url='/api/v1/admin/audit-log'
    assert client.get(url,headers=h(student_token)).status_code==403
    assert client.get(url).status_code==401
    result=client.get(url,headers=h(admin_token),params={'limit':1})
    assert result.status_code==200
    data=result.json();assert len(data['data'])==1 and data['pagination']['has_more']
    assert {'actor','action','target','created_at'} <= data['data'][0].keys()
    assert client.get(url,headers=h(admin_token),params={'limit':101}).status_code==422
