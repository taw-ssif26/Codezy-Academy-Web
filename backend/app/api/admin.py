"""Admin overview and safe, independent provider preferences.

Preferences are not integration readiness. Checkout remains unavailable until
actual provider integrations are implemented and verified.
"""
from datetime import datetime, timezone
from typing import Literal
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import func, select, or_
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.core.errors import ApiError
from app.core.database import get_db
from app.core.security import require_admin, verify_password
from app.core.rate_limit import limit_auth
from app.core.credential_vault import encrypt_config
from app.modules.admin import AdminAudit, PaymentSetting, ProviderCredentials
from app.modules.catalog import Course
from app.modules.learning import Enrollment, Lesson
from app.modules.users import User

router = APIRouter(tags=['admin'])
PROVIDERS = ('bkash', 'sslcommerz')

class ProviderChange(BaseModel):
    model_config = ConfigDict(extra='forbid')
    enabled: bool

def provider_status(db):
    settings={row.provider: row.enabled for row in db.scalars(select(PaymentSetting)).all()}
    configured=set(db.scalars(select(ProviderCredentials.provider)).all())
    return [{'provider': p, 'enabled': settings.get(p, False), 'configured': p in configured, 'operational': False,
             'reason': 'Integration and merchant verification are not complete; checkout is unavailable.'} for p in PROVIDERS]

@router.get('/admin/access')
def admin_access(admin=Depends(require_admin)):
    return {'data': {'authorized': True}}

@router.get('/admin/overview')
def overview(db:Session=Depends(get_db), admin=Depends(require_admin)):
    count=lambda model: db.scalar(select(func.count()).select_from(model)) or 0
    return {'data':{'learners':db.scalar(select(func.count()).select_from(User).where(User.role=='student')) or 0,
                    'courses':count(Course),'enrollments':count(Enrollment),'lessons':count(Lesson),
                    'providers':provider_status(db)}}

@router.get('/admin/payment-providers')
def payment_providers(db:Session=Depends(get_db), admin=Depends(require_admin)):
    return {'data':provider_status(db)}

@router.put('/admin/payment-providers/{provider}')
def update_provider(provider:Literal['bkash','sslcommerz'], payload:ProviderChange, db:Session=Depends(get_db), admin=Depends(require_admin)):
    row=db.get(PaymentSetting,provider)
    if row is None:
        row=PaymentSetting(provider=provider,enabled=payload.enabled,updated_at=datetime.now(timezone.utc));db.add(row)
    else:
        row.enabled=payload.enabled;row.updated_at=datetime.now(timezone.utc)
    db.add(AdminAudit(actor_id=admin.id, action='payment_preference_enabled' if payload.enabled else 'payment_preference_disabled',target=provider))
    db.commit()
    return {'data':provider_status(db)}

@router.get('/admin/courses')
def admin_courses(db:Session=Depends(get_db), admin=Depends(require_admin)):
    rows=db.scalars(select(Course).order_by(Course.title).limit(200)).all()
    return {'data':[{'slug':c.slug,'title':c.title,'published':c.published} for c in rows]}

@router.get('/admin/courses/{slug}/lessons')
def admin_lessons(slug:str,db:Session=Depends(get_db),admin=Depends(require_admin)):
    rows=db.scalars(select(Lesson).where(Lesson.course_slug==slug).order_by(Lesson.position,Lesson.title).limit(200)).all()
    return {'data':[{'slug':l.slug,'title':l.title,'published':l.published} for l in rows]}


class CourseFields(BaseModel):
    model_config = ConfigDict(extra='forbid')
    title: str = Field(min_length=2, max_length=200)
    summary: str = Field(min_length=10, max_length=4000)
    level: Literal['Beginner','Intermediate','Advanced']
    duration_weeks: int = Field(ge=1, le=520)
    price_cents: int = Field(ge=0, le=50000000)
    path: Literal['web','ai','robotics','games','data','automation','creative','math']
    published: bool = False

    @field_validator('title','summary')
    @classmethod
    def not_blank(cls, value: str) -> str:
        if not value.strip(): raise ValueError('Cannot be blank')
        return value.strip()

class CourseCreate(CourseFields):
    slug: str = Field(min_length=1, max_length=120, pattern=r'^[a-z0-9]+(?:-[a-z0-9]+)*$')


