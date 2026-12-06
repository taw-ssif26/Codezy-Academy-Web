import httpx
from app.core.config import get_settings,Settings
from app.core import turnstile

def enable(monkeypatch):
    s=get_settings();monkeypatch.setattr(s,'turnstile_enabled',True);monkeypatch.setattr(s,'turnstile_site_key','public-key');monkeypatch.setattr(s,'turnstile_secret_key','test-secret');monkeypatch.setattr(s,'turnstile_allowed_hostnames','academy.example, www.academy.example')

def test_enforced_at_api_requires_valid_action_and_hostname(client,student_token,monkeypatch):
    enable(monkeypatch);calls=[]
    def good(url,data,timeout):
        calls.append((url,data));return httpx.Response(200,json={'success':True,'action':'login','hostname':'academy.example'},request=httpx.Request('POST',url))
    monkeypatch.setattr(turnstile.httpx,'post',good)
    login={'email':'student@test.dev','password':'password123'}
    assert client.post('/api/v1/auth/login',json=login).json()['error']['code']=='challenge_required'
    login['turnstile_token']='unique-token-1';assert client.post('/api/v1/auth/login',json=login).status_code==200
    assert client.post('/api/v1/auth/login',json=login).json()['error']['code']=='challenge_expired'
    assert len(calls)==1 and calls[0][1]['secret']=='test-secret'
    result=client.post('/api/v1/auth/request-password-reset',json={'email':'student@test.dev','turnstile_token':'unique-token-2'})
    assert result.json()['error']['code']=='challenge_failed' # action mismatch
    monkeypatch.setattr(turnstile.httpx,'post',lambda *a,**k:httpx.Response(200,json={'success':True,'action':'login','hostname':'attacker.example'},request=httpx.Request('POST',a[0])))
    login['turnstile_token']='unique-token-3';assert client.post('/api/v1/auth/login',json=login).json()['error']['code']=='challenge_failed'

def test_fails_closed_on_cloudflare_failure_and_requires_fresh_token(client,monkeypatch):
    enable(monkeypatch)
    def unavailable(*a,**k):raise httpx.ConnectTimeout('down')
    monkeypatch.setattr(turnstile.httpx,'post',unavailable)
    body={'name':'Bot Check','email':'bot-check@example.com','password':'password123','turnstile_token':'unavailable-token'}
    r=client.post('/api/v1/auth/register',json=body);assert r.status_code==503 and r.json()['error']['code']=='challenge_unavailable'
    assert client.post('/api/v1/auth/register',json=body).json()['error']['code']=='challenge_expired'
    settings=Settings(turnstile_enabled=True,turnstile_site_key='',turnstile_secret_key='',turnstile_allowed_hostnames='')
    import pytest
    with pytest.raises(RuntimeError,match='Turnstile'):settings.validate_for_startup()

def test_reset_and_resend_have_distinct_server_actions(client,monkeypatch):
    enable(monkeypatch);actions=[]
    def responder(url,data,timeout):
        action={'reset-token':'reset_request','resend-token':'resend'}[data['response']];actions.append(action)
        return httpx.Response(200,json={'success':True,'action':action,'hostname':'academy.example'},request=httpx.Request('POST',url))
    monkeypatch.setattr(turnstile.httpx,'post',responder)
    assert client.post('/api/v1/auth/request-password-reset',json={'email':'someone@example.com','turnstile_token':'reset-token'}).status_code==202
    assert client.post('/api/v1/auth/resend-verification',json={'email':'someone@example.com','turnstile_token':'resend-token'}).status_code==200
    assert actions==['reset_request','resend']

def test_single_token_cannot_be_redeemed_concurrently(client,student_token,monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    enable(monkeypatch)
    def good(url,data,timeout):return httpx.Response(200,json={'success':True,'action':'login','hostname':'academy.example'},request=httpx.Request('POST',url))
    monkeypatch.setattr(turnstile.httpx,'post',good)
    body={'email':'student@test.dev','password':'password123','turnstile_token':'one-use-concurrent-token'}
    with ThreadPoolExecutor(max_workers=2) as pool: results=list(pool.map(lambda _:client.post('/api/v1/auth/login',json=body).status_code,range(2)))
    assert sorted(results)==[200,400]
