"""Admin-managed cohort information, visible only to admitted learners."""
from datetime import datetime,timezone
from fastapi import APIRouter,Depends
from pydantic import BaseModel,ConfigDict,Field,field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.errors import ApiError
from app.core.security import require_admin,get_current_user
from app.modules.cohorts import Cohort,CohortContent
from app.modules.learning import BootcampApplication
from app.modules.admin import AdminAudit
from app.modules.team import approved_url
from app.api.cohorts import lock_camp,utc

router=APIRouter(tags=['cohort content'])
class Resource(BaseModel):
    model_config=ConfigDict(extra='forbid')
    label:str=Field(min_length=1,max_length=100)
    url:str=Field(min_length=1,max_length=500)
    @field_validator('label')
    @classmethod
    def check_label(cls,v):
        v=v.strip()
        if not v:raise ValueError('Label required.')
        return v
    @field_validator('url')
    @classmethod
    def check_url(cls,v):return approved_url(v)
class CohortContentInput(BaseModel):
    model_config=ConfigDict(extra='forbid')
    schedule:str=Field(default='',max_length=6000)
    instructors:str=Field(default='',max_length=2000)
    announcement:str=Field(default='',max_length=6000)
    resources:list[Resource]=Field(default_factory=list,max_length=30)
    @field_validator('schedule','instructors','announcement')
    @classmethod
    def strip(cls,v):return v.strip()

def output(row):
    if not row:return {'schedule':'','instructors':'','announcement':'','resources':[],'updated_at':None}
    return {'schedule':row.schedule,'instructors':row.instructors,'announcement':row.announcement,'resources':row.resources,'updated_at':utc(row.updated_at).isoformat()}

def cohort_or_404(db,slug,cohort_id):
    row=db.scalar(select(Cohort).where(Cohort.id==cohort_id,Cohort.bootcamp_slug==slug))
    if not row:raise ApiError(404,'not_found','Cohort not found.')
    return row

@router.get('/admin/catalog/bootcamps/{slug}/cohorts/{cohort_id}/content')
def admin_content(slug:str,cohort_id:str,admin=Depends(require_admin),db:Session=Depends(get_db)):
    cohort_or_404(db,slug,cohort_id)
    return {'data':output(db.get(CohortContent,cohort_id))}

@router.put('/admin/catalog/bootcamps/{slug}/cohorts/{cohort_id}/content')
def save_content(slug:str,cohort_id:str,payload:CohortContentInput,admin=Depends(require_admin),db:Session=Depends(get_db)):
    lock_camp(db,slug);cohort_or_404(db,slug,cohort_id)
    row=db.get(CohortContent,cohort_id)
    if not row:row=CohortContent(cohort_id=cohort_id,updated_at=datetime.now(timezone.utc));db.add(row)
    for key,value in payload.model_dump().items():setattr(row,key,value)
    row.updated_at=datetime.now(timezone.utc)
    db.add(AdminAudit(actor_id=admin.id,action='cohort_content_updated',target=cohort_id));db.commit()
    return {'data':output(row)}

@router.get('/me/bootcamp-applications/{application_id}/cohort-content')
def learner_content(application_id:str,user=Depends(get_current_user),db:Session=Depends(get_db)):
    application=db.scalar(select(BootcampApplication).where(BootcampApplication.id==application_id,BootcampApplication.user_id==user.id))
    # Return the same response for other users and nonexistent applications.
    if not application:raise ApiError(404,'not_found','Application not found.')
    if application.status!='admitted' or application.admission_basis!='free':raise ApiError(403,'not_admitted','Cohort information is available after admission.')
    cohort=db.scalar(select(Cohort).where(Cohort.bootcamp_slug==application.bootcamp_slug,Cohort.starts_at==application.cohort_at))
    if not cohort:raise ApiError(404,'not_found','Cohort information is not available yet.')
    return {'data':output(db.get(CohortContent,cohort.id))}
