from sqlalchemy import select
from app.core.database import SessionLocal
from app.modules.catalog import Course
from app.modules.learning import Lesson, LessonCompletion
from app.modules.users import User

def h(token): return {'Authorization':f'Bearer {token}'}

def test_progress_is_private_persistent_reversible_and_exported(client, student_token):
    with SessionLocal() as db:
        db.add(Course(slug='progress-test',title='Progress test',summary='Testing progress',level='Beginner',duration_weeks=1,price_cents=0,path='web',published=True))
        db.add_all([Lesson(course_slug='progress-test',slug='one',title='One',body='One',published=True),Lesson(course_slug='progress-test',slug='two',title='Two',body='Two',published=True),Lesson(course_slug='progress-test',slug='draft',title='Draft',body='Draft',published=False)])
        db.commit()
    base='/api/v1/me/courses/progress-test/lessons'; complete=base+'/one/completion'
    assert client.put(complete).status_code==401
    assert client.put(complete,headers=h(student_token)).status_code==403
    assert client.post('/api/v1/courses/progress-test/enroll',headers=h(student_token)).status_code==200
    assert client.put(base+'/draft/completion',headers=h(student_token)).status_code==404
    assert client.put(complete,headers=h(student_token)).json()['data']['completed']
    assert client.put(complete,headers=h(student_token)).json()['data']['completed']
    assert client.get(base+'/one',headers=h(student_token)).json()['data']['completed']
    lessons=client.get(base,headers=h(student_token)).json()['data']
    assert len(lessons)==2 and sum(l['completed'] for l in lessons)==1
    course=next(c for c in client.get('/api/v1/me/courses',headers=h(student_token)).json()['data'] if c['slug']=='progress-test')
    assert (course['completed_count'],course['lesson_count'])==(1,2)
    assert any(p['course_slug']=='progress-test' and p['lesson_slug']=='one' for p in client.get('/api/v1/auth/export',headers=h(student_token)).json()['data']['lesson_completions'])
    assert not client.delete(complete,headers=h(student_token)).json()['data']['completed']
    assert not client.delete(complete,headers=h(student_token)).json()['data']['completed']
    assert not client.get(base+'/one',headers=h(student_token)).json()['data']['completed']
