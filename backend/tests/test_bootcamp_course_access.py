from datetime import datetime,timedelta,timezone
from sqlalchemy import select
from app.core.database import SessionLocal
from app.modules.catalog import Bootcamp,Course
from app.modules.learning import Lesson

def h(t):return {'Authorization':f'Bearer {t}'}

def test_linked_course_access_requires_free_admission_and_is_revocable(client,student_token,admin_token):
    camp='course-access-bootcamp';course='course-access-paid';start=datetime.now(timezone.utc)+timedelta(days=30)
    with SessionLocal() as db:
        db.add(Bootcamp(slug=camp,title='Test bootcamp',summary='A test for course access.',duration_weeks=4,price_cents=0,next_cohort=start,seats=5,published=True))
        db.add(Course(slug=course,title='Normally paid course',summary='A test for course access.',level='Beginner',duration_weeks=1,price_cents=20000,path='web',published=True));db.flush()
        db.add(Lesson(course_slug=course,slug='lesson-one',title='Test lesson',body='Lesson content',position=1,published=True));db.commit()
    links=f'/api/v1/admin/catalog/bootcamps/{camp}/courses';link=f'{links}/{course}'
    assert client.put(link,headers=h(student_token)).status_code==403
    assert client.put(link,headers=h(admin_token)).json()['data']['created']
    assert not client.put(link,headers=h(admin_token)).json()['data']['created']
    assert client.get(links,headers=h(admin_token)).json()['data'][0]['price_cents']==20000
    lesson=f'/api/v1/me/courses/{course}/lessons';assert client.get(lesson,headers=h(student_token)).status_code==403
    assert client.post(f'/api/v1/courses/{course}/enroll',headers=h(student_token)).status_code==409
    app=client.post(f'/api/v1/bootcamps/{camp}/application',headers=h(student_token),json={'motivation':'I would like access to useful lessons.'}).json()['data']
    assert client.get(lesson,headers=h(student_token)).status_code==403
    review=f"/api/v1/admin/catalog/bootcamps/{camp}/applications/{app['id']}"
    assert client.put(review,headers=h(admin_token),json={'status':'admitted'}).status_code==200
    assert client.get(lesson,headers=h(student_token)).status_code==200
    assert any(c['slug']==course for c in client.get('/api/v1/me/courses',headers=h(student_token)).json()['data'])
    assert client.get('/api/v1/auth/export',headers=h(student_token)).json()['data']['bootcamp_course_access'][0]['course_slug']==course
    assert client.delete(link,headers=h(admin_token)).status_code==200
    assert client.get(lesson,headers=h(student_token)).status_code==403
    assert client.put(link,headers=h(admin_token)).status_code==200
    assert client.delete(f'/api/v1/bootcamps/{camp}/application',headers=h(student_token)).status_code==200
    assert client.get(lesson,headers=h(student_token)).status_code==403
    assert all(c['slug']!=course for c in client.get('/api/v1/me/courses',headers=h(student_token)).json()['data'])
