import pytest
from sqlalchemy import select
from app.core.database import SessionLocal
from app.modules.admin import AdminAudit

def h(t):return {'Authorization':f'Bearer {t}'}

@pytest.mark.parametrize('kind,fields',[
 ('events',{'starts_at':'2027-01-10T06:00:00+00:00','location':'Dhaka','capacity':20}),
 ('bootcamps',{'next_cohort':'2027-02-12T06:00:00+00:00','duration_weeks':6,'price_cents':10000,'seats':12}),
 ('projects',{'authors':'Approved contributors','path':'web'})])
def test_catalog_management(kind,fields,client,admin_token,student_token):
    slug=f'new-{kind}-test';url=f'/api/v1/admin/catalog/{kind}';headers=h(admin_token)
    body={'slug':slug,'title':'Test catalog item','summary':'Test content for the catalog.','published':False,**fields}
    assert client.post(url,headers=h(student_token),json=body).status_code==403
    result=client.post(url,headers=headers,json=body);assert result.status_code==201,result.text
    assert all(x['slug']!=slug for x in client.get(f'/api/v1/{kind}').json()['data'])
    assert client.post(url,headers=headers,json=body).status_code==409
    update={k:v for k,v in body.items() if k!='slug'};update['published']=True
    result=client.put(f'{url}/{slug}',headers=headers,json=update);assert result.status_code==200,result.text
    assert any(x['slug']==slug for x in client.get(f'/api/v1/{kind}').json()['data'])
    if kind=='events':
        assert client.put(f'{url}/{slug}',headers=headers,json={**update,'registered':100}).status_code==422
        assert client.put(f'{url}/{slug}',headers=headers,json={**update,'starts_at':'2027-01-10T06:00:00'}).status_code==422
    update['published']=False
    assert client.put(f'{url}/{slug}',headers=headers,json=update).status_code==200
    assert all(x['slug']!=slug for x in client.get(f'/api/v1/{kind}').json()['data'])
    assert client.get(url,headers=headers,params={'limit':1}).json()['pagination']['has_more']
    with SessionLocal() as db:
        actions=list(db.scalars(select(AdminAudit.action).where(AdminAudit.target==slug)).all())
        assert f'{kind}_created' in actions and f'{kind}_updated' in actions
