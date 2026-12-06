from sqlalchemy import delete, select
from app.core.database import SessionLocal
from app.modules.admin import AdminAudit, PaymentSetting

def h(token): return {'Authorization':f'Bearer {token}'}

def test_admin_access_control_and_counts(client,student_token,admin_token):
    assert client.get('/api/v1/admin/overview').status_code==401
    assert client.get('/api/v1/admin/overview',headers=h(student_token)).status_code==403
    assert client.put('/api/v1/admin/payment-providers/bkash',headers=h(student_token),json={'enabled':True}).status_code==403
    response=client.get('/api/v1/admin/overview',headers=h(admin_token))
    assert response.status_code==200 and response.json()['data']['courses']>=8
    assert client.get('/api/v1/admin/courses',headers=h(student_token)).status_code==403

def test_independent_provider_preferences_are_persistent_and_never_activate_checkout(client,admin_token):
    with SessionLocal() as db: db.execute(delete(PaymentSetting));db.commit()
    def change(p,enabled):return client.put('/api/v1/admin/payment-providers/'+p,headers=h(admin_token),json={'enabled':enabled})
    assert change('bkash',True).status_code==200
    assert change('sslcommerz',True).status_code==200
    assert change('bkash',False).status_code==200
    status={p['provider']:p for p in client.get('/api/v1/admin/payment-providers',headers=h(admin_token)).json()['data']}
    assert status['bkash']['enabled'] is False and status['sslcommerz']['enabled'] is True
    assert not any(p['operational'] for p in status.values())
    assert client.get('/api/v1/courses/web-from-zero/availability').json()['data']['paid_enrollment_available'] is False
    assert client.put('/api/v1/admin/payment-providers/fake',headers=h(admin_token),json={'enabled':True}).status_code==422
    assert client.put('/api/v1/admin/payment-providers/bkash',headers=h(admin_token),json={'enabled':True,'api_key':'oops'}).status_code==422
    with SessionLocal() as db:
        audit=db.scalars(select(AdminAudit).where(AdminAudit.action.like('payment_preference_%'))).all()
        assert len(audit)>=3

def test_admin_can_create_lesson_and_student_cannot(client,admin_token,student_token):
    body={'slug':'admin-dashboard-test','title':'Dashboard test','body':'A real test lesson','published':False}
    path='/api/v1/admin/courses/python-foundations/lessons'
    assert client.post(path,headers=h(student_token),json=body).status_code==403
    assert client.post(path,headers=h(admin_token),json=body).status_code==201
    assert any(x['slug']==body['slug'] and not x['published'] for x in client.get(path,headers=h(admin_token)).json()['data'])
    assert client.post(path,headers=h(admin_token),json=body).status_code==409

def test_analytics_requires_mfa_admin_and_uses_real_counts(client,student_token,admin_token):
    assert client.get('/api/v1/admin/analytics').status_code==401
    assert client.get('/api/v1/admin/analytics',headers={'Authorization':f'Bearer {student_token}'}).status_code==403
    res=client.get('/api/v1/admin/analytics',headers={'Authorization':f'Bearer {admin_token}'})
    assert res.status_code==200
    data=res.json()['data']
    assert data['learners']>=1 and data['active_learners']<=data['learners']
    assert all(isinstance(v,int) and v>=0 for v in data.values())
    assert 'revenue' not in data and 'traffic' not in data
