from cryptography.fernet import Fernet
from app.core.config import get_settings
from app.core.database import SessionLocal
from app.core.credential_vault import decrypt_config
from app.modules.admin import ProviderCredentials

def h(token):return {'Authorization':f'Bearer {token}'}

def test_encrypted_credentials_require_admin_and_password(client,student_token,admin_token,monkeypatch):
    monkeypatch.setattr(get_settings(),'payment_credential_key',Fernet.generate_key().decode())
    path='/api/v1/admin/payment-providers/sslcommerz/credentials'
    payload={'admin_password':'admin12345','environment':'sandbox','store_id':'merchant-test','store_password':'supersecret-test'}
    assert client.put(path,headers=h(student_token),json=payload).status_code==403
    assert client.put(path,headers=h(admin_token),json={**payload,'admin_password':'bad'}).status_code==401
    r=client.put(path,headers=h(admin_token),json=payload)
    assert r.status_code==200 and 'supersecret-test' not in r.text
    with SessionLocal() as db:
        row=db.get(ProviderCredentials,'sslcommerz')
        assert 'supersecret-test' not in row.encrypted_config
        assert decrypt_config('sslcommerz',row.encrypted_config)['store_password']=='supersecret-test'
    status=client.get('/api/v1/admin/payment-providers',headers=h(admin_token))
    assert 'supersecret-test' not in status.text and 'merchant-test' not in status.text
    assert next(p for p in status.json()['data'] if p['provider']=='sslcommerz')['operational'] is False

def test_configuration_fails_closed_without_key(client,admin_token,monkeypatch):
    monkeypatch.setattr(get_settings(),'payment_credential_key','')
    result=client.put('/api/v1/admin/payment-providers/bkash/credentials',headers=h(admin_token),json={'admin_password':'admin12345','app_key':'a','app_secret':'b','username':'c','password':'d'})
    assert result.status_code==503
