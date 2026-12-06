from app.core.database import SessionLocal
from app.modules.catalog import Project

def h(t):return {'Authorization':f'Bearer {t}'}
def test_project_reports_private_review_and_unpublish(client,student_token,admin_token):
    slug='reported-test-project'
    with SessionLocal() as db:
        db.add(Project(slug=slug,title='Reported project',summary='Testing a reported project.',authors='Tester',path='web',published=True));db.commit()
    path=f'/api/v1/projects/{slug}/reports';body={'reason':'This project contains an issue.'}
    assert client.post(path,json=body).status_code==401
    assert client.post(path,headers=h(student_token),json={'reason':'tiny'}).status_code==422
    row=client.post(path,headers=h(student_token),json=body);assert row.status_code==201;report=row.json()['data'];rid=report['id']
    assert client.post(path,headers=h(student_token),json=body).status_code==409
    assert client.get('/api/v1/admin/project-reports',headers=h(student_token)).status_code==403
    assert any(r['id']==rid for r in client.get('/api/v1/auth/export',headers=h(student_token)).json()['data']['project_reports'])
    assert any(r['id']==rid for r in client.get('/api/v1/admin/project-reports',headers=h(admin_token)).json()['data'])
    assert client.put(f'/api/v1/admin/project-reports/{rid}',headers=h(student_token),json={'action':'unpublish'}).status_code==403
    assert client.put(f'/api/v1/admin/project-reports/{rid}',headers=h(admin_token),json={'action':'unpublish'}).status_code==200
    assert client.put(f'/api/v1/admin/project-reports/{rid}',headers=h(admin_token),json={'action':'dismiss'}).status_code==409
    assert client.get(f'/api/v1/projects/{slug}').status_code==404
    assert client.post(path,headers=h(student_token),json=body).status_code==404

def test_deleting_submitted_project_removes_reports_in_sqlite(client,student_token,admin_token):
    from sqlalchemy import select
    from app.modules.project_reports import ProjectReport
    body={'title':'Owned report target','summary':'Testing report cleanup on deletion.','authors':'Learner','path':'web'}
    sid=client.post('/api/v1/me/project-submissions',headers=h(student_token),json=body).json()['data']['id']
    slug=client.put(f'/api/v1/admin/project-submissions/{sid}',headers=h(admin_token),json={'status':'approved'}).json()['data']['project_slug']
    rid=client.post(f'/api/v1/projects/{slug}/reports',headers=h(student_token),json={'reason':'I found an issue with this entry.'}).json()['data']['id']
    assert client.delete(f'/api/v1/me/project-submissions/{sid}',headers=h(student_token)).status_code==200
    with SessionLocal() as db:assert db.get(ProjectReport,rid) is None