def course_data(c):
    return {'slug':c.slug,'title':c.title,'summary':c.summary,'level':c.level,
            'duration_weeks':c.duration_weeks,'price_cents':c.price_cents,'path':c.path,'published':c.published}

@router.get('/admin/courses/{slug}')
def get_course_admin(slug:str, db:Session=Depends(get_db), admin=Depends(require_admin)):
    course=db.get(Course,slug)
    if not course: raise ApiError(404,'not_found','Course not found.')
    return {'data':course_data(course)}

@router.post('/admin/courses',status_code=201)
def add_course(payload:CourseCreate, db:Session=Depends(get_db), admin=Depends(require_admin)):
    course=Course(**payload.model_dump());db.add(course)
    db.add(AdminAudit(actor_id=admin.id,action='course_created',target=course.slug))
    try: db.commit()
    except IntegrityError:
        db.rollback();raise ApiError(409,'duplicate_course','A course with that slug already exists.')
    return {'data':course_data(course)}

@router.put('/admin/courses/{slug}')
def update_course(slug:str,payload:CourseFields,db:Session=Depends(get_db),admin=Depends(require_admin)):
    course=db.scalar(select(Course).where(Course.slug==slug).with_for_update())
    if not course: raise ApiError(404,'not_found','Course not found.')
    for k,v in payload.model_dump().items(): setattr(course,k,v)
    db.add(AdminAudit(actor_id=admin.id,action='course_updated',target=slug));db.commit()
    return {'data':course_data(course)}

@router.get('/admin/courses/{slug}/lessons/{lesson_slug}')
def get_lesson_admin(slug:str,lesson_slug:str,db:Session=Depends(get_db),admin=Depends(require_admin)):
    lesson=db.scalar(select(Lesson).where(Lesson.course_slug==slug,Lesson.slug==lesson_slug))
    if not lesson: raise ApiError(404,'not_found','Lesson not found.')
    return {'data':{'slug':lesson.slug,'title':lesson.title,'body':lesson.body,'position':lesson.position,'published':lesson.published}}

class LessonFields(BaseModel):
    model_config = ConfigDict(extra='forbid')
    title:str=Field(min_length=1,max_length=200)
    body:str=Field(min_length=1,max_length=30000)
    position:int=Field(ge=0,le=10000)
    published:bool=False

@router.put('/admin/courses/{slug}/lessons/{lesson_slug}')
def update_lesson_admin(slug:str,lesson_slug:str,payload:LessonFields,db:Session=Depends(get_db),admin=Depends(require_admin)):
    lesson=db.scalar(select(Lesson).where(Lesson.course_slug==slug,Lesson.slug==lesson_slug).with_for_update())
    if not lesson: raise ApiError(404,'not_found','Lesson not found.')
    for k,v in payload.model_dump().items(): setattr(lesson,k,v)
    db.add(AdminAudit(actor_id=admin.id,action='lesson_updated',target=f'{slug}/{lesson_slug}'[:120]));db.commit()
    return {'data':{'slug':lesson.slug,'title':lesson.title,'published':lesson.published}}


class MerchantCredentials(BaseModel):
    model_config=ConfigDict(extra='forbid')
    admin_password:str=Field(min_length=1,max_length=128,repr=False)
    environment:Literal['sandbox','live']='sandbox'
    store_id:str=Field(default='',max_length=200,repr=False)
    store_password:str=Field(default='',max_length=200,repr=False)
    app_key:str=Field(default='',max_length=200,repr=False)
    app_secret:str=Field(default='',max_length=200,repr=False)
    username:str=Field(default='',max_length=200,repr=False)
    password:str=Field(default='',max_length=200,repr=False)

