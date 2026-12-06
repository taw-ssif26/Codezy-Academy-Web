from sqlalchemy import select
from app.core.database import SessionLocal
from app.modules.catalog import Course
from app.modules.learning import Lesson,Enrollment

def test_course_duplication_is_admin_only_draft_and_does_not_copy_enrollment(client,admin_token,student_token):
    h=lambda t:{'Authorization':f'Bearer {t}'}
    with SessionLocal() as db:
        db.add(Course(slug='duplicate-source',title='Original course',summary='Original course summary',level='Beginner',duration_weeks=2,price_cents=0,path='web',published=True))
        db.add(Lesson(course_slug='duplicate-source',slug='first',title='First',body='Lesson',position=3,published=True));db.commit()
    url='/api/v1/admin/courses/duplicate-source/duplicate';payload={'slug':'duplicate-copy','title':'Course copy'}
    assert client.post(url,headers=h(student_token),json=payload).status_code==403
    result=client.post(url,headers=h(admin_token),json=payload)
    assert result.status_code==201 and result.json()['data']['copied_lessons']==1 and not result.json()['data']['published']
    assert client.post(url,headers=h(admin_token),json=payload).status_code==409
    with SessionLocal() as db:
        lesson=db.scalar(select(Lesson).where(Lesson.course_slug=='duplicate-copy'))
        assert lesson and not lesson.published and lesson.position==3 and lesson.body=='Lesson'
        assert not db.scalars(select(Enrollment).where(Enrollment.course_slug=='duplicate-copy')).all()
