"""Server-authoritative free enrollment and access-controlled lessons."""
from fastapi import APIRouter, Depends
from sqlalchemy import func, select, or_, exists
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.errors import ApiError
from app.core.security import get_current_user, require_admin
from app.modules.admin import AdminAudit
from app.modules.catalog import Course
from app.modules.learning import Enrollment, Lesson, LessonInput, BootcampCourse, BootcampApplication, LessonCompletion

router = APIRouter(tags=["learning"])


def course_or_404(db: Session, slug: str) -> Course:
    course = db.get(Course, slug)
    if not course or not course.published:
        raise ApiError(404, "not_found", "Course not found.")
    return course


def require_enrollment(db: Session, slug: str, user_id: str) -> None:
    course_or_404(db, slug)
    direct=db.get(Enrollment, (user_id, slug))
    bootcamp=db.scalar(select(BootcampCourse.course_slug).join(BootcampApplication,BootcampApplication.bootcamp_slug==BootcampCourse.bootcamp_slug).where(BootcampCourse.course_slug==slug,BootcampApplication.user_id==user_id,BootcampApplication.status=='admitted',BootcampApplication.admission_basis=='free').limit(1))
    if not direct and not bootcamp:
        raise ApiError(403, "not_enrolled", "Enroll or join an eligible bootcamp to access this course.")


@router.get("/courses/{slug}/availability")
def availability(slug: str, db: Session = Depends(get_db)) -> dict:
    course = course_or_404(db, slug)
    count = db.scalar(select(func.count()).select_from(Lesson).where(Lesson.course_slug == slug, Lesson.published.is_(True))) or 0
    return {"data": {"free_enrollment_available": course.price_cents == 0 and count > 0, "published_lessons": count, "paid_enrollment_available": False}}


@router.post("/courses/{slug}/enroll")
def enroll_free(slug: str, user=Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    course = db.scalar(select(Course).where(Course.slug == slug).with_for_update())
    if not course or not course.published:
        raise ApiError(404, "not_found", "Course not found.")
    if course.price_cents != 0:
        raise ApiError(409, "paid_enrollment_unavailable", "Paid enrollment is not available yet.")
    if not db.scalar(select(func.count()).select_from(Lesson).where(Lesson.course_slug == slug, Lesson.published.is_(True))):
        raise ApiError(409, "course_unavailable", "This course does not have published lessons yet.")
    if db.get(Enrollment, (user.id, slug)):
        return {"data": {"course_slug": slug, "enrolled": True, "created": False}}
    db.add(Enrollment(user_id=user.id, course_slug=slug))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        if not db.get(Enrollment, (user.id, slug)):
            raise
        return {"data": {"course_slug": slug, "enrolled": True, "created": False}}
    return {"data": {"course_slug": slug, "enrolled": True, "created": True}}


@router.get("/me/courses")
def my_courses(user=Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    direct=exists(select(Enrollment.user_id).where(Enrollment.user_id==user.id,Enrollment.course_slug==Course.slug))
    via_bootcamp=exists(select(BootcampCourse.course_slug).join(BootcampApplication,BootcampApplication.bootcamp_slug==BootcampCourse.bootcamp_slug).where(BootcampCourse.course_slug==Course.slug,BootcampApplication.user_id==user.id,BootcampApplication.status=='admitted',BootcampApplication.admission_basis=='free'))
    courses=db.scalars(select(Course).where(Course.published.is_(True),or_(direct,via_bootcamp)).order_by(Course.title).limit(200)).all()
    slugs = [c.slug for c in courses]
    counts = db.execute(select(Lesson.course_slug, func.count(Lesson.id), func.count(LessonCompletion.lesson_id)).outerjoin(LessonCompletion, (LessonCompletion.lesson_id == Lesson.id) & (LessonCompletion.user_id == user.id)).where(Lesson.course_slug.in_(slugs), Lesson.published.is_(True)).group_by(Lesson.course_slug)).all() if slugs else []
    progress = {slug: (total, completed) for slug, total, completed in counts}
    return {"data": [{"slug": c.slug, "title": c.title, "lesson_count": progress.get(c.slug, (0, 0))[0], "completed_count": progress.get(c.slug, (0, 0))[1]} for c in courses]}


@router.get("/me/courses/{slug}/lessons")
def list_lessons(slug: str, user=Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    require_enrollment(db, slug, user.id)
    rows = db.scalars(select(Lesson).where(Lesson.course_slug == slug, Lesson.published.is_(True)).order_by(Lesson.position, Lesson.slug).limit(200)).all()
    completed = set(db.scalars(select(LessonCompletion.lesson_id).where(LessonCompletion.user_id == user.id, LessonCompletion.lesson_id.in_([l.id for l in rows]))).all()) if rows else set()
    return {"data": [{"slug": l.slug, "title": l.title, "completed": l.id in completed} for l in rows]}


@router.get("/me/courses/{slug}/lessons/{lesson_slug}")
def get_lesson(slug: str, lesson_slug: str, user=Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    require_enrollment(db, slug, user.id)
    lesson = db.scalar(select(Lesson).where(Lesson.course_slug == slug, Lesson.slug == lesson_slug, Lesson.published.is_(True)))
    if not lesson:
        raise ApiError(404, "not_found", "Lesson not found.")
    return {"data": {"slug": lesson.slug, "title": lesson.title, "body": lesson.body, "completed": db.get(LessonCompletion, (user.id, lesson.id)) is not None}}


@router.put("/me/courses/{slug}/lessons/{lesson_slug}/completion")
def complete_lesson(slug: str, lesson_slug: str, user=Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    require_enrollment(db, slug, user.id)
    lesson = db.scalar(select(Lesson).where(Lesson.course_slug == slug, Lesson.slug == lesson_slug, Lesson.published.is_(True)))
    if not lesson:
        raise ApiError(404, "not_found", "Lesson not found.")
    if not db.get(LessonCompletion, (user.id, lesson.id)):
        db.add(LessonCompletion(user_id=user.id, lesson_id=lesson.id))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            if not db.get(LessonCompletion, (user.id, lesson.id)):
                raise
    return {"data": {"completed": True}}


@router.delete("/me/courses/{slug}/lessons/{lesson_slug}/completion")
def uncomplete_lesson(slug: str, lesson_slug: str, user=Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    require_enrollment(db, slug, user.id)
    lesson = db.scalar(select(Lesson).where(Lesson.course_slug == slug, Lesson.slug == lesson_slug, Lesson.published.is_(True)))
    if not lesson:
        raise ApiError(404, "not_found", "Lesson not found.")
    completion = db.get(LessonCompletion, (user.id, lesson.id))
    if completion:
        db.delete(completion)
        db.commit()
    return {"data": {"completed": False}}


@router.post("/admin/courses/{slug}/lessons", status_code=201)
def create_lesson(slug: str, payload: LessonInput, admin=Depends(require_admin), db: Session = Depends(get_db)) -> dict:
    if not db.get(Course, slug):
        raise ApiError(404, "not_found", "Course not found.")
    lesson = Lesson(course_slug=slug, **payload.model_dump())
    db.add(lesson)
    db.add(AdminAudit(actor_id=admin.id, action="lesson_created", target=f"{slug}/{payload.slug}"[:120]))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ApiError(409, "duplicate_lesson", "A lesson with that slug already exists.")
    return {"data": {"id": lesson.id, "slug": lesson.slug, "published": lesson.published}}
