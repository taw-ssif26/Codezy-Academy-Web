from app.core.database import SessionLocal
from app.modules.users import User
from sqlalchemy import select

def h(t):return {'Authorization':f'Bearer {t}'}

def test_submit_review_and_owner_withdraw(client,student_token,admin_token):
    base='/api/v1/me/project-submissions';body={'title':'A test project','summary':'A meaningful project description','authors':'A learner','path':'web'}
    assert client.post(base,json=body).status_code==401
    assert client.post(base,json={**body,'status':'approved'},headers=h(student_token)).status_code==422
    res=client.post(base,json=body,headers=h(student_token));assert res.status_code==201
    row=res.json()['data'];id=row['id'];assert row['status']=='pending'
    assert client.get('/api/v1/admin/project-submissions',headers=h(student_token)).status_code==403
    assert any(x['id']==id for x in client.get('/api/v1/admin/project-submissions?status=pending',headers=h(admin_token)).json()['data'])
    assert client.get('/api/v1/auth/export',headers=h(student_token)).json()['data']['project_submissions'][0]['id']==id
    result=client.put(f'/api/v1/admin/project-submissions/{id}',headers=h(admin_token),json={'status':'approved'});assert result.status_code==200,result.text
    slug=result.json()['data']['project_slug'];assert client.get(f'/api/v1/projects/{slug}').status_code==200
    assert client.put(f'/api/v1/admin/project-submissions/{id}',headers=h(admin_token),json={'status':'approved'}).status_code==409
    assert client.delete(f'{base}/{id}',headers=h(admin_token)).status_code==404
    assert client.delete(f'{base}/{id}',headers=h(student_token)).status_code==200
    assert client.get(f'/api/v1/projects/{slug}').status_code==404

def test_account_deletion_removes_published_submission(client,admin_token):
    email='project-deletion@test.dev';password='password123'
    r=client.post('/api/v1/auth/register',json={'email':email,'password':password,'name':'Project Delete'})
    token=r.json()['data']['development_verification_url'].split('#token=')[1]
    client.post('/api/v1/auth/verify-email',json={'token':token})
    token=client.post('/api/v1/auth/login',json={'email':email,'password':password}).json()['data']['access_token']
    row=client.post('/api/v1/me/project-submissions',headers=h(token),json={'title':'Owned project','summary':'A project that will be removed','authors':'Owner','path':'games'}).json()['data']
    slug=client.put('/api/v1/admin/project-submissions/'+row['id'],headers=h(admin_token),json={'status':'approved'}).json()['data']['project_slug']
    assert client.post('/api/v1/auth/delete-account',headers=h(token),json={'password':password}).status_code==200
    assert client.get('/api/v1/projects/'+slug).status_code==404

def test_feedback_revision_and_ownership(client,student_token,admin_token):
    base='/api/v1/me/project-submissions';body={'title':'Revision test','summary':'Initial project submission content.','authors':'A learner','path':'web'}
    row=client.post(base,headers=h(student_token),json=body).json()['data'];sid=row['id'];private=f'{base}/{sid}';review=f'/api/v1/admin/project-submissions/{sid}'
    assert client.put(private,headers=h(admin_token),json=body).status_code==404
    assert client.put(private,headers=h(student_token),json=body).status_code==409
    rejected=client.put(review,headers=h(admin_token),json={'status':'rejected','feedback':'Please clarify your project description.'});assert rejected.status_code==200
    assert rejected.json()['data']['reviewer_feedback']=='Please clarify your project description.'
    assert any(x['id']==sid and x['reviewer_feedback']=='Please clarify your project description.' for x in client.get(base,headers=h(student_token)).json()['data'])
    revised={**body,'summary':'A clearer and more complete project description.'}
    result=client.put(private,headers=h(student_token),json=revised);assert result.status_code==200 and result.json()['data']['revision']==2 and result.json()['data']['status']=='pending'
    assert client.put(private,headers=h(student_token),json=revised).status_code==409
    approved=client.put(review,headers=h(admin_token),json={'status':'approved','feedback':'Thanks for updating.'});assert approved.status_code==200
    public=client.get('/api/v1/projects/'+approved.json()['data']['project_slug']).json()['data'];assert public['summary']==revised['summary'] and 'reviewer_feedback' not in public
    assert client.put(private,headers=h(student_token),json=revised).status_code==409
    assert client.delete(private,headers=h(student_token)).status_code==200
