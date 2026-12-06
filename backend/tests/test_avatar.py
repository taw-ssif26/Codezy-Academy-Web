import base64,io
from PIL import Image
from app.api.avatar import UserAvatar
from app.core.database import SessionLocal

def auth(token):return {'Authorization':'Bearer '+token}
def image():
    result=io.BytesIO();Image.new('RGB',(100,80),'red').save(result,'PNG');return result.getvalue()
def test_private_avatar_upload_replace_export_delete(client,student_token,admin_token):
    path='/api/v1/me/avatar';student=auth(student_token);admin=auth(admin_token)
    assert client.get(path).status_code==401
    assert client.get(path,headers=student).status_code==404
    assert client.put(path,content=b'not an image',headers={**student,'content-type':'image/png'}).status_code==422
    assert client.put(path,content=image(),headers={**student,'content-type':'image/gif'}).status_code==415
    res=client.put(path,content=image(),headers={**student,'content-type':'image/png'});assert res.status_code==200,res.text
    version=res.json()['data']['avatar_version'];assert version
    assert client.get('/api/v1/auth/me',headers=student).json()['data']['avatar_version']==version
    avatar=client.get(path,headers=student);assert avatar.status_code==200 and avatar.headers['content-type']=='image/webp' and 'no-store' in avatar.headers['cache-control']
    assert Image.open(io.BytesIO(avatar.content)).size==(512,512)
    assert client.get(path,headers=admin).status_code==404
    exported=client.get('/api/v1/auth/export',headers=student).json()['data']['avatar'];assert base64.b64decode(exported['base64'])==avatar.content
    other=client.put(path,content=image(),headers={**student,'content-type':'image/png'});assert other.json()['data']['avatar_version']!=version
    assert client.delete(path,headers=student).status_code==200
    assert client.get(path,headers=student).status_code==404
    assert client.get('/api/v1/auth/me',headers=student).json()['data']['avatar_version'] is None

def test_avatar_removed_with_account(client):
    email='avatar-privacy@example.com';password='securePass123!'
    signup=client.post('/api/v1/auth/register',json={'name':'Avatar Test','email':email,'password':password})
    code=signup.json()['data']['development_verification_url'].split('#token=')[1]
    assert client.post('/api/v1/auth/verify-email',json={'token':code}).status_code==200
    token=client.post('/api/v1/auth/login',json={'email':email,'password':password}).json()['data']['access_token'];headers=auth(token)
    uid=client.get('/api/v1/auth/me',headers=headers).json()['data']['id']
    assert client.put('/api/v1/me/avatar',content=image(),headers={**headers,'content-type':'image/png'}).status_code==200
    assert client.post('/api/v1/auth/delete-account',headers=headers,json={'password':password}).status_code==200
    with SessionLocal() as db:assert db.get(UserAvatar,uid) is None
