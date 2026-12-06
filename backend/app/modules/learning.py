"""Persistent course enrollment and text-based lesson content."""
import uuid
from datetime import datetime, timezone
from pydantic import BaseModel, Field
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base

class Enrollment(Base):
    __tablename__ = "enrollments"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    course_slug: Mapped[str] = mapped_column(ForeignKey("courses.slug", ondelete="CASCADE"), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

class Lesson(Base):
    __tablename__ = "lessons"
    __table_args__ = (UniqueConstraint("course_slug", "slug", name="uq_lesson_course_slug"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    course_slug: Mapped[str] = mapped_column(ForeignKey("courses.slug", ondelete="CASCADE"), index=True, nullable=False)
    slug: Mapped[str] = mapped_column(String(120), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    published: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

class LessonInput(BaseModel):
    slug: str = Field(min_length=1, max_length=120, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    title: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=30000)
    position: int = Field(default=0, ge=0, le=10000)
    published: bool = False

class EventRegistration(Base):
    __tablename__ = "event_registrations"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    event_slug: Mapped[str] = mapped_column(ForeignKey("events.slug", ondelete="CASCADE"), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

class BootcampApplication(Base):
    __tablename__ = "bootcamp_applications"
    __table_args__ = (UniqueConstraint("user_id", "bootcamp_slug", "cohort_at", name="uq_bootcamp_application_cohort"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    bootcamp_slug: Mapped[str] = mapped_column(ForeignKey("bootcamps.slug", ondelete="CASCADE"), index=True, nullable=False)
    cohort_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    motivation: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="submitted", nullable=False)
    admission_basis: Mapped[str | None] = mapped_column(String(20), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

class EventWaitlist(Base):
    __tablename__ = 'event_waitlist'
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id',ondelete='CASCADE'),primary_key=True)
    event_slug: Mapped[str] = mapped_column(ForeignKey('events.slug',ondelete='CASCADE'),primary_key=True)
    joined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc),nullable=False)

class EventAttendance(Base):
    __tablename__ = 'event_attendance'
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id',ondelete='CASCADE'),primary_key=True)
    event_slug: Mapped[str] = mapped_column(ForeignKey('events.slug',ondelete='CASCADE'),primary_key=True)
    attended_at: Mapped[datetime] = mapped_column(DateTime(timezone=True),nullable=False)

class BootcampCourse(Base):
    __tablename__ = 'bootcamp_courses'
    bootcamp_slug: Mapped[str] = mapped_column(ForeignKey('bootcamps.slug',ondelete='CASCADE'),primary_key=True)
    course_slug: Mapped[str] = mapped_column(ForeignKey('courses.slug',ondelete='CASCADE'),primary_key=True)

class LessonCompletion(Base):
    __tablename__ = "lesson_completions"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    lesson_id: Mapped[str] = mapped_column(ForeignKey("lessons.id", ondelete="CASCADE"), primary_key=True)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

class WaitlistPromotionJob(Base):
    __tablename__ = 'waitlist_promotion_jobs'
    event_slug: Mapped[str] = mapped_column(ForeignKey('events.slug', ondelete='CASCADE'), primary_key=True)
