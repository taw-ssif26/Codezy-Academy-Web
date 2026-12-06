"""Bootcamp applications and capacity-limited admission to free cohorts."""
from datetime import datetime,timezone
from typing import Literal
from fastapi import APIRouter,Depends,Request
from pydantic import BaseModel,ConfigDict,Field,field_validator
from sqlalchemy import select,update,func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.errors import ApiError
from app.core.rate_limit import limit_auth
from app.core.security import get_current_user,require_admin
from app.modules.catalog import Bootcamp
from app.modules.cohorts import Cohort
from app.modules.learning import BootcampApplication
from app.modules.users import User
from app.modules.admin import AdminAudit
from app.api.notifications import notify

router=APIRouter(tags=['bootcamp applications'])
class ApplicationInput(BaseModel):
    model_config=ConfigDict(extra='forbid')
    motivation:str=Field(min_length=20,max_length=2000)
    @field_validator('motivation')
    @classmethod
    def valid_text(cls,v):
        v=v.strip()
        if len(v)<20:raise ValueError('Please provide at least 20 characters.')
        return v
class ReviewInput(BaseModel):
    model_config=ConfigDict(extra='forbid')
    status:Literal['submitted','shortlisted','declined','admitted']

def utc(value):
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)

def own_data(a):
    return {'id':a.id,'bootcamp_slug':a.bootcamp_slug,'cohort_at':utc(a.cohort_at).isoformat(),'motivation':a.motivation,'status':a.status,'created_at':utc(a.created_at).isoformat(),'updated_at':utc(a.updated_at).isoformat()}

def locked_user(db,user):
    u=db.scalar(select(User).where(User.id==user.id).with_for_update().execution_options(populate_existing=True))
    if not u or not u.is_active or not u.email_verified:raise ApiError(401,'unauthorized','Sign in required.')
    return u

@router.get('/bootcamps/{slug}/application')
def my_application(slug:str,user=Depends(get_current_user),db:Session=Depends(get_db)):
    camp=db.get(Bootcamp,slug)
    if not camp or not camp.published:raise ApiError(404,'not_found','Bootcamp not found.')
    row=db.scalar(select(BootcampApplication).where(BootcampApplication.user_id==user.id,BootcampApplication.bootcamp_slug==slug,BootcampApplication.cohort_at==camp.next_cohort))
    return {'data':own_data(row) if row else None}

@router.post('/bootcamps/{slug}/application',status_code=201)
def apply(slug:str,payload:ApplicationInput,request:Request,user=Depends(get_current_user),db:Session=Depends(get_db)):
    limit_auth(request,db,'bootcamp_application',user.id);locked_user(db,user)
    db.execute(update(Bootcamp).where(Bootcamp.slug==slug).values(seats=Bootcamp.seats))
    camp=db.scalar(select(Bootcamp).where(Bootcamp.slug==slug).with_for_update().execution_options(populate_existing=True))
    if not camp or not camp.published:raise ApiError(404,'not_found','Bootcamp not found.')
    current=db.scalar(select(Cohort).where(Cohort.bootcamp_slug==slug,Cohort.starts_at==camp.next_cohort))
    if current and not current.published:raise ApiError(409,'applications_closed','This cohort is not published.')
    if utc(camp.next_cohort)<=datetime.now(timezone.utc):raise ApiError(409,'applications_closed','This cohort has already started.')
    existing=db.scalar(select(BootcampApplication).where(BootcampApplication.user_id==user.id,BootcampApplication.bootcamp_slug==slug,BootcampApplication.cohort_at==camp.next_cohort).with_for_update())
    if existing:
        if existing.status!='withdrawn':raise ApiError(409,'already_applied','An application already exists for this cohort.')
        existing.status='submitted';existing.admission_basis=None;existing.motivation=payload.motivation;existing.updated_at=datetime.now(timezone.utc);row=existing
    else:
        row=BootcampApplication(user_id=user.id,bootcamp_slug=slug,cohort_at=camp.next_cohort,motivation=payload.motivation,status='submitted');db.add(row)
    try:db.commit()
    except IntegrityError:
        db.rollback();raise ApiError(409,'already_applied','An application already exists for this cohort.')
    return {'data':own_data(row)}

@router.delete('/bootcamps/{slug}/application')
def withdraw(slug:str,request:Request,user=Depends(get_current_user),db:Session=Depends(get_db)):
    limit_auth(request,db,'bootcamp_application',user.id);locked_user(db,user)
    camp=db.scalar(select(Bootcamp).where(Bootcamp.slug==slug).with_for_update())
    if not camp:raise ApiError(404,'not_found','Bootcamp not found.')
    row=db.scalar(select(BootcampApplication).where(BootcampApplication.user_id==user.id,BootcampApplication.bootcamp_slug==slug,BootcampApplication.cohort_at==camp.next_cohort).with_for_update())
    if not row:raise ApiError(404,'not_found','Application not found for the current cohort.')
    row.status='withdrawn';row.admission_basis=None;row.updated_at=datetime.now(timezone.utc);db.commit()
    return {'data':own_data(row)}

