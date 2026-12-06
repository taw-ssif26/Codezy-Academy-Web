from datetime import datetime,timedelta,timezone
from sqlalchemy import select
from app.core.database import SessionLocal
from app.modules.catalog import Bootcamp
from app.modules.learning import BootcampApplication
from app.modules.admin import AdminAudit

def h(t):return {'Authorization':f'Bearer {t}'}

def test_bootcamp_application_review_privacy_and_deletion(client,student_token,admin_token):
    slug='application-test-bootcamp';start=datetime.now(timezone.utc)+timedelta(days=30)
    with SessionLocal() as db:
        db.add(Bootcamp(slug=slug,title='Application test',summary='A test bootcamp application.',next_cohort=start,duration_weeks=4,price_cents=20000,seats=2,published=True));db.commit()
    email='bootcamp-delete@test.dev';password='testPassword123!'
    signup=client.post('/api/v1/auth/register',json={'name':'Application Test','email':email,'password':password})
    verify=signup.json()['data']['development_verification_url'].split('#token=')[1]
    assert client.post('/api/v1/auth/verify-email',json={'token':verify}).status_code==200
    token=client.post('/api/v1/auth/login',json={'email':email,'password':password}).json()['data']['access_token']
    path=f'/api/v1/bootcamps/{slug}/application';body={'motivation':'I want to build useful community projects.'}
    assert client.post(path,json=body).status_code==401
    assert client.post(path,headers=h(token),json={'motivation':'short'}).status_code==422
    created=client.post(path,headers=h(token),json=body);assert created.status_code==201,created.text
    application=created.json()['data'];aid=application['id'];assert application['status']=='submitted'
    assert client.post(path,headers=h(token),json=body).status_code==409
    assert client.get(path,headers=h(student_token)).json()['data'] is None
    admin_path=f'/api/v1/admin/catalog/bootcamps/{slug}/applications'
    assert client.get(admin_path,headers=h(student_token)).status_code==403
    data=client.get(admin_path,headers=h(admin_token)).json()['data'];assert data[0]['email']==email
    review=f'{admin_path}/{aid}'
    assert client.put(review,headers=h(student_token),json={'status':'shortlisted'}).status_code==403
    assert client.put(review,headers=h(admin_token),json={'status':'accepted'}).status_code==422
    assert client.put(review,headers=h(admin_token),json={'status':'shortlisted'}).status_code==200
    assert client.get(path,headers=h(token)).json()['data']['status']=='shortlisted'
    assert client.delete(path,headers=h(token)).json()['data']['status']=='withdrawn'
    assert client.put(review,headers=h(admin_token),json={'status':'declined'}).status_code==409
    assert client.post(path,headers=h(token),json=body).json()['data']['status']=='submitted'
    assert client.get('/api/v1/auth/export',headers=h(token)).json()['data']['bootcamp_applications'][0]['id']==aid
    with SessionLocal() as db:
        camp=db.get(Bootcamp,slug);camp.next_cohort=start+timedelta(days=60);db.commit()
    assert client.get(path,headers=h(token)).json()['data'] is None
    assert client.post(path,headers=h(token),json=body).status_code==201
    assert len(client.get(admin_path,headers=h(admin_token)).json()['data'])==2
    history=client.get('/api/v1/me/bootcamp-applications',headers=h(token)).json()['data'];assert len(history)==2
    assert client.delete(f'/api/v1/me/bootcamp-applications/{aid}',headers=h(student_token)).status_code==404
    assert client.delete(f'/api/v1/me/bootcamp-applications/{aid}',headers=h(token)).json()['data']['status']=='withdrawn'
    assert client.post('/api/v1/auth/delete-account',headers=h(token),json={'password':password}).status_code==200
    with SessionLocal() as db:
        assert not db.scalars(select(BootcampApplication).where(BootcampApplication.bootcamp_slug==slug)).all()
        assert db.scalar(select(AdminAudit).where(AdminAudit.target==aid,AdminAudit.action=='bootcamp_application_shortlisted'))

