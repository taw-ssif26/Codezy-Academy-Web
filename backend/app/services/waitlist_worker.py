"""Durable, retryable waitlist promotion. Mutations and notification commit together."""
import logging
from datetime import datetime, timezone
from sqlalchemy import delete, select, update, func
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from app.core.database import SessionLocal
from app.modules.catalog import Event
from app.modules.learning import EventRegistration, EventWaitlist, WaitlistPromotionJob
from app.modules.users import User
from app.modules.notifications import Notification

log = logging.getLogger('codezy.waitlist')

def enqueue(db, slug):
    dialect = db.get_bind().dialect.name
    if dialect not in ('postgresql','sqlite'): raise RuntimeError('Unsupported waitlist database')
    insert = pg_insert if dialect == 'postgresql' else sqlite_insert
    db.execute(insert(WaitlistPromotionJob).values(event_slug=slug).on_conflict_do_nothing(index_elements=['event_slug']))

def first_eligible(db,slug):
    return db.scalar(select(EventWaitlist.user_id).join(User,User.id==EventWaitlist.user_id).where(EventWaitlist.event_slug==slug,User.is_active.is_(True),User.email_verified.is_(True)).order_by(EventWaitlist.joined_at,EventWaitlist.user_id).limit(1))

def process_job(slug):
    with SessionLocal() as db:
        # All flows lock users before events. The first candidate is rechecked
        # under the event lock; a changed queue is retried in a later cycle.
        candidate=first_eligible(db,slug)
        user=db.scalar(select(User).where(User.id==candidate).with_for_update().execution_options(populate_existing=True)) if candidate else None
        event=db.scalar(update(Event).where(Event.slug==slug).values(registered=Event.registered).returning(Event))
        if not event:
            db.execute(delete(WaitlistPromotionJob).where(WaitlistPromotionJob.event_slug==slug));db.commit();return
        job=db.get(WaitlistPromotionJob,slug)
        if not job:
            db.rollback();return
        start=event.starts_at
        if start.tzinfo is None: start=start.replace(tzinfo=timezone.utc)
        if not event.published or start<=datetime.now(timezone.utc) or event.registered>=event.capacity:
            db.delete(job);db.commit();return
        current=first_eligible(db,slug)
        if not current:
            db.delete(job);db.commit();return
        if current!=candidate or not user or not user.is_active or not user.email_verified:
            db.rollback();return
        if db.get(EventRegistration,(candidate,slug)):
            # Remove inconsistent duplicate queue entries rather than blocking the queue.
            db.execute(delete(EventWaitlist).where(EventWaitlist.event_slug==slug,EventWaitlist.user_id==candidate));db.commit();return
        removed=db.execute(delete(EventWaitlist).where(EventWaitlist.event_slug==slug,EventWaitlist.user_id==candidate).returning(EventWaitlist.user_id)).first()
        if not removed: db.rollback();return
        db.execute(update(Event).where(Event.slug==slug).values(registered=Event.registered+1))
        db.add(EventRegistration(user_id=candidate,event_slug=slug))
        db.add(Notification(user_id=candidate,kind='event_waitlist_promoted',message=f'Your waitlisted seat for {event.title} is confirmed.',target=f'/events/{slug}'))
        # Keep the job for the next pass; it is removed once there are no
        # available seats or no eligible waiters.
        db.commit()

def process_batch():
    with SessionLocal() as db:
        slugs=list(db.scalars(select(WaitlistPromotionJob.event_slug).order_by(func.random()).limit(100)).all())
    for slug in slugs:
        try: process_job(slug)
        except Exception: log.exception('Waitlist job failed; it will be retried')
