import io
from PIL import Image
from app.services import media_storage

def h(t):return {'Authorization':f'Bearer {t}'}
def image():
    out=io.BytesIO();Image.new('RGB',(8,12),'red').save(out,format='PNG');return out.getvalue()

def test_media_reencode_access_and_deletion(client,student_token,admin_token,monkeypatch):
    objects={}
    monkeypatch.setattr(media_storage,'put',lambda key,data,content_type:objects.update({key:data}))
    monkeypatch.setattr(media_storage,'get',lambda key:objects[key])
    monkeypatch.setattr(media_storage,'remove',lambda key:objects.pop(key,None))
    path='/api/v1/admin/media?label=My+image'
    assert client.post(path,content=image(),headers={**h(student_token),'Content-Type':'image/png'}).status_code==403
    assert client.post(path,content=b'<svg onload=alert(1)>',headers={**h(admin_token),'Content-Type':'image/png'}).status_code==422
    assert client.post(path,content=image(),headers={**h(admin_token),'Content-Type':'image/svg+xml'}).status_code==415
    assert client.post(path,content=b'x'*(5*1024*1024+1),headers={**h(admin_token),'Content-Type':'image/png'}).status_code==413
    r=client.post(path,content=image(),headers={**h(admin_token),'Content-Type':'image/png'});assert r.status_code==201,r.text
    row=r.json()['data'];assert row['state']=='ready' and row['width']==8 and row['height']==12
    assert client.get('/api/v1/admin/media',headers=h(student_token)).status_code==403
    assert any(r['id']==row['id'] for r in client.get('/api/v1/admin/media?q=My',headers=h(admin_token)).json()['data'])
    served=client.get(row['url']);assert served.status_code==200 and served.headers['content-type']=='image/webp' and served.headers['x-content-type-options']=='nosniff'
    assert Image.open(io.BytesIO(served.content)).format=='WEBP'
    assert client.delete('/api/v1/admin/media/'+row['id'],headers=h(admin_token)).status_code==200
    assert client.get(row['url']).status_code==404 and not objects

def test_media_storage_failure_records_pending(client,admin_token,monkeypatch):
    def fail(*args):raise RuntimeError('storage offline')
    monkeypatch.setattr(media_storage,'put',fail)
    r=client.post('/api/v1/admin/media?label=failed',content=image(),headers={**h(admin_token),'Content-Type':'image/png'});assert r.status_code==503
    rows=client.get('/api/v1/admin/media?q=failed',headers=h(admin_token)).json()['data'];assert rows[0]['state']=='failed'
    assert client.get(rows[0]['url']).status_code==404

def test_media_team_portrait_reference_blocks_deletion(client,admin_token,monkeypatch):
    objects={}
    monkeypatch.setattr(media_storage,'put',lambda key,data,content_type:objects.update({key:data}))
    monkeypatch.setattr(media_storage,'get',lambda key:objects[key])
    monkeypatch.setattr(media_storage,'remove',lambda key:objects.pop(key,None))
    asset=client.post('/api/v1/admin/media?label=portrait',content=image(),headers={**h(admin_token),'Content-Type':'image/png'}).json()['data']
    payload={'name':'Portrait Test','role':'Instructor','intro':'A real description used for testing.','focus':'Learning and coding','portrait':asset['url'],'skills':[],'links':[],'order':0,'published':True,'placeholder':False}
    member=client.post('/api/v1/admin/team',json=payload,headers=h(admin_token));assert member.status_code==201,member.text
    mid=member.json()['data']['id']
    assert client.delete('/api/v1/admin/media/'+asset['id'],headers=h(admin_token)).status_code==409
    assert client.patch('/api/v1/admin/team/'+mid,headers=h(admin_token),json={'portrait':None}).status_code==200
    assert client.delete('/api/v1/admin/media/'+asset['id'],headers=h(admin_token)).status_code==200
    assert client.patch('/api/v1/admin/team/'+mid,headers=h(admin_token),json={'portrait':asset['url']}).status_code==409
    assert client.delete('/api/v1/admin/team/'+mid,headers=h(admin_token)).status_code==200
