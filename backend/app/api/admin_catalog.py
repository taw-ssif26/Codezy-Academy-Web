"""Administrative catalog editing. Publication is not registration or checkout."""
from datetime import datetime, timezone
from typing import Annotated, Literal
from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator
from sqlalchemy import select,update,func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.errors import ApiError
from app.core.security import require_admin
from app.modules.admin import AdminAudit
from app.modules.catalog import Event, Bootcamp, Project

router=APIRouter(tags=['admin catalog'])
Kind=Literal['events','bootcamps','projects']
Slug=Annotated[str,Field(min_length=1,max_length=120,pattern=r'^[a-z0-9]+(?:-[a-z0-9]+)*$')]
Path=Literal['web','ai','robotics','games','data','automation','creative','math']

class Common(BaseModel):
    model_config=ConfigDict(extra='forbid')
    title:str=Field(min_length=2,max_length=200)
    summary:str=Field(min_length=10,max_length=4000)
    published:bool=False
    @field_validator('title','summary')
    @classmethod
    def not_blank(cls,v,info):
        v=v.strip()
        if len(v)<(2 if info.field_name=='title' else 10): raise ValueError('Text too short.')
        return v
class EventFields(Common):
    starts_at:datetime
    location:str=Field(min_length=1,max_length=200)
    capacity:int=Field(ge=0,le=1000000)
    @field_validator('starts_at')
    @classmethod
    def timezone_required(cls,v):
        if v.tzinfo is None or v.utcoffset() is None: raise ValueError('Time zone required.')
        return v.astimezone(timezone.utc)
    @field_validator('location')
    @classmethod
    def location_valid(cls,v):
        if not v.strip(): raise ValueError('Location required.')
        return v.strip()
class BootcampFields(Common):
    next_cohort:datetime
    duration_weeks:int=Field(ge=1,le=520)
    price_cents:int=Field(ge=0,le=50000000,multiple_of=100)
    seats:int=Field(ge=0,le=1000000)
    @field_validator('next_cohort')
    @classmethod
    def timezone_required(cls,v):
        if v.tzinfo is None or v.utcoffset() is None: raise ValueError('Time zone required.')
        return v.astimezone(timezone.utc)
class ProjectFields(Common):
    authors:str=Field(min_length=1,max_length=300)
    path:Path
    @field_validator('authors')
    @classmethod
    def authors_valid(cls,v):
        if not v.strip(): raise ValueError('Authors required.')
        return v.strip()

MODELS={'events':Event,'bootcamps':Bootcamp,'projects':Project}
SCHEMAS={'events':EventFields,'bootcamps':BootcampFields,'projects':ProjectFields}
FIELDS={'events':('slug','title','summary','starts_at','location','capacity','registered','published'),
        'bootcamps':('slug','title','summary','next_cohort','duration_weeks','price_cents','seats','published'),
        'projects':('slug','title','summary','authors','path','published')}
class CreatePayload(BaseModel):
    model_config=ConfigDict(extra='allow')
    slug:Slug

def values(kind,row):
    result={k:getattr(row,k) for k in FIELDS[kind]}
    for field in ('starts_at','next_cohort'):
        if field in result:
            d=result[field]
            if d.tzinfo is None: d=d.replace(tzinfo=timezone.utc)
            result[field]=d.astimezone(timezone.utc).isoformat()
    return result

def parse(kind,payload):
    try: return SCHEMAS[kind].model_validate(payload).model_dump()
    except ValidationError: raise ApiError(422,'validation_error','Invalid catalog fields. Check dates, required fields and limits.')

@router.get('/admin/catalog/{kind}')
def list_catalog(kind:Kind,limit:int=50,offset:int=0,db:Session=Depends(get_db),admin=Depends(require_admin)):
    if not 1<=limit<=100 or not 0<=offset<=1000000: raise ApiError(422,'validation_error','Invalid pagination.')
    model=MODELS[kind];rows=db.scalars(select(model).order_by(model.title,model.slug).offset(offset).limit(limit+1)).all()
    return {'data':[values(kind,row) for row in rows[:limit]],'pagination':{'limit':limit,'offset':offset,'has_more':len(rows)>limit}}

@router.post('/admin/catalog/{kind}',status_code=201)
def create_catalog(kind:Kind,payload:CreatePayload,db:Session=Depends(get_db),admin=Depends(require_admin)):
    data=payload.model_dump();slug=data.pop('slug');fields=parse(kind,data)
    row=MODELS[kind](slug=slug,**fields);db.add(row)
    if kind=='bootcamps':
        from app.modules.cohorts import Cohort
        db.add(Cohort(bootcamp_slug=slug,starts_at=fields['next_cohort'],seats=fields['seats'],price_cents=fields['price_cents'],published=fields['published']))
    db.add(AdminAudit(actor_id=admin.id,action=f'{kind}_created',target=slug))
    try:db.commit()
    except IntegrityError:
        db.rollback();raise ApiError(409,'duplicate_slug','An item with that slug already exists.')
    return {'data':values(kind,row)}

