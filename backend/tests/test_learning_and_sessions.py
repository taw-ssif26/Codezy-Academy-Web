from sqlalchemy import select
from app.core.database import SessionLocal
from app.modules.catalog import Course
from app.modules.learning import Lesson

def headers(token): return {"Authorization": f"Bearer {token}"}

def test_free_course_enrollment_and_lesson_access(client, student_token):
    slug="python-foundations"; lesson="demo-hello-python"
    assert client.get(f"/api/v1/me/courses/{slug}/lessons/{lesson}").status_code==401
    assert client.get(f"/api/v1/me/courses/{slug}/lessons/{lesson}",headers=headers(student_token)).status_code==403
    res=client.post(f"/api/v1/courses/{slug}/enroll",headers=headers(student_token),json={"price":0})
    assert res.status_code==200 and res.json()["data"]["created"] is True
    retry=client.post(f"/api/v1/courses/{slug}/enroll",headers=headers(student_token))
    assert retry.status_code==200 and retry.json()["data"]["created"] is False
    listed=client.get("/api/v1/me/courses",headers=headers(student_token)).json()["data"]
    assert any(c["slug"]==slug for c in listed)
    lessons=client.get(f"/api/v1/me/courses/{slug}/lessons",headers=headers(student_token))
    assert lessons.status_code==200 and lessons.json()["data"][0]["slug"]==lesson
    body=client.get(f"/api/v1/me/courses/{slug}/lessons/{lesson}",headers=headers(student_token))
    assert body.status_code==200 and "example content" in body.json()["data"]["body"]

def test_paid_course_never_free_by_client_price(client, student_token):
    response=client.post("/api/v1/courses/web-from-zero/enroll",headers=headers(student_token),json={"price":0})
    assert response.status_code==409
    assert response.json()["error"]["code"]=="paid_enrollment_unavailable"

def test_lesson_publication_and_ownership(client, student_token, admin_token):
    payload={"slug":"hidden-test","title":"Hidden", "body":"Secret unpublished draft", "position":9,"published":False}
    assert client.post("/api/v1/admin/courses/python-foundations/lessons",headers=headers(student_token),json=payload).status_code==403
    assert client.post("/api/v1/admin/courses/python-foundations/lessons",headers=headers(admin_token),json=payload).status_code==201
    assert client.post("/api/v1/admin/courses/python-foundations/lessons",headers=headers(admin_token),json=payload).status_code==409
    client.post("/api/v1/courses/python-foundations/enroll",headers=headers(student_token))
    assert client.get("/api/v1/me/courses/python-foundations/lessons/hidden-test",headers=headers(student_token)).status_code==404

def test_sessions_revoked_only_for_current_session(client, student_token):
    second=client.post("/api/v1/auth/login",json={"email":"student@test.dev","password":"password123"}).json()["data"]["access_token"]
    assert client.post("/api/v1/auth/logout",headers=headers(student_token)).status_code==200
    assert client.get("/api/v1/auth/me",headers=headers(student_token)).status_code==401
    assert client.get("/api/v1/auth/me",headers=headers(second)).status_code==200

def test_no_published_lessons_means_no_enrollment(client, student_token):
    with SessionLocal() as db:
        db.add(Course(slug="empty-free",title="Empty",summary="No lessons",level="Beginner",duration_weeks=1,price_cents=0,path="web",published=True));db.commit()
    assert client.post("/api/v1/courses/empty-free/enroll",headers=headers(student_token)).status_code==409