@router.get('/admin/catalog/bootcamps/{slug}/applications')
def list_applications(slug:str,limit:int=50,offset:int=0,db:Session=Depends(get_db),admin=Depends(require_admin)):
    if not 1<=limit<=100 or not 0<=offset<=1000000:raise ApiError(422,'validation_error','Invalid pagination.')
    if not db.get(Bootcamp,slug):raise ApiError(404,'not_found','Bootcamp not found.')
    rows=db.execute(select(BootcampApplication,User.name,User.email,User.is_active).join(User,User.id==BootcampApplication.user_id)
        .where(BootcampApplication.bootcamp_slug==slug).order_by(BootcampApplication.created_at.desc(),BootcampApplication.id).offset(offset).limit(limit+1)).all()
    return {'data':[{**own_data(a),'name':name,'email':email,'is_active':active} for a,name,email,active in rows[:limit]],'pagination':{'limit':limit,'offset':offset,'has_more':len(rows)>limit}}

@router.put('/admin/catalog/bootcamps/{slug}/applications/{application_id}')
def review_application(slug:str,application_id:str,payload:ReviewInput,db:Session=Depends(get_db),admin=Depends(require_admin)):
    # Lock the applicant before the cohort, matching account deletion ordering.
    candidate=db.scalar(select(BootcampApplication).where(BootcampApplication.id==application_id,BootcampApplication.bootcamp_slug==slug))
    if not candidate:raise ApiError(404,'not_found','Application not found.')
    applicant=db.scalar(select(User).where(User.id==candidate.user_id).with_for_update().execution_options(populate_existing=True))
    # A no-op update serializes capacity changes even on SQLite, which ignores FOR UPDATE.
    locked=db.execute(update(Bootcamp).where(Bootcamp.slug==slug).values(seats=Bootcamp.seats).returning(Bootcamp.slug)).first()
    if not locked:raise ApiError(404,'not_found','Bootcamp not found.')
    camp=db.scalar(select(Bootcamp).where(Bootcamp.slug==slug).execution_options(populate_existing=True))
    row=db.scalar(select(BootcampApplication).where(BootcampApplication.id==application_id,BootcampApplication.bootcamp_slug==slug).with_for_update().execution_options(populate_existing=True))
    if not row or not applicant:raise ApiError(404,'not_found','Application not found.')
    if row.status=='withdrawn':raise ApiError(409,'application_withdrawn','A withdrawn application cannot be reviewed.')
    old=row.status
    if payload.status=='admitted' and old=='admitted' and row.admission_basis!='free':
        raise ApiError(409,'invalid_admission','Existing admission has no verified free basis; review it before granting access.')
    if payload.status=='admitted' and old!='admitted':
        if not applicant.is_active or not applicant.email_verified:raise ApiError(409,'applicant_ineligible','Applicant account is not active and verified.')
        cohort=db.scalar(select(Cohort).where(Cohort.bootcamp_slug==slug,Cohort.starts_at==row.cohort_at))
        # Legacy records with unknown terms cannot acquire new paid/free entitlements.
        if not camp.published or utc(row.cohort_at)<=datetime.now(timezone.utc) or (cohort is None and utc(camp.next_cohort)!=utc(row.cohort_at)) or (cohort is not None and not cohort.published):
            raise ApiError(409,'cohort_unavailable','Only a published future cohort can admit applicants.')
        price=cohort.price_cents if cohort else camp.price_cents
        seats=cohort.seats if cohort else camp.seats
        if price!=0:raise ApiError(409,'payment_unavailable','Paid admission requires verified payment, which is not available.')
        if old not in ('submitted','shortlisted'):raise ApiError(409,'invalid_transition','Only submitted or shortlisted applications can be admitted.')
        count=db.scalar(select(func.count()).select_from(BootcampApplication).where(BootcampApplication.bootcamp_slug==slug,BootcampApplication.cohort_at==row.cohort_at,BootcampApplication.status=='admitted')) or 0
        if count>=seats:raise ApiError(409,'cohort_full','The cohort has no admission seats available.')
    row.status=payload.status;row.admission_basis='free' if payload.status=='admitted' else None;row.updated_at=datetime.now(timezone.utc)
    if old!=payload.status:
        notify(db,row.user_id,'bootcamp_application_'+payload.status,f'Your application for {camp.title} is now {payload.status}.','/dashboard')
    db.add(AdminAudit(actor_id=admin.id,action='bootcamp_application_'+payload.status,target=row.id));db.commit()
    return {'data':{'id':row.id,'status':row.status,'previous_status':old}}

@router.get('/me/bootcamp-applications')
def my_applications(limit:int=50,offset:int=0,user=Depends(get_current_user),db:Session=Depends(get_db)):
    if not 1<=limit<=100 or not 0<=offset<=1000000:raise ApiError(422,'validation_error','Invalid pagination.')
    rows=db.execute(select(BootcampApplication,Bootcamp.title).join(Bootcamp,Bootcamp.slug==BootcampApplication.bootcamp_slug)
        .where(BootcampApplication.user_id==user.id).order_by(BootcampApplication.created_at.desc(),BootcampApplication.id).offset(offset).limit(limit+1)).all()
    return {'data':[{**own_data(row),'title':title} for row,title in rows[:limit]],'pagination':{'limit':limit,'offset':offset,'has_more':len(rows)>limit}}

@router.delete('/me/bootcamp-applications/{application_id}')
def withdraw_by_id(application_id:str,request:Request,user=Depends(get_current_user),db:Session=Depends(get_db)):
    limit_auth(request,db,'bootcamp_application',user.id);locked_user(db,user)
    row=db.scalar(select(BootcampApplication).where(BootcampApplication.id==application_id,BootcampApplication.user_id==user.id).with_for_update())
    if not row:raise ApiError(404,'not_found','Application not found.')
    row.status='withdrawn';row.admission_basis=None;row.updated_at=datetime.now(timezone.utc);db.commit()
    return {'data':own_data(row)}