@router.put('/admin/catalog/{kind}/{slug}')
def update_catalog(kind:Kind,slug:Slug,payload:dict,db:Session=Depends(get_db),admin=Depends(require_admin)):
    fields=parse(kind,payload)
    if kind=='bootcamps':
        db.execute(update(Bootcamp).where(Bootcamp.slug==slug).values(seats=Bootcamp.seats))
    if kind=='events':
        db.execute(update(Event).where(Event.slug==slug).values(registered=Event.registered))
    row=db.scalar(select(MODELS[kind]).where(MODELS[kind].slug==slug).with_for_update().execution_options(populate_existing=True))
    if not row:raise ApiError(404,'not_found','Item not found.')
    if kind=='events' and fields['capacity']<row.registered:
        raise ApiError(409,'capacity_conflict','Capacity cannot be below the existing registered count.')
    if kind=='bootcamps':
        from app.modules.learning import BootcampApplication
        # Check the destination date too: an administrator may move back to
        # a previously used cohort that still has confirmed admissions.
        admitted=db.scalar(select(func.count()).select_from(BootcampApplication).where(BootcampApplication.bootcamp_slug==slug,BootcampApplication.cohort_at==fields['next_cohort'],BootcampApplication.status=='admitted')) or 0
        if admitted:
            if fields['seats']<admitted:raise ApiError(409,'capacity_conflict','Seats cannot be fewer than admitted learners for that cohort.')
            if fields['price_cents']!=0:raise ApiError(409,'price_conflict','A cohort with free admitted learners cannot be changed to paid.')
    if kind=='bootcamps':
        from app.modules.cohorts import Cohort
        # Keep old catalog editing compatible but preserve separate cohort records.
        cohort=db.scalar(select(Cohort).where(Cohort.bootcamp_slug==slug,Cohort.starts_at==fields['next_cohort']))
        if not cohort:
            cohort=Cohort(bootcamp_slug=slug,starts_at=fields['next_cohort'],seats=fields['seats'],price_cents=fields['price_cents'],published=fields['published']);db.add(cohort)
        else:
            cohort.seats=fields['seats'];cohort.price_cents=fields['price_cents']
    for key,value in fields.items():setattr(row,key,value)
    if kind=='events':
        from app.services.waitlist_worker import enqueue
        enqueue(db,slug)
    db.add(AdminAudit(actor_id=admin.id,action=f'{kind}_updated',target=slug));db.commit()
    return {'data':values(kind,row)}

@router.get('/admin/catalog/events/{slug}/registrations')
def list_event_registrations(slug:Slug,limit:int=50,offset:int=0,db:Session=Depends(get_db),admin=Depends(require_admin)):
    from app.modules.users import User
    from app.modules.learning import EventRegistration,EventAttendance
    if not 1<=limit<=100 or not 0<=offset<=1000000:raise ApiError(422,'validation_error','Invalid pagination.')
    if not db.get(Event,slug):raise ApiError(404,'not_found','Event not found.')
    rows=db.execute(select(EventRegistration,User.name,User.email,User.is_active,EventAttendance.attended_at).join(User,User.id==EventRegistration.user_id).outerjoin(EventAttendance,(EventAttendance.user_id==EventRegistration.user_id)&(EventAttendance.event_slug==EventRegistration.event_slug))
        .where(EventRegistration.event_slug==slug).order_by(EventRegistration.created_at,EventRegistration.user_id).offset(offset).limit(limit+1)).all()
    return {'data':[{'user_id':r.user_id,'name':name,'email':email,'is_active':active,'created_at':r.created_at,'attended_at':attended_at} for r,name,email,active,attended_at in rows[:limit]],
            'pagination':{'limit':limit,'offset':offset,'has_more':len(rows)>limit}}


class AttendanceChange(BaseModel):
    model_config=ConfigDict(extra='forbid')
    attended:bool

