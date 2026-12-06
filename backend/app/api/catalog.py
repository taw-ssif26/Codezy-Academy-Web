"""Public catalog endpoints: courses, bootcamps, events, projects, lab paths.

All list endpoints are paginated. Only published items are returned.
Responses are safe to cache publicly (no private data).
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.errors import ApiError
from app.modules.catalog import (
    Bootcamp,
    BootcampOut,
    Course,
    CourseOut,
    Event,
    EventOut,
    Project,
    ProjectOut,
)

router = APIRouter(tags=["catalog"])


def _page(items: list, total: int, limit: int, offset: int) -> dict:
    return {
        "data": items,
        "meta": {"total": total, "limit": limit, "offset": offset},
    }


def _count(db: Session, model) -> int:
    return db.scalar(select(func.count()).select_from(model).where(model.published)) or 0


@router.get("/courses", response_model=dict)
def list_courses(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> dict:
    rows = db.scalars(
        select(Course).where(Course.published).order_by(Course.slug).limit(limit).offset(offset)
    ).all()
    return _page([CourseOut.from_model(c).model_dump() for c in rows], _count(db, Course), limit, offset)


@router.get("/courses/{slug}", response_model=dict)
def get_course(slug: str, db: Session = Depends(get_db)) -> dict:
    course = db.get(Course, slug)
    if course is None or not course.published:
        raise ApiError(404, "not_found", "Course not found.")
    return {"data": CourseOut.from_model(course).model_dump()}


@router.get("/bootcamps", response_model=dict)
def list_bootcamps(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> dict:
    rows = db.scalars(
        select(Bootcamp).where(Bootcamp.published).order_by(Bootcamp.slug).limit(limit).offset(offset)
    ).all()
    return _page([BootcampOut.from_model(b).model_dump() for b in rows], _count(db, Bootcamp), limit, offset)


@router.get("/events", response_model=dict)
def list_events(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> dict:
    rows = db.scalars(
        select(Event).where(Event.published).order_by(Event.starts_at, Event.slug).limit(limit).offset(offset)
    ).all()
    return _page([EventOut.model_validate(e).model_dump(mode="json") for e in rows], _count(db, Event), limit, offset)


@router.get("/events/{slug}", response_model=dict)
def get_event(slug: str, db: Session = Depends(get_db)) -> dict:
    event = db.get(Event, slug)
    if event is None or not event.published:
        raise ApiError(404, "not_found", "Event not found.")
    return {"data": EventOut.model_validate(event).model_dump(mode="json")}


@router.get("/projects", response_model=dict)
def list_projects(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> dict:
    rows = db.scalars(
        select(Project).where(Project.published).order_by(Project.slug).limit(limit).offset(offset)
    ).all()
    return _page([ProjectOut.model_validate(p).model_dump() for p in rows], _count(db, Project), limit, offset)


@router.get("/projects/{slug}", response_model=dict)
def get_project(slug: str, db: Session = Depends(get_db)) -> dict:
    project = db.get(Project, slug)
    if project is None or not project.published:
        raise ApiError(404, "not_found", "Project not found.")
    return {"data": ProjectOut.model_validate(project).model_dump()}


@router.get("/lab-paths", response_model=dict)
def list_lab_paths() -> dict:
    """Lab path metadata is static content (mirrors frontend lib/content.ts).

    Served here so the frontend consumes one contract. The CMS can replace
    this with database-backed paths in Phase C.
    """
    from app.seed import LAB_PATHS

    return {"data": LAB_PATHS}
