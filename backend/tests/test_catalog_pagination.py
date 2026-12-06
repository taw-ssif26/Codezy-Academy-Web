from datetime import datetime, timezone
from app.core.database import SessionLocal
from app.modules.catalog import Event

def test_event_pagination_is_stable_for_equal_dates(client):
    with SessionLocal() as db:
        for i in range(15):
            db.add(Event(slug=f'page-test-{i:02}',title='Pagination test',summary='Test event',starts_at=datetime(2050,1,1,tzinfo=timezone.utc),location='Online',capacity=20,registered=0,published=True))
        db.commit()
    try:
        all_items=client.get('/api/v1/events?limit=200').json()['data']
        expected=[e['slug'] for e in all_items]
        collected=[]
        for offset in range(0,len(expected),4):
            result=client.get(f'/api/v1/events?limit=4&offset={offset}').json()
            assert result['meta']['total']==len(expected)
            collected.extend(e['slug'] for e in result['data'])
        assert collected==expected and len(collected)==len(set(collected))
        assert [s for s in collected if s.startswith('page-test-')]==[f'page-test-{i:02}' for i in range(15)]
    finally:
        with SessionLocal() as db:
            for i in range(15):db.delete(db.get(Event,f'page-test-{i:02}'))
            db.commit()

def test_admin_access_requires_mfa_admin(client,student_token,admin_token):
    assert client.get('/api/v1/admin/access').status_code==401
    assert client.get('/api/v1/admin/access',headers={'Authorization':'Bearer '+student_token}).status_code==403
    assert client.get('/api/v1/admin/access',headers={'Authorization':'Bearer '+admin_token}).status_code==200