@router.put('/admin/payment-providers/{provider}/credentials')
def save_credentials(provider:Literal['bkash','sslcommerz'],payload:MerchantCredentials,request:Request,db:Session=Depends(get_db),admin=Depends(require_admin)):
    limit_auth(request,db,'admin_credentials',admin.id)
    if not verify_password(payload.admin_password,admin.password_hash):
        raise ApiError(401,'invalid_credentials','Incorrect administrator password.')
    names=('store_id','store_password') if provider=='sslcommerz' else ('app_key','app_secret','username','password')
    config={'environment':payload.environment,**{n:getattr(payload,n).strip() for n in names}}
    if not all(config[n] for n in names):
        raise ApiError(422,'invalid_credentials','All provider credential fields are required.')
    encrypted=encrypt_config(provider,config)
    row=db.get(ProviderCredentials,provider)
    if row is None: db.add(ProviderCredentials(provider=provider,encrypted_config=encrypted,updated_at=datetime.now(timezone.utc)))
    else: row.encrypted_config=encrypted;row.updated_at=datetime.now(timezone.utc)
    setting=db.get(PaymentSetting,provider)
    if setting: setting.enabled=False
    db.add(AdminAudit(actor_id=admin.id,action='provider_credentials_updated',target=provider))
    db.commit()
    return {'data':{'provider':provider,'configured':True,'operational':False}}

class LearnerStatusChange(BaseModel):
    model_config=ConfigDict(extra='forbid')
    is_active:bool

@router.get('/admin/learners')
def list_learners(limit:int=50,offset:int=0,q:str='',db:Session=Depends(get_db),admin=Depends(require_admin)):
    if limit<1 or limit>100 or offset<0 or offset>1000000 or len(q)>120:
        raise ApiError(422,'validation_error','Invalid search or pagination.')
    query=select(User).where(User.role=='student')
    term=q.strip()
    if term:
        # Escape wildcard characters so searches are literal, not patterns.
        escaped=term.replace('\\','\\\\').replace('%','\\%').replace('_','\\_')
        pattern=f'%{escaped}%'
        query=query.where(or_(User.name.ilike(pattern,escape='\\'),User.email.ilike(pattern,escape='\\')))
    users=db.scalars(query.order_by(User.created_at.desc(),User.id).offset(offset).limit(limit+1)).all()
    has_more=len(users)>limit
    return {'data':[{'id':u.id,'name':u.name,'email':u.email,'email_verified':u.email_verified,'is_active':u.is_active} for u in users[:limit]],
            'pagination':{'limit':limit,'offset':offset,'has_more':has_more}}

@router.put('/admin/learners/{user_id}/status')
def set_learner_status(user_id:str,payload:LearnerStatusChange,db:Session=Depends(get_db),admin=Depends(require_admin)):
    from app.modules.users import AuthSession
    from sqlalchemy import update
    user=db.scalar(select(User).where(User.id==user_id,User.role=='student').with_for_update())
    if not user: raise ApiError(404,'not_found','Learner not found.')
    user.is_active=payload.is_active
    if not payload.is_active:
        db.execute(update(AuthSession).where(AuthSession.user_id==user.id,AuthSession.revoked_at.is_(None)).values(revoked_at=datetime.now(timezone.utc)))
    else:
        from app.modules.learning import EventWaitlist
        from app.modules.catalog import Event
        from app.services.waitlist_worker import enqueue
        slugs=db.scalars(select(EventWaitlist.event_slug).where(EventWaitlist.user_id==user.id).order_by(EventWaitlist.event_slug)).all()
        for slug in slugs:
            db.execute(update(Event).where(Event.slug==slug).values(registered=Event.registered))
            enqueue(db,slug)
    db.add(AdminAudit(actor_id=admin.id,action='learner_activated' if payload.is_active else 'learner_deactivated',target=user.id))
    db.commit()
    return {'data':{'id':user.id,'is_active':user.is_active}}

@router.get('/admin/audit-log')
def list_audit_log(limit:int=50,offset:int=0,db:Session=Depends(get_db),admin=Depends(require_admin)):
    if limit<1 or limit>100 or offset<0 or offset>1000000:
        raise ApiError(422,'validation_error','Invalid pagination.')
    rows=db.execute(select(AdminAudit,User.email).join(User,User.id==AdminAudit.actor_id)
                    .order_by(AdminAudit.created_at.desc(),AdminAudit.id.desc()).offset(offset).limit(limit+1)).all()
    return {'data':[{'id':record.id,'actor':email,'action':record.action,'target':record.target,'created_at':record.created_at} for record,email in rows[:limit]],
            'pagination':{'limit':limit,'offset':offset,'has_more':len(rows)>limit}}

