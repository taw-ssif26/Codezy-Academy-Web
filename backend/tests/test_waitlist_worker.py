from datetime import datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor
from sqlalchemy import select
from app.core.database import SessionLocal
from app.core.security import create_access_token, hash_password
from app.modules.catalog import Event
from app.modules.learning import EventWaitlist, EventRegistration, WaitlistPromotionJob
from app.modules.notifications import Notification
from app.modules.users import User, AuthSession
from app.services.waitlist_worker import process_job, enqueue
import uuid

def h(t): return {'Authorization':f'Bearer {t}'}

def test_cancellation_enqueues_fifo_promotion_and_notification(client,student_token):
    now=datetime.now(timezone.utc);slug='auto-waitlist-test'
    with SessionLocal() as db:
        db.add(Event(slug=slug,title='Automatic queue',summary='test',starts_at=now+timedelta(days=3),location='Online',capacity=1,registered=0,published=True))
        users=[User(email=f'auto-queue-{n}@test.dev',name=f'Waiter {n}',role='student',email_verified=True,password_hash=hash_password('password123')) for n in range(2)]
        db.add_all(users);db.flush();ids=[u.id for u in users];tokens=[]
        for u in users:
            sid=str(uuid.uuid4());db.add(AuthSession(id=sid,user_id=u.id,expires_at=now+timedelta(hours=1)));tokens.append(create_access_token(u.id,'student',sid))
        db.commit()
    reg=f'/api/v1/events/{slug}/registration';wait=f'/api/v1/events/{slug}/waitlist'
    assert client.post(reg,headers=h(student_token)).status_code==200
    for token in tokens: assert client.post(wait,headers=h(token)).status_code==200
    assert client.delete(reg,headers=h(student_token)).status_code==200
    with SessionLocal() as db: assert db.get(WaitlistPromotionJob,slug)
    process_job(slug);process_job(slug)
    with SessionLocal() as db:
        assert db.get(Event,slug).registered==1
        assert db.get(EventRegistration,(ids[0],slug)) and not db.get(EventWaitlist,(ids[0],slug))
        assert db.get(EventWaitlist,(ids[1],slug))
        assert not db.get(WaitlistPromotionJob,slug)
        assert len(db.scalars(select(Notification).where(Notification.user_id==ids[0],Notification.kind=='event_waitlist_promoted')).all())==1

def test_parallel_workers_respect_capacity(client):
    now=datetime.now(timezone.utc);slug='auto-worker-race'
    with SessionLocal() as db:
        db.add(Event(slug=slug,title='Race',summary='test',starts_at=now+timedelta(days=3),location='Online',capacity=1,registered=0,published=True))
        users=[User(email=f'auto-race-{n}@test.dev',name=f'Race {n}',role='student',email_verified=True,password_hash='x') for n in range(2)]
        db.add_all(users);db.flush();db.add_all([EventWaitlist(event_slug=slug,user_id=u.id,joined_at=now+timedelta(seconds=n)) for n,u in enumerate(users)]);enqueue(db,slug);db.commit()
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(process_job,[slug,slug]))
    with SessionLocal() as db:
        assert db.get(Event,slug).registered==1
        assert len(db.scalars(select(EventRegistration).where(EventRegistration.event_slug==slug)).all())==1
        assert len(db.scalars(select(EventWaitlist).where(EventWaitlist.event_slug==slug)).all())==1

def test_worker_skips_inactive_and_ignores_unpublished_events(client):
    now=datetime.now(timezone.utc);slug='auto-worker-eligibility'
    with SessionLocal() as db:
        db.add(Event(slug=slug,title='Eligibility',summary='test',starts_at=now+timedelta(days=3),location='Online',capacity=1,registered=0,published=True))
        users=[User(email=f'auto-inactive-{n}@test.dev',name=f'Waiter {n}',role='student',email_verified=True,is_active=(n==1),password_hash='x') for n in range(2)]
        db.add_all(users);db.flush();ids=[u.id for u in users];db.add_all([EventWaitlist(event_slug=slug,user_id=u.id,joined_at=now+timedelta(seconds=n)) for n,u in enumerate(users)]);enqueue(db,slug);db.commit()
    process_job(slug)
    with SessionLocal() as db:
        assert db.get(EventWaitlist,(ids[0],slug))
        assert db.get(EventRegistration,(ids[1],slug))
        assert not db.get(EventRegistration,(ids[0],slug))

    closed='auto-worker-unpublished'
    with SessionLocal() as db:
        db.add(Event(slug=closed,title='Unpublished',summary='test',starts_at=now+timedelta(days=3),location='Online',capacity=1,registered=0,published=False));db.flush()
        db.add(EventWaitlist(event_slug=closed,user_id=ids[0],joined_at=now));enqueue(db,closed);db.commit()
    process_job(closed)
    with SessionLocal() as db:
        assert db.get(Event,closed).registered==0
        assert not db.get(WaitlistPromotionJob,closed)

def test_capacity_increase_enqueues_and_promotes(client,admin_token):
    now=datetime.now(timezone.utc);slug='auto-capacity-test'
    with SessionLocal() as db:
        db.add(Event(slug=slug,title='Capacity test',summary='Capacity increase test',starts_at=now+timedelta(days=3),location='Online',capacity=0,registered=0,published=True))
        user=User(email='auto-capacity@test.dev',name='Waiting learner',role='student',email_verified=True,password_hash='x');db.add(user);db.flush();uid=user.id
        db.add(EventWaitlist(event_slug=slug,user_id=uid,joined_at=now));db.commit()
    fields={'title':'Capacity test','summary':'Capacity increase test','starts_at':(now+timedelta(days=3)).isoformat(),'location':'Online','capacity':1,'published':True}
    assert client.put(f'/api/v1/admin/catalog/events/{slug}',headers=h(admin_token),json=fields).status_code==200
    with SessionLocal() as db: assert db.get(WaitlistPromotionJob,slug)
    process_job(slug)
    with SessionLocal() as db: assert db.get(EventRegistration,(uid,slug))

def test_account_deletion_enqueues_released_seat(client):
    now=datetime.now(timezone.utc);slug='auto-delete-account-test';password='password123'
    with SessionLocal() as db:
        db.add(Event(slug=slug,title='Account deletion',summary='A test event',starts_at=now+timedelta(days=3),location='Online',capacity=1,registered=1,published=True))
        users=[User(email=f'auto-delete-{n}@test.dev',name=f'Learner {n}',role='student',email_verified=True,password_hash=hash_password(password)) for n in range(2)];db.add_all(users);db.flush();uid=users[1].id
        sid=str(uuid.uuid4());db.add(AuthSession(id=sid,user_id=users[0].id,expires_at=now+timedelta(hours=1)));token=create_access_token(users[0].id,'student',sid)
        db.add(EventRegistration(event_slug=slug,user_id=users[0].id));db.add(EventWaitlist(event_slug=slug,user_id=uid,joined_at=now));db.commit()
    assert client.post('/api/v1/auth/delete-account',headers=h(token),json={'password':password}).status_code==200
    process_job(slug)
    with SessionLocal() as db: assert db.get(EventRegistration,(uid,slug))
