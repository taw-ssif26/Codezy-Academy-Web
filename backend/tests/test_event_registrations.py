from datetime import datetime,timedelta,timezone
from sqlalchemy import select
from app.core.database import SessionLocal
from app.modules.catalog import Event
from app.modules.learning import EventRegistration

def h(t):return {'Authorization':f'Bearer {t}'}

def test_registration_capacity_idempotency_and_deletion(client,student_token):
    slug='registration-test-event'
    with SessionLocal() as db:
        db.add(Event(slug=slug,title='Test event',summary='A test event for reservations.',starts_at=datetime.now(timezone.utc)+timedelta(days=10),location='Online',capacity=1,registered=0,published=True));db.commit()
    email='event-delete@test.dev'; password='testPassword123!'
    signup=client.post('/api/v1/auth/register',json={'name':'Event Test','email':email,'password':password})
    token=signup.json()['data']['development_verification_url'].split('#token=')[1]
    assert client.post('/api/v1/auth/verify-email',json={'token':token}).status_code==200
    other=client.post('/api/v1/auth/login',json={'email':email,'password':password}).json()['data']['access_token']
    path=f'/api/v1/events/{slug}/registration'
    assert client.post(path).status_code==401
    assert client.post(path,headers=h(other)).json()['data']=={'registered':True,'created':True}
    assert client.post(path,headers=h(other)).json()['data']=={'registered':True,'created':False}
    assert client.post(path,headers=h(student_token)).status_code==409
    assert slug in client.get('/api/v1/auth/export',headers=h(other)).json()['data']['registered_event_slugs']
    assert client.post('/api/v1/auth/delete-account',headers=h(other),json={'password':password}).status_code==200
    assert client.post(path,headers=h(student_token)).status_code==200
    assert client.get(path,headers=h(student_token)).json()['data']['registered']
    assert client.delete(path,headers=h(student_token)).json()['data']['cancelled']
    assert not client.delete(path,headers=h(student_token)).json()['data']['cancelled']
    with SessionLocal() as db:
        assert db.get(Event,slug).registered==0
        assert not db.scalars(select(EventRegistration).where(EventRegistration.event_slug==slug)).all()

def test_event_roster_requires_admin_and_shows_reservation(client,student_token,admin_token):
    slug='roster-test-event'
    with SessionLocal() as db:
        db.add(Event(slug=slug,title='Roster event',summary='An event roster test.',starts_at=datetime.now(timezone.utc)+timedelta(days=5),location='Online',capacity=5,registered=0,published=True));db.commit()
    assert client.post(f'/api/v1/events/{slug}/registration',headers=h(student_token)).status_code==200
    path=f'/api/v1/admin/catalog/events/{slug}/registrations'
    assert client.get(path,headers=h(student_token)).status_code==403
    result=client.get(path,headers=h(admin_token));assert result.status_code==200
    person=result.json()['data'][0];assert person['email']=='student@test.dev'
    attendance=f"{path}/{person['user_id']}/attendance"
    assert client.put(attendance,headers=h(student_token),json={'attended':True}).status_code==403
    assert client.put(attendance,headers=h(admin_token),json={'attended':True}).status_code==200
    assert client.get(path,headers=h(admin_token)).json()['data'][0]['attended_at'] is not None
    assert client.put(attendance,headers=h(admin_token),json={'attended':False}).status_code==200
    assert client.get(path,headers=h(admin_token)).json()['data'][0]['attended_at'] is None

def test_waitlist_fifo_manual_promotion_and_attendance_history(client,student_token,admin_token):
    from app.core.security import hash_password,create_access_token
    from app.modules.users import User,AuthSession
    import uuid
    slug='waitlist-test';now=datetime.now(timezone.utc)
    with SessionLocal() as db:
        db.add(Event(slug=slug,title='Queue test',summary='Waitlist and attendance test.',starts_at=now+timedelta(days=5),location='Online',capacity=1,registered=0,published=True))
        users=[User(email=f'queue-{n}@test.dev',name=f'Queue {n}',role='student',email_verified=True,password_hash=hash_password('testPassword123!')) for n in range(2)]
        db.add_all(users);db.flush();tokens=[]
        for u in users:
            sid=str(uuid.uuid4());db.add(AuthSession(id=sid,user_id=u.id,expires_at=now+timedelta(hours=1)));tokens.append(create_access_token(u.id,'student',sid))
        db.commit()
    reg=f'/api/v1/events/{slug}/registration';wait=f'/api/v1/events/{slug}/waitlist';admin=f'/api/v1/admin/catalog/events/{slug}'
    assert client.post(reg,headers=h(student_token)).status_code==200
    for token in tokens:assert client.post(wait,headers=h(token)).json()['data']['waitlisted']
    assert client.post(wait,headers=h(tokens[0])).json()['data']['created'] is False
    assert client.get(f'{admin}/waitlist',headers=h(tokens[0])).status_code==403
    assert client.post(f'{admin}/waitlist/promote',headers=h(admin_token)).status_code==409
    roster=client.get(f'{admin}/registrations',headers=h(admin_token)).json()['data'];uid=roster[0]['user_id']
    assert client.put(f'{admin}/registrations/{uid}/attendance',headers=h(admin_token),json={'attended':True}).status_code==200
    assert client.delete(reg,headers=h(student_token)).status_code==200
    assert client.post(reg,headers=h(student_token)).json()['error']['code']=='waitlist_priority'
    promoted=client.post(f'{admin}/waitlist/promote',headers=h(admin_token));assert promoted.status_code==200
    assert client.get(reg,headers=h(tokens[0])).json()['data']['registered']
    assert any(n['kind']=='event_waitlist_promoted' and n['target']==f'/events/{slug}' for n in client.get('/api/v1/me/notifications',headers=h(tokens[0])).json()['data'])
    assert client.get(reg,headers=h(tokens[1])).json()['data']['waitlisted']
    history=client.get(f'{admin}/attendance-history',headers=h(admin_token)).json()['data']
    assert len(history)==1 and history[0]['user_id']==uid and not history[0]['currently_registered']
    exported=client.get('/api/v1/auth/export',headers=h(student_token)).json()['data']
    assert exported['event_attendance'][0]['event_slug']==slug
    assert client.delete(wait,headers=h(tokens[1])).json()['data']['removed']
    assert client.put(f'{admin}/registrations/{uid}/attendance',headers=h(admin_token),json={'attended':False}).status_code==200
    assert not client.get(f'{admin}/attendance-history',headers=h(admin_token)).json()['data']

