"""Free event reservations and a FIFO waitlist."""
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Request, Query
from sqlalchemy import select, update, delete, exists, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.errors import ApiError
from app.core.rate_limit import limit_auth
from app.core.security import get_current_user, require_admin
from app.modules.catalog import Event
from app.modules.learning import EventRegistration,EventWaitlist
from app.modules.users import User
from app.modules.admin import AdminAudit
from app.api.notifications import notify

router=APIRouter(tags=['event registrations'])

@router.get('/me/events')
def my_events(limit:int=Query(20,ge=1,le=100),offset:int=Query(0,ge=0,le=1000000),user=Depends(get_current_user),db:Session=Depends(get_db)):
    registered=exists(select(EventRegistration.user_id).where(EventRegistration.user_id==user.id,EventRegistration.event_slug==Event.slug))
    waiting=exists(select(EventWaitlist.user_id).where(EventWaitlist.user_id==user.id,EventWaitlist.event_slug==Event.slug))
    rows=db.execute(select(Event,registered.label('registered'),waiting.label('waitlisted')).where(or_(registered,waiting)).order_by(Event.starts_at.desc(),Event.slug).offset(offset).limit(limit+1)).all()
    return {'data':[{'slug':e.slug,'title':e.title,'starts_at':e.starts_at.isoformat() if e.starts_at.tzinfo else e.starts_at.replace(tzinfo=timezone.utc).isoformat(),'location':e.location,'published':e.published,'registered':r,'waitlisted':w} for e,r,w in rows[:limit]],'pagination':{'limit':limit,'offset':offset,'has_more':len(rows)>limit}}

@router.get('/events/{slug}/registration')
def registration_status(slug:str,user=Depends(get_current_user),db:Session=Depends(get_db)):
    if not db.get(Event,slug): raise ApiError(404,'not_found','Event not found.')
    return {'data':{'registered':db.get(EventRegistration,(user.id,slug)) is not None,'waitlisted':db.get(EventWaitlist,(user.id,slug)) is not None}}

@router.post('/events/{slug}/registration')
def register(slug:str,request:Request,user=Depends(get_current_user),db:Session=Depends(get_db)):
    limit_auth(request,db,'event_registration',user.id)
    locked=db.scalar(select(User).where(User.id==user.id).with_for_update().execution_options(populate_existing=True))
    if not locked or not locked.is_active or not locked.email_verified: raise ApiError(401,'unauthorized','Sign in required.')
    # Lock the event first so waitlist and seat decisions share one transaction.
    locked_event=db.execute(update(Event).where(Event.slug==slug).values(registered=Event.registered).returning(Event.slug)).first()
    if not locked_event:raise ApiError(404,'not_found','Event not found.')
    event=db.scalar(select(Event).where(Event.slug==slug).execution_options(populate_existing=True))
    existing=db.get(EventRegistration,(user.id,slug))
    if existing: return {'data':{'registered':True,'created':False}}
    now=datetime.now(timezone.utc);starts=event.starts_at
    if starts.tzinfo is None:starts=starts.replace(tzinfo=timezone.utc)
    if not event.published:raise ApiError(404,'not_found','Event not found.')
    if starts<=now:raise ApiError(409,'registration_unavailable','Registration has closed.')
    if _first_eligible(db,slug):
        raise ApiError(409,'waitlist_priority','Seats are offered to the waitlist first. Join the waitlist if you have not already.')
    if event.registered>=event.capacity:
        raise ApiError(409,'registration_unavailable','Event is full. You may join the waitlist.')
    db.execute(update(Event).where(Event.slug==slug).values(registered=Event.registered+1))
    db.add(EventRegistration(user_id=user.id,event_slug=slug))
    try:db.commit()
    except IntegrityError:
        db.rollback()
        if db.get(EventRegistration,(user.id,slug)):return {'data':{'registered':True,'created':False}}
        raise
    return {'data':{'registered':True,'created':True}}

@router.delete('/events/{slug}/registration')
def cancel(slug:str,request:Request,user=Depends(get_current_user),db:Session=Depends(get_db)):
    limit_auth(request,db,'event_registration',user.id)
    locked=db.scalar(select(User).where(User.id==user.id).with_for_update().execution_options(populate_existing=True))
    if not locked or not locked.is_active or not locked.email_verified: raise ApiError(401,'unauthorized','Sign in required.')
    # Acquire the event write lock before the reservation lock in every path.
    event=db.execute(update(Event).where(Event.slug==slug).values(registered=Event.registered).returning(Event.slug)).first()
    if not event:raise ApiError(404,'not_found','Event not found.')
    removed=db.execute(delete(EventRegistration).where(EventRegistration.user_id==user.id,EventRegistration.event_slug==slug).returning(EventRegistration.user_id)).first()
    if removed:
        db.execute(update(Event).where(Event.slug==slug,Event.registered>0).values(registered=Event.registered-1))
        from app.services.waitlist_worker import enqueue
        enqueue(db,slug)
    db.commit()
    return {'data':{'registered':False,'cancelled':bool(removed)}}


def _locked_user(db,user):
    row=db.scalar(select(User).where(User.id==user.id).with_for_update().execution_options(populate_existing=True))
    if not row or not row.is_active or not row.email_verified:raise ApiError(401,'unauthorized','Sign in required.')
    return row

