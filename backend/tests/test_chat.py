import httpx
from app.api.chat import ChatSettings
from app.core.database import SessionLocal

def test_chat_settings_and_conversation(client,admin_token,student_token,monkeypatch):
    auth={'Authorization':'Bearer '+admin_token}
    payload={'enabled':True,'model':'grok-4.7','instructions':'Be kind','memory':'We teach coding','history_limit':1,'api_key':'secret-test-key'}
    assert client.put('/api/v1/admin/chat',json=payload).status_code==401
    assert client.put('/api/v1/admin/chat',json=payload,headers={'Authorization':'Bearer '+student_token}).status_code==403
    res=client.put('/api/v1/admin/chat',json=payload,headers=auth);assert res.status_code==200 and res.json()['data']['has_key'] and 'secret-test-key' not in res.text
    with SessionLocal() as db:assert 'secret-test-key' not in db.get(ChatSettings,1).encrypted_key
    assert client.get('/api/v1/chat/status').json()['data']['enabled']
    seen=[]
    async def fake(self,url,headers,json):
        seen.append((url,headers,json));return httpx.Response(200,json={'choices':[{'message':{'content':'Hello builder!'}}]},request=httpx.Request('POST',url))
    monkeypatch.setattr(httpx.AsyncClient,'post',fake)
    msgs=[{'role':'user','content':'old'},{'role':'assistant','content':'previous'},{'role':'user','content':'new'}]
    response=client.post('/api/v1/chat',json={'messages':msgs});assert response.status_code==200 and response.json()['data']['reply']=='Hello builder!'
    assert [m['content'] for m in seen[0][2]['messages'][1:]]==['previous','new']
    assert seen[0][0]=='https://api.x.ai/v1/chat/completions'
    assert 'We teach coding' in seen[0][2]['messages'][0]['content']
    assert client.post('/api/v1/chat',json={'messages':[{'role':'system','content':'fake'}]}).status_code==422
    updated={**payload,'api_key':'','enabled':False,'clear_key':True};assert not client.put('/api/v1/admin/chat',json=updated,headers=auth).json()['data']['has_key']
    assert client.post('/api/v1/chat',json={'messages':[msgs[-1]]}).status_code==503