def test_waitlist_and_attendance_removed_on_account_deletion(client,admin_token):
    from app.modules.learning import EventWaitlist,EventAttendance
    slug='privacy-wait-test';other_slug='privacy-attendance-test';now=datetime.now(timezone.utc)
    with SessionLocal() as db:
        db.add_all([Event(slug=slug,title='Full event',summary='A full event for privacy.',starts_at=now+timedelta(days=5),location='Online',capacity=0,registered=0,published=True),Event(slug=other_slug,title='Attend event',summary='Attendance history privacy.',starts_at=now+timedelta(days=5),location='Online',capacity=5,registered=0,published=True)]);db.commit()
    email='waitlist-privacy@test.dev';password='testPassword123!'
    signup=client.post('/api/v1/auth/register',json={'name':'Privacy Test','email':email,'password':password});verification=signup.json()['data']['development_verification_url'].split('#token=')[1]
    client.post('/api/v1/auth/verify-email',json={'token':verification});token=client.post('/api/v1/auth/login',json={'email':email,'password':password}).json()['data']['access_token']
    assert client.post(f'/api/v1/events/{slug}/waitlist',headers=h(token)).status_code==200
    reg=f'/api/v1/events/{other_slug}/registration';assert client.post(reg,headers=h(token)).status_code==200
    person=client.get(f'/api/v1/auth/me',headers=h(token)).json()['data']['id']
    assert client.put(f'/api/v1/admin/catalog/events/{other_slug}/registrations/{person}/attendance',headers=h(admin_token),json={'attended':True}).status_code==200
    assert client.delete(reg,headers=h(token)).status_code==200
    export=client.get('/api/v1/auth/export',headers=h(token)).json()['data']
    assert export['event_waitlist'][0]['event_slug']==slug and export['event_attendance'][0]['event_slug']==other_slug
    assert client.post('/api/v1/auth/delete-account',headers=h(token),json={'password':password}).status_code==200
    with SessionLocal() as db:
        assert db.get(EventWaitlist,(person,slug)) is None and db.get(EventAttendance,(person,other_slug)) is None

def test_concurrent_waitlist_promotions_respect_one_seat(client,admin_token):
    from concurrent.futures import ThreadPoolExecutor
    from app.modules.users import User
    from app.modules.learning import EventWaitlist
    from app.core.security import hash_password
    slug='waitlist-race-test';now=datetime.now(timezone.utc)
    with SessionLocal() as db:
        db.add(Event(slug=slug,title='Race test',summary='Waitlist race test event.',starts_at=now+timedelta(days=5),location='Online',capacity=1,registered=0,published=True))
        users=[User(email=f'wait-race-{n}@test.dev',name=f'Waiting {n}',role='student',email_verified=True,password_hash=hash_password('testPassword123!')) for n in range(2)]
        db.add_all(users);db.flush();db.add_all([EventWaitlist(user_id=u.id,event_slug=slug,joined_at=now+timedelta(seconds=n)) for n,u in enumerate(users)]);db.commit()
    def promote(_):return client.post(f'/api/v1/admin/catalog/events/{slug}/waitlist/promote',headers=h(admin_token)).status_code
    with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(promote,range(2)))
    assert sorted(results)==[200,409]
    with SessionLocal() as db:
        assert db.get(Event,slug).registered==1
        assert len(db.scalars(select(EventRegistration).where(EventRegistration.event_slug==slug)).all())==1
        assert len(db.scalars(select(EventWaitlist).where(EventWaitlist.event_slug==slug)).all())==1