@router.get('/admin/analytics')
def analytics(db:Session=Depends(get_db),admin=Depends(require_admin)):
    """Current recorded totals only; never infer revenue or completion certificates."""
    from app.modules.learning import LessonCompletion,EventRegistration,EventAttendance,EventWaitlist,BootcampApplication
    from app.modules.catalog import Event,Bootcamp
    def count(model,*conditions):
        return db.scalar(select(func.count()).select_from(model).where(*conditions)) or 0
    return {'data':{
        'learners':count(User,User.role=='student'), 'active_learners':count(User,User.role=='student',User.is_active.is_(True)),
        'published_courses':count(Course,Course.published.is_(True)), 'direct_enrollments':count(Enrollment),
        'published_lessons':count(Lesson,Lesson.published.is_(True)), 'lesson_completions':count(LessonCompletion),
        'published_events':count(Event,Event.published.is_(True)), 'event_reservations':count(EventRegistration),
        'event_waitlist_places':count(EventWaitlist), 'attendance_records':count(EventAttendance),
        'published_bootcamps':count(Bootcamp,Bootcamp.published.is_(True)), 'bootcamp_applications':count(BootcampApplication),
        'bootcamp_admissions':count(BootcampApplication,BootcampApplication.status=='admitted'),
    }}

class DuplicateCourseInput(BaseModel):
    model_config=ConfigDict(extra='forbid')
    slug:str=Field(min_length=1,max_length=120,pattern=r'^[a-z0-9]+(?:-[a-z0-9]+)*$')
    title:str=Field(min_length=2,max_length=200)
    @field_validator('title')
    @classmethod
    def valid_title(cls,value):
        value=value.strip()
        if len(value)<2: raise ValueError('Title is too short.')
        return value

@router.post('/admin/courses/{slug}/duplicate',status_code=201)
def duplicate_course(slug:str,payload:DuplicateCourseInput,db:Session=Depends(get_db),admin=Depends(require_admin)):
    source=db.scalar(select(Course).where(Course.slug==slug).with_for_update())
    if not source:raise ApiError(404,'not_found','Course not found.')
    lessons=db.scalars(select(Lesson).where(Lesson.course_slug==slug).order_by(Lesson.position,Lesson.slug).limit(1001)).all()
    if len(lessons)>1000:raise ApiError(409,'course_too_large','This course has too many lessons to duplicate at once.')
    copy=Course(slug=payload.slug,title=payload.title,summary=source.summary,level=source.level,duration_weeks=source.duration_weeks,price_cents=source.price_cents,path=source.path,published=False)
    db.add(copy)
    for lesson in lessons:
        db.add(Lesson(course_slug=payload.slug,slug=lesson.slug,title=lesson.title,body=lesson.body,position=lesson.position,published=False))
    db.add(AdminAudit(actor_id=admin.id,action='course_duplicated',target=payload.slug))
    try: db.commit()
    except IntegrityError:
        db.rollback();raise ApiError(409,'duplicate_course','A course with that slug already exists.')
    return {'data':{**course_data(copy),'copied_lessons':len(lessons)}}

@router.get('/admin/learners/{user_id}')
def learner_details(user_id:str,db:Session=Depends(get_db),admin=Depends(require_admin)):
    from app.modules.learning import EventRegistration,EventWaitlist,BootcampApplication,LessonCompletion
    from app.modules.project_submissions import ProjectSubmission
    learner=db.scalar(select(User).where(User.id==user_id,User.role=='student'))
    if not learner:raise ApiError(404,'not_found','Learner not found.')
    def count(model):return db.scalar(select(func.count()).select_from(model).where(model.user_id==user_id)) or 0
    return {'data':{'id':learner.id,'name':learner.name,'email':learner.email,'email_verified':learner.email_verified,'is_active':learner.is_active,
        'created_at':learner.created_at.isoformat(),'bio':learner.bio,'location':learner.location,'interests':learner.interests,
        'direct_enrollments':count(Enrollment),'lesson_completions':count(LessonCompletion),'event_reservations':count(EventRegistration),
        'waitlist_places':count(EventWaitlist),'bootcamp_applications':count(BootcampApplication),'project_submissions':count(ProjectSubmission)}}
