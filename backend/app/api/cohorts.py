"""Manage independent bootcamp cohorts while retaining the current-cohort public contract."""
from datetime import datetime,timezone
from fastapi import APIRouter,Depends,Query
from pydantic import BaseModel,ConfigDict,Field,field_validator
from sqlalchemy import select,update,func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.errors import ApiError
from app.core.security import require_admin
from app.modules.catalog import Bootcamp
from app.modules.cohorts import Cohort
from app.modules.learning import BootcampApplication
from app.modules.admin import AdminAudit

router=APIRouter(tags=['bootcamp cohorts'])
class CohortInput(BaseModel):
    model_config=ConfigDict(extra='forbid')
    starts_at:datetime
    seats:int=Field(ge=0,le=1000000)
    price_cents:int=Field(ge=0,le=50000000,multiple_of=100)
    published:bool=False
    @field_validator('starts_at')
    @classmethod
    def valid_date(cls,v):
        if v.tzinfo is None or v.utcoffset() is None:raise ValueError('Time zone required.')
        return v.astimezone(timezone.utc)
class CohortUpdate(BaseModel):
    model_config=ConfigDict(extra='forbid')
    seats:int=Field(ge=0,le=1000000)
    price_cents:int=Field(ge=0,le=50000000,multiple_of=100)
    published:bool

def utc(value):return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)
def lock_camp(db,slug):
    locked=db.execute(update(Bootcamp).where(Bootcamp.slug==slug).values(seats=Bootcamp.seats).returning(Bootcamp.slug)).first()
    if not locked:raise ApiError(404,'not_found','Bootcamp not found.')
    return db.scalar(select(Bootcamp).where(Bootcamp.slug==slug).with_for_update().execution_options(populate_existing=True))
def admitted_count(db,slug,start):
    return db.scalar(select(func.count()).select_from(BootcampApplication).where(BootcampApplication.bootcamp_slug==slug,BootcampApplication.cohort_at==start,BootcampApplication.status=='admitted')) or 0
def validate_terms(db,slug,start,seats,price):
    admitted=admitted_count(db,slug,start)
    if seats<admitted:raise ApiError(409,'capacity_conflict','Seats cannot be fewer than admitted learners.')
    if admitted and price!=0:raise ApiError(409,'price_conflict','A cohort with free admissions cannot be made paid.')
    return admitted
def to_data(row,camp,count):
    return {'id':row.id,'starts_at':utc(row.starts_at).isoformat(),'seats':row.seats,'price_cents':row.price_cents,'published':row.published,'current':utc(row.starts_at)==utc(camp.next_cohort),'admitted':count}

def ensure_current(db,camp):
    row=db.scalar(select(Cohort).where(Cohort.bootcamp_slug==camp.slug,Cohort.starts_at==camp.next_cohort))
    if not row:
        row=Cohort(bootcamp_slug=camp.slug,starts_at=camp.next_cohort,seats=camp.seats,price_cents=camp.price_cents,published=camp.published);db.add(row);db.flush()
    return row

@router.get('/admin/catalog/bootcamps/{slug}/cohorts')
def list_cohorts(slug:str,limit:int=Query(50,ge=1,le=100),offset:int=Query(0,ge=0,le=1000000),admin=Depends(require_admin),db:Session=Depends(get_db)):
    camp=db.get(Bootcamp,slug)
    if not camp:raise ApiError(404,'not_found','Bootcamp not found.')
    counts=select(BootcampApplication.cohort_at.label('start'),func.count().label('n')).where(BootcampApplication.bootcamp_slug==slug,BootcampApplication.status=='admitted').group_by(BootcampApplication.cohort_at).subquery()
    rows=db.execute(select(Cohort,counts.c.n).outerjoin(counts,counts.c.start==Cohort.starts_at).where(Cohort.bootcamp_slug==slug).order_by(Cohort.starts_at.desc(),Cohort.id).offset(offset).limit(limit+1)).all()
    return {'data':[to_data(row,camp,n or 0) for row,n in rows[:limit]],'pagination':{'limit':limit,'offset':offset,'has_more':len(rows)>limit}}

@router.post('/admin/catalog/bootcamps/{slug}/cohorts',status_code=201)
def create_cohort(slug:str,payload:CohortInput,admin=Depends(require_admin),db:Session=Depends(get_db)):
    camp=lock_camp(db,slug);ensure_current(db,camp)
    admitted=validate_terms(db,slug,payload.starts_at,payload.seats,payload.price_cents)
    row=Cohort(bootcamp_slug=slug,**payload.model_dump());db.add(row);db.add(AdminAudit(actor_id=admin.id,action='cohort_created',target=slug))
    try:db.commit()
    except IntegrityError:db.rollback();raise ApiError(409,'duplicate_cohort','A cohort already exists at that date and time.')
    return {'data':to_data(row,camp,admitted)}

@router.put('/admin/catalog/bootcamps/{slug}/cohorts/{cohort_id}')
def update_cohort(slug:str,cohort_id:str,payload:CohortUpdate,admin=Depends(require_admin),db:Session=Depends(get_db)):
    camp=lock_camp(db,slug);row=db.scalar(select(Cohort).where(Cohort.id==cohort_id,Cohort.bootcamp_slug==slug).with_for_update())
    if not row:raise ApiError(404,'not_found','Cohort not found.')
    admitted=validate_terms(db,slug,row.starts_at,payload.seats,payload.price_cents)
    row.seats=payload.seats;row.price_cents=payload.price_cents;row.published=payload.published
    if utc(row.starts_at)==utc(camp.next_cohort):camp.seats=row.seats;camp.price_cents=row.price_cents
    db.add(AdminAudit(actor_id=admin.id,action='cohort_updated',target=row.id));db.commit()
    return {'data':to_data(row,camp,admitted)}

@router.post('/admin/catalog/bootcamps/{slug}/cohorts/{cohort_id}/activate')
def activate_cohort(slug:str,cohort_id:str,admin=Depends(require_admin),db:Session=Depends(get_db)):
    camp=lock_camp(db,slug);row=db.scalar(select(Cohort).where(Cohort.id==cohort_id,Cohort.bootcamp_slug==slug).with_for_update())
    if not row:raise ApiError(404,'not_found','Cohort not found.')
    if not row.published or utc(row.starts_at)<=datetime.now(timezone.utc):raise ApiError(409,'cohort_unavailable','Choose a published future cohort.')
    admitted=validate_terms(db,slug,row.starts_at,row.seats,row.price_cents)
    camp.next_cohort=row.starts_at;camp.seats=row.seats;camp.price_cents=row.price_cents
    db.add(AdminAudit(actor_id=admin.id,action='cohort_activated',target=row.id));db.commit()
    return {'data':to_data(row,camp,admitted)}
