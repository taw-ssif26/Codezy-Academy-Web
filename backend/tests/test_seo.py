from app.core.database import SessionLocal
from app.modules.catalog import Course

def test_seo_permissions_and_search(client,admin_token,student_token):
    url='/api/v1/admin/seo';auth={'Authorization':'Bearer '+admin_token}
    payload={'path':'/courses','title':'Custom course title','description':'Search description','tags':'quasartag uniquephrase','og_image':'https://example.com/share.jpg','noindex':True}
    assert client.put(url,json=payload).status_code==401
    assert client.put(url,json=payload,headers={'Authorization':'Bearer '+student_token}).status_code==403
    assert client.put(url,json={**payload,'path':'/admin'},headers=auth).status_code==404
    assert client.put(url,json={**payload,'og_image':'javascript:alert(1)'},headers=auth).status_code==422
    assert client.put(url,json=payload,headers=auth).status_code==200
    r=client.get('/api/v1/seo/resolve',params={'path':'/courses'});assert r.json()['data']['title']=='Custom course title' and r.json()['data']['noindex'] and 'tags' not in r.json()['data']
    assert '/courses' not in client.get('/api/v1/seo/sitemap').json()['data']
    r=client.get('/api/v1/search',params={'q':'quasartag'});assert r.status_code==200,r.text
    assert any(x['path']=='/courses' for x in r.json()['data'])
    assert not client.get('/api/v1/search',params={'q':'%_'}).json()['data']
    client.put(url,json={**payload,'title':'','description':'','tags':'','og_image':'','noindex':False},headers=auth)

def test_unpublished_tags_never_exposed_in_search_or_sitemap(client,admin_token):
    with SessionLocal() as db:
        db.add(Course(slug='secret-draft-test',title='Draft private',summary='hidden',level='Beginner',duration_weeks=1,price_cents=0,path='web',published=False));db.commit()
    headers={'Authorization':'Bearer '+admin_token};path='/courses/secret-draft-test'
    try:
        assert client.put('/api/v1/admin/seo',json={'path':path,'tags':'secretdrafttag'},headers=headers).status_code==200
        assert client.get('/api/v1/seo/resolve',params={'path':path}).status_code==404
        assert path not in client.get('/api/v1/seo/sitemap').json()['data']
        assert not client.get('/api/v1/search',params={'q':'secretdrafttag'}).json()['data']
    finally:
        with SessionLocal() as db:
            from app.api.seo import SeoEntry
            db.delete(db.get(SeoEntry,path));db.delete(db.get(Course,'secret-draft-test'));db.commit()

def test_published_item_tags_and_search_pagination(client,admin_token):
    headers={'Authorization':'Bearer '+admin_token}
    path='/courses/python-foundations'
    response=client.put('/api/v1/admin/seo',json={'path':path,'tags':'uniquegalaxyword','noindex':True},headers=headers)
    assert response.status_code==200
    try:
        found=client.get('/api/v1/search',params={'q':'uniquegalaxyword','limit':1}).json()
        assert found['data'][0]['path']==path and found['meta']['has_more'] is False
        assert path not in client.get('/api/v1/seo/sitemap').json()['data']
        assert client.get('/api/v1/seo/resolve',params={'path':path}).json()['data']['noindex']
        first=client.get('/api/v1/search',params={'q':'codezy','limit':2,'offset':0}).json()
        second=client.get('/api/v1/search',params={'q':'codezy','limit':2,'offset':2}).json()
        assert first['meta']['has_more'] and len(first['data'])==2 and len(second['data'])>=1
        assert not {x['path'] for x in first['data']} & {x['path'] for x in second['data']}
    finally:
        with SessionLocal() as db:
            from app.api.seo import SeoEntry
            db.delete(db.get(SeoEntry,path));db.commit()