def test_free_admission_capacity_paid_guard_and_cohort_integrity(client,student_token,admin_token):
    from app.core.security import hash_password,create_access_token
    from app.modules.users import User,AuthSession
    import uuid
    slug='admission-test';start=datetime.now(timezone.utc)+timedelta(days=60)
    with SessionLocal() as db:
        db.add(Bootcamp(slug=slug,title='Free cohort',summary='A cohort admission test.',next_cohort=start,duration_weeks=3,price_cents=0,seats=1,published=True))
        u=User(email='admission-other@test.dev',name='Second applicant',role='student',email_verified=True,password_hash=hash_password('testPassword123!'));db.add(u);db.flush()
        session=str(uuid.uuid4());db.add(AuthSession(id=session,user_id=u.id,expires_at=datetime.now(timezone.utc)+timedelta(hours=1)));db.commit()
        other=create_access_token(u.id,'student',session)
    path=f'/api/v1/bootcamps/{slug}/application';body={'motivation':'I would like to learn to build real things.'}
    a=client.post(path,headers=h(student_token),json=body).json()['data']['id']
    b=client.post(path,headers=h(other),json=body).json()['data']['id']
    reviews=f'/api/v1/admin/catalog/bootcamps/{slug}/applications'
    assert client.put(f'{reviews}/{a}',headers=h(admin_token),json={'status':'admitted'}).status_code==200
    assert client.put(f'{reviews}/{b}',headers=h(admin_token),json={'status':'admitted'}).status_code==409
    assert client.get(path,headers=h(student_token)).json()['data']['status']=='admitted'
    camp={'title':'Free cohort','summary':'A cohort admission test.','published':True,'next_cohort':start.isoformat(),'duration_weeks':3,'price_cents':0,'seats':0}
    assert client.put(f'/api/v1/admin/catalog/bootcamps/{slug}',headers=h(admin_token),json=camp).status_code==409
    assert client.put(f'/api/v1/admin/catalog/bootcamps/{slug}',headers=h(admin_token),json={**camp,'seats':1,'price_cents':10000}).status_code==409
    assert client.delete(path,headers=h(student_token)).status_code==200
    assert client.put(f'{reviews}/{b}',headers=h(admin_token),json={'status':'admitted'}).status_code==200
    assert client.put(f'{reviews}/{b}',headers=h(admin_token),json={'status':'admitted'}).status_code==200
    assert client.put(f'{reviews}/{b}',headers=h(admin_token),json={'status':'declined'}).status_code==200
    assert client.put(f'/api/v1/admin/catalog/bootcamps/{slug}',headers=h(admin_token),json={**camp,'seats':1,'price_cents':10000}).status_code==200
    assert client.put(f'{reviews}/{b}',headers=h(admin_token),json={'status':'submitted'}).status_code==200
    refused=client.put(f'{reviews}/{b}',headers=h(admin_token),json={'status':'admitted'})
    assert refused.status_code==409 and refused.json()['error']['code']=='payment_unavailable'

def test_concurrent_free_admissions_do_not_oversubscribe(client,admin_token):
    from concurrent.futures import ThreadPoolExecutor
    from app.core.security import hash_password
    from app.modules.users import User
    slug='concurrent-admission-test';start=datetime.now(timezone.utc)+timedelta(days=90)
    with SessionLocal() as db:
        db.add(Bootcamp(slug=slug,title='Concurrent test',summary='Concurrent admission test.',next_cohort=start,duration_weeks=2,price_cents=0,seats=1,published=True))
        users=[User(email=f'concurrent-{n}@test.dev',name='Concurrent Student',role='student',email_verified=True,password_hash=hash_password('testPassword123!')) for n in range(2)]
        db.add_all(users);db.flush();apps=[BootcampApplication(user_id=u.id,bootcamp_slug=slug,cohort_at=start,motivation='A suitable application statement.',status='submitted') for u in users];db.add_all(apps);db.commit();ids=[a.id for a in apps]
    def attempt(id):
        return client.put(f'/api/v1/admin/catalog/bootcamps/{slug}/applications/{id}',headers=h(admin_token),json={'status':'admitted'}).status_code
    with ThreadPoolExecutor(max_workers=2) as pool: results=list(pool.map(attempt,ids))
    assert sorted(results)==[200,409]
    with SessionLocal() as db:
        admitted=db.scalars(select(BootcampApplication).where(BootcampApplication.bootcamp_slug==slug,BootcampApplication.status=='admitted')).all()
        assert len(admitted)==1

def test_returning_to_historical_cohort_preserves_capacity_and_free_price(client,student_token,admin_token):
    slug='historical-cohort-test';first=datetime.now(timezone.utc)+timedelta(days=100);second=first+timedelta(days=90)
    with SessionLocal() as db:
        db.add(Bootcamp(slug=slug,title='Historical test',summary='Historical admission test.',next_cohort=first,duration_weeks=4,price_cents=0,seats=1,published=True));db.commit()
    aid=client.post(f'/api/v1/bootcamps/{slug}/application',headers=h(student_token),json={'motivation':'I want to study in the earlier cohort.'}).json()['data']['id']
    assert client.put(f'/api/v1/admin/catalog/bootcamps/{slug}/applications/{aid}',headers=h(admin_token),json={'status':'admitted'}).status_code==200
    fields={'title':'Historical test','summary':'Historical admission test.','published':True,'next_cohort':second.isoformat(),'duration_weeks':4,'price_cents':0,'seats':1}
    path=f'/api/v1/admin/catalog/bootcamps/{slug}'
    assert client.put(path,headers=h(admin_token),json=fields).status_code==200
    assert client.put(path,headers=h(admin_token),json={**fields,'next_cohort':first.isoformat(),'seats':0}).status_code==409
    assert client.put(path,headers=h(admin_token),json={**fields,'next_cohort':first.isoformat(),'price_cents':10000}).status_code==409
    assert client.put(path,headers=h(admin_token),json={**fields,'next_cohort':first.isoformat()}).status_code==200