def _event_lock(db,slug):
    if not db.execute(update(Event).where(Event.slug==slug).values(registered=Event.registered).returning(Event.slug)).first():
        raise ApiError(404,'not_found','Event not found.')
    return db.scalar(select(Event).where(Event.slug==slug).execution_options(populate_existing=True))

def _is_future(event):
    start=event.starts_at
    if start.tzinfo is None:start=start.replace(tzinfo=timezone.utc)
    return start>datetime.now(timezone.utc)

@router.post('/events/{slug}/waitlist')
def join_waitlist(slug:str,request:Request,user=Depends(get_current_user),db:Session=Depends(get_db)):
    limit_auth(request,db,'event_registration',user.id);_locked_user(db,user);event=_event_lock(db,slug)
    if not event.published:raise ApiError(404,'not_found','Event not found.')
    if not _is_future(event):raise ApiError(409,'registration_unavailable','Registration has closed.')
    if db.get(EventRegistration,(user.id,slug)):raise ApiError(409,'already_registered','You already have a confirmed seat.')
    if db.get(EventWaitlist,(user.id,slug)):return {'data':{'waitlisted':True,'created':False}}
    waiting=_first_eligible(db,slug)
    if not waiting and event.registered<event.capacity:raise ApiError(409,'seat_available','Seats are available. Reserve a seat instead.')
    db.add(EventWaitlist(user_id=user.id,event_slug=slug));db.commit()
    return {'data':{'waitlisted':True,'created':True}}

@router.delete('/events/{slug}/waitlist')
def leave_waitlist(slug:str,request:Request,user=Depends(get_current_user),db:Session=Depends(get_db)):
    limit_auth(request,db,'event_registration',user.id);_locked_user(db,user);_event_lock(db,slug)
    removed=db.execute(delete(EventWaitlist).where(EventWaitlist.user_id==user.id,EventWaitlist.event_slug==slug).returning(EventWaitlist.user_id)).first();db.commit()
    return {'data':{'waitlisted':False,'removed':bool(removed)}}

@router.get('/admin/catalog/events/{slug}/waitlist')
def admin_waitlist(slug:str,limit:int=50,offset:int=0,db:Session=Depends(get_db),admin=Depends(require_admin)):
    if not 1<=limit<=100 or not 0<=offset<=1000000:raise ApiError(422,'validation_error','Invalid pagination.')
    if not db.get(Event,slug):raise ApiError(404,'not_found','Event not found.')
    rows=db.execute(select(EventWaitlist,User.name,User.email,User.is_active,User.email_verified).join(User,User.id==EventWaitlist.user_id).where(EventWaitlist.event_slug==slug).order_by(EventWaitlist.joined_at,EventWaitlist.user_id).offset(offset).limit(limit+1)).all()
    return {'data':[{'user_id':w.user_id,'name':name,'email':email,'joined_at':w.joined_at,'eligible':active and verified} for w,name,email,active,verified in rows[:limit]],'pagination':{'limit':limit,'offset':offset,'has_more':len(rows)>limit}}

def _first_eligible(db,slug):
    return db.scalar(select(EventWaitlist.user_id).join(User,User.id==EventWaitlist.user_id).where(EventWaitlist.event_slug==slug,User.is_active.is_(True),User.email_verified.is_(True)).order_by(EventWaitlist.joined_at,EventWaitlist.user_id).limit(1))

@router.post('/admin/catalog/events/{slug}/waitlist/promote')
def promote_waitlist(slug:str,db:Session=Depends(get_db),admin=Depends(require_admin)):
    candidate=_first_eligible(db,slug)
    if not candidate:raise ApiError(409,'waitlist_empty','No eligible people are waiting.')
    # Match user -> event lock order used by account deletion and reservations.
    user=db.scalar(select(User).where(User.id==candidate).with_for_update().execution_options(populate_existing=True))
    event=_event_lock(db,slug)
    if not user or not user.is_active or not user.email_verified or _first_eligible(db,slug)!=candidate:
        raise ApiError(409,'waitlist_changed','Waitlist changed; refresh and retry.')
    if not event.published or not _is_future(event):raise ApiError(409,'registration_unavailable','Event is not open for registrations.')
    if event.registered>=event.capacity:raise ApiError(409,'event_full','No seat is available.')
    if db.get(EventRegistration,(candidate,slug)):raise ApiError(409,'waitlist_changed','Waitlist changed; refresh and retry.')
    removed=db.execute(delete(EventWaitlist).where(EventWaitlist.user_id==candidate,EventWaitlist.event_slug==slug).returning(EventWaitlist.user_id)).first()
    if not removed:raise ApiError(409,'waitlist_changed','Waitlist changed; refresh and retry.')
    db.execute(update(Event).where(Event.slug==slug).values(registered=Event.registered+1));db.add(EventRegistration(user_id=candidate,event_slug=slug))
    notify(db,candidate,'event_waitlist_promoted',f'Your waitlisted seat for {event.title} is confirmed.',f'/events/{slug}')
    db.add(AdminAudit(actor_id=admin.id,action='event_waitlist_promoted',target=f'{candidate}/{slug}'[:120]));db.commit()
    return {'data':{'promoted':True,'user_id':candidate}}
