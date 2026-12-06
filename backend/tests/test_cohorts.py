from datetime import datetime,timedelta,timezone
from concurrent.futures import ThreadPoolExecutor
from app.core.database import SessionLocal
from app.modules.catalog import Bootcamp

def h(t):return {'Authorization':f'Bearer {t}'}

def test_cohort_management_independent_terms_and_admission(client,student_token,admin_token):
    slug='separate-cohorts-test';first=datetime.now(timezone.utc)+timedelta(days=40);second=first+timedelta(days=50)
    body={'slug':slug,'title':'Cohort management','summary':'Multiple cohort management test.','next_cohort':first.isoformat(),'seats':2,'price_cents':0,'duration_weeks':3,'published':True}
    assert client.post('/api/v1/admin/catalog/bootcamps',json=body,headers=h(admin_token)).status_code==201
    base=f'/api/v1/admin/catalog/bootcamps/{slug}/cohorts'
    assert client.get(base,headers=h(student_token)).status_code==403
    current=client.get(base,headers=h(admin_token)).json()['data'][0];assert current['current'] and current['published']
    created=client.post(base,headers=h(admin_token),json={'starts_at':second.isoformat(),'seats':1,'price_cents':0,'published':True});assert created.status_code==201,created.text
    new=created.json()['data'];assert not new['current']
    assert client.post(base,headers=h(admin_token),json={'starts_at':second.isoformat(),'seats':1,'price_cents':0,'published':True}).status_code==409
    path=f'/api/v1/bootcamps/{slug}/application';payload={'motivation':'I want to learn useful engineering skills.'}
    first_app=client.post(path,headers=h(student_token),json=payload).json()['data']['id']
    assert client.post(base+'/'+new['id']+'/activate',headers=h(admin_token),json={}).status_code==200
    second_app=client.post(path,headers=h(student_token),json=payload).json()['data']['id'];assert first_app!=second_app
    review=f'/api/v1/admin/catalog/bootcamps/{slug}/applications'
    # First cohort remains independently admissible even though it is not current.
    assert client.put(f'{review}/{first_app}',headers=h(admin_token),json={'status':'admitted'}).status_code==200
    assert client.put(f'{review}/{second_app}',headers=h(admin_token),json={'status':'admitted'}).status_code==200
    assert client.put(base+'/'+current['id'],headers=h(admin_token),json={'seats':0,'price_cents':0,'published':True}).status_code==409
    assert client.put(base+'/'+new['id'],headers=h(admin_token),json={'seats':1,'price_cents':100,'published':True}).status_code==409
    assert client.put(base+'/'+new['id'],headers=h(admin_token),json={'seats':1,'price_cents':0,'published':False}).status_code==200
    assert client.post(base+'/'+new['id']+'/activate',headers=h(admin_token),json={}).status_code==409
    other=client.post(path,headers=h(student_token),json=payload);assert other.status_code==409 and other.json()['error']['code']=='applications_closed'
    rows=client.get(base,headers=h(admin_token)).json()['data'];assert all(r['admitted']==1 for r in rows)
    assert client.delete(f'/api/v1/me/bootcamp-applications/{first_app}',headers=h(student_token)).status_code==200
    assert client.get(base,headers=h(admin_token)).json()['data'][1]['admitted']==0

def test_cross_bootcamp_cohort_and_historical_unknown_terms(client,admin_token):
    start=datetime.now(timezone.utc)+timedelta(days=120)
    for slug in ['cohort-cross-a','cohort-cross-b']:
        r=client.post('/api/v1/admin/catalog/bootcamps',headers=h(admin_token),json={'slug':slug,'title':'Cross test','summary':'Cross bootcamp cohort test.','next_cohort':start.isoformat(),'seats':1,'price_cents':0,'duration_weeks':2,'published':True});assert r.status_code==201
    cid=client.get('/api/v1/admin/catalog/bootcamps/cohort-cross-a/cohorts',headers=h(admin_token)).json()['data'][0]['id']
    assert client.post(f'/api/v1/admin/catalog/bootcamps/cohort-cross-b/cohorts/{cid}/activate',headers=h(admin_token),json={}).status_code==404

def test_concurrent_admission_against_cohort_capacity_change(client,admin_token):
    import uuid
    from app.core.security import hash_password
    from app.modules.users import User
    from app.modules.learning import BootcampApplication
    slug='cohort-capacity-race';start=datetime.now(timezone.utc)+timedelta(days=180)
    body={'slug':slug,'title':'Capacity race','summary':'Cohort capacity race test.','next_cohort':start.isoformat(),'seats':1,'price_cents':0,'duration_weeks':2,'published':True}
    assert client.post('/api/v1/admin/catalog/bootcamps',headers=h(admin_token),json=body).status_code==201
    base=f'/api/v1/admin/catalog/bootcamps/{slug}/cohorts';cid=client.get(base,headers=h(admin_token)).json()['data'][0]['id']
    with SessionLocal() as db:
        u=User(email=f'{uuid.uuid4()}@test.dev',name='Capacity test',role='student',email_verified=True,password_hash=hash_password('testPassword123!'));db.add(u);db.flush()
        app=BootcampApplication(user_id=u.id,bootcamp_slug=slug,cohort_at=start,motivation='I want to learn practical coding skills.',status='submitted');db.add(app);db.commit();aid=app.id
    def admit():return client.put(f'/api/v1/admin/catalog/bootcamps/{slug}/applications/{aid}',headers=h(admin_token),json={'status':'admitted'}).status_code
    def shrink():return client.put(f'{base}/{cid}',headers=h(admin_token),json={'seats':0,'price_cents':0,'published':True}).status_code
    with ThreadPoolExecutor(max_workers=2) as pool:
        a=pool.submit(admit);b=pool.submit(shrink);out=(a.result(),b.result())
    assert sorted(out)==[200,409]
    row=client.get(base,headers=h(admin_token)).json()['data'][0];assert row['admitted']<=row['seats']