@router.put('/admin/catalog/events/{slug}/registrations/{user_id}/attendance')
def set_event_attendance(slug:Slug,user_id:str,payload:AttendanceChange,db:Session=Depends(get_db),admin=Depends(require_admin)):
    from app.modules.learning import EventRegistration,EventAttendance
    from sqlalchemy import delete
    # Serialize attendance changes with cancellation for the same event.
    locked=db.execute(update(Event).where(Event.slug==slug).values(registered=Event.registered).returning(Event.slug)).first()
    if not locked:raise ApiError(404,'not_found','Event not found.')
    reservation=db.get(EventRegistration,(user_id,slug))
    record=db.get(EventAttendance,(user_id,slug))
    if payload.attended:
        if not reservation:raise ApiError(404,'not_found','Confirmed reservation not found.')
        if not record:
            record=EventAttendance(user_id=user_id,event_slug=slug,attended_at=datetime.now(timezone.utc));db.add(record)
        attended_at=record.attended_at
    else:
        if not record:raise ApiError(404,'not_found','Attendance record not found.')
        db.delete(record);attended_at=None
    db.add(AdminAudit(actor_id=admin.id,action='event_attendance_marked' if payload.attended else 'event_attendance_removed',target=f'{user_id}/{slug}'[:120]));db.commit()
    return {'data':{'user_id':user_id,'attended_at':attended_at}}

@router.get('/admin/catalog/events/{slug}/attendance-history')
def event_attendance_history(slug:Slug,limit:int=50,offset:int=0,db:Session=Depends(get_db),admin=Depends(require_admin)):
    from app.modules.users import User
    from app.modules.learning import EventAttendance,EventRegistration
    if not 1<=limit<=100 or not 0<=offset<=1000000:raise ApiError(422,'validation_error','Invalid pagination.')
    if not db.get(Event,slug):raise ApiError(404,'not_found','Event not found.')
    rows=db.execute(select(EventAttendance,User.name,User.email,EventRegistration.user_id).join(User,User.id==EventAttendance.user_id).outerjoin(EventRegistration,(EventRegistration.user_id==EventAttendance.user_id)&(EventRegistration.event_slug==EventAttendance.event_slug)).where(EventAttendance.event_slug==slug).order_by(EventAttendance.attended_at,EventAttendance.user_id).offset(offset).limit(limit+1)).all()
    return {'data':[{'user_id':r.user_id,'name':name,'email':email,'attended_at':r.attended_at,'currently_registered':reg is not None} for r,name,email,reg in rows[:limit]],'pagination':{'limit':limit,'offset':offset,'has_more':len(rows)>limit}}

@router.get('/admin/catalog/bootcamps/{slug}/courses')
def bootcamp_courses(slug:Slug,db:Session=Depends(get_db),admin=Depends(require_admin)):
    from app.modules.learning import BootcampCourse
    from app.modules.catalog import Course
    if not db.get(Bootcamp,slug):raise ApiError(404,'not_found','Bootcamp not found.')
    rows=db.execute(select(Course.slug,Course.title,Course.price_cents,Course.published).join(BootcampCourse,BootcampCourse.course_slug==Course.slug).where(BootcampCourse.bootcamp_slug==slug).order_by(Course.title,Course.slug)).all()
    return {'data':[{'slug':course,'title':title,'price_cents':price,'published':published} for course,title,price,published in rows]}

@router.put('/admin/catalog/bootcamps/{slug}/courses/{course_slug}')
def link_bootcamp_course(slug:Slug,course_slug:Slug,db:Session=Depends(get_db),admin=Depends(require_admin)):
    from app.modules.learning import BootcampCourse
    from app.modules.catalog import Course
    if not db.get(Bootcamp,slug) or not db.get(Course,course_slug):raise ApiError(404,'not_found','Bootcamp or course not found.')
    existing=db.get(BootcampCourse,(slug,course_slug))
    if existing:return {'data':{'linked':True,'created':False}}
    db.add(BootcampCourse(bootcamp_slug=slug,course_slug=course_slug));db.add(AdminAudit(actor_id=admin.id,action='bootcamp_course_linked',target=f'{slug}/{course_slug}'[:120]))
    try:db.commit()
    except IntegrityError:
        db.rollback()
        if db.get(BootcampCourse,(slug,course_slug)):return {'data':{'linked':True,'created':False}}
        raise
    return {'data':{'linked':True,'created':True}}

@router.delete('/admin/catalog/bootcamps/{slug}/courses/{course_slug}')
def unlink_bootcamp_course(slug:Slug,course_slug:Slug,db:Session=Depends(get_db),admin=Depends(require_admin)):
    from sqlalchemy import delete
    from app.modules.learning import BootcampCourse
    if not db.get(Bootcamp,slug):raise ApiError(404,'not_found','Bootcamp not found.')
    removed=db.execute(delete(BootcampCourse).where(BootcampCourse.bootcamp_slug==slug,BootcampCourse.course_slug==course_slug).returning(BootcampCourse.course_slug)).first()
    if removed:db.add(AdminAudit(actor_id=admin.id,action='bootcamp_course_unlinked',target=f'{slug}/{course_slug}'[:120]))
    db.commit();return {'data':{'linked':False,'removed':bool(removed)}}
