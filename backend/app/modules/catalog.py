"""Catalog domain: courses, bootcamps, events, projects, lab paths.

Prices are stored in cents (BDT) as integers — never floats. The server is
the only authority on price; clients never supply it.
"""

from datetime import datetime

from pydantic import BaseModel
from sqlalchemy import Boolean, DateTime, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Course(Base):
    __tablename__ = "courses"

    slug: Mapped[str] = mapped_column(String(120), primary_key=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    level: Mapped[str] = mapped_column(String(20), nullable=False)
    duration_weeks: Mapped[int] = mapped_column(Integer, nullable=False)
    price_cents: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    path: Mapped[str] = mapped_column(String(30), index=True, nullable=False)
    published: Mapped[bool] = mapped_column(Boolean, default=True, index=True, nullable=False)


class Bootcamp(Base):
    __tablename__ = "bootcamps"

    slug: Mapped[str] = mapped_column(String(120), primary_key=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    duration_weeks: Mapped[int] = mapped_column(Integer, nullable=False)
    price_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    next_cohort: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    seats: Mapped[int] = mapped_column(Integer, nullable=False)
    published: Mapped[bool] = mapped_column(Boolean, default=True, index=True, nullable=False)


class Event(Base):
    __tablename__ = "events"
    __table_args__ = (Index("ix_events_published_start_slug", "published", "starts_at", "slug"),)

    slug: Mapped[str] = mapped_column(String(120), primary_key=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
    location: Mapped[str] = mapped_column(String(200), nullable=False)
    capacity: Mapped[int] = mapped_column(Integer, nullable=False)
    registered: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    published: Mapped[bool] = mapped_column(Boolean, default=True, index=True, nullable=False)


class Project(Base):
    __tablename__ = "projects"

    slug: Mapped[str] = mapped_column(String(120), primary_key=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    authors: Mapped[str] = mapped_column(String(300), nullable=False)
    path: Mapped[str] = mapped_column(String(30), index=True, nullable=False)
    published: Mapped[bool] = mapped_column(Boolean, default=True, index=True, nullable=False)


class CourseOut(BaseModel):
    slug: str
    title: str
    summary: str
    level: str
    duration_weeks: int
    price_bdt: int
    path: str
    published: bool

    model_config = {"from_attributes": True}

    @classmethod
    def from_model(cls, c: Course) -> "CourseOut":
        return cls(
            slug=c.slug,
            title=c.title,
            summary=c.summary,
            level=c.level,
            duration_weeks=c.duration_weeks,
            price_bdt=c.price_cents // 100,
            path=c.path,
            published=c.published,
        )


class BootcampOut(BaseModel):
    slug: str
    title: str
    summary: str
    duration_weeks: int
    price_bdt: int
    next_cohort: datetime
    seats: int
    published: bool

    model_config = {"from_attributes": True}

    @classmethod
    def from_model(cls, b: Bootcamp) -> "BootcampOut":
        return cls(
            slug=b.slug,
            title=b.title,
            summary=b.summary,
            duration_weeks=b.duration_weeks,
            price_bdt=b.price_cents // 100,
            next_cohort=b.next_cohort,
            seats=b.seats,
            published=b.published,
        )


class EventOut(BaseModel):
    slug: str
    title: str
    summary: str
    starts_at: datetime
    location: str
    capacity: int
    registered: int
    published: bool

    model_config = {"from_attributes": True}


class ProjectOut(BaseModel):
    slug: str
    title: str
    summary: str
    authors: str
    path: str
    published: bool

    model_config = {"from_attributes": True}
