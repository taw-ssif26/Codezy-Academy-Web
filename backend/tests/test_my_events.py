from datetime import datetime,timedelta,timezone
from app.core.database import SessionLocal
from app.modules.catalog import Event

def h(t):return {'Authorization':f'Bearer {t}'}

def test_my_events_pagination_privacy_and_status(client,student_token,admin_token):
    now=datetime.now(timezone.utc)
    with SessionLocal() as db:
        db.add_all([Event(slug=f'my-event-{n}',title=f'My Event {n}',summary='Test event',starts_at=now+timedelta(days=n+5000),location='Online',capacity=n,registered=0,published=True) for n in range(2)]);db.commit()
    assert client.post('/api/v1/events/my-event-0/waitlist',headers=h(student_token)).status_code==200
    assert client.post('/api/v1/events/my-event-1/registration',headers=h(student_token)).status_code==200
    assert client.get('/api/v1/me/events').status_code==401
    page=client.get('/api/v1/me/events?limit=1',headers=h(student_token)).json()
    assert page['pagination']['has_more'] and page['data'][0]['slug']=='my-event-1' and page['data'][0]['registered']
    nextpage=client.get('/api/v1/me/events?limit=1&offset=1',headers=h(student_token)).json()
    assert nextpage['data'][0]['slug']=='my-event-0' and nextpage['data'][0]['waitlisted']
    assert not any(e['slug'].startswith('my-event-') for e in client.get('/api/v1/me/events',headers=h(admin_token)).json()['data'])
    assert client.get('/api/v1/me/events?limit=101',headers=h(student_token)).status_code==422
