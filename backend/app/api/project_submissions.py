"""Private learner submissions and audited, explicit showcase moderation."""
from datetime import datetime,timezone
from typing import Literal
from fastapi import APIRouter,Depends,Request,Query
from pydantic import BaseModel,ConfigDict,Field,field_validator
from sqlalchemy import select,update,delete
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.errors import ApiError
from app.core.security import get_current_user,require_admin
from app.core.rate_limit import limit_auth
from app.modules.users import User
from app.modules.catalog import Project
from app.modules.project_submissions import ProjectSubmission
from app.modules.admin import AdminAudit
from app.api.notifications import notify

router=APIRouter(tags=['project submissions'])
class SubmissionInput(BaseModel):
    model_config=ConfigDict(extra='forbid')
    title:str=Field(min_length=2,max_length=200)
    summary:str=Field(min_length=10,max_length=4000)
    authors:str=Field(min_length=1,max_length=300)
    path:Literal['web','ai','robotics','games','data','automation','creative','math']
    @field_validator('title','summary','authors')
    @classmethod
    def trimmed(cls,v,info):
        v=v.strip()
        if len(v)<{'title':2,'summary':10,'authors':1}[info.field_name]:raise ValueError('Text is too short.')
        return v
class Decision(BaseModel):
    model_config=ConfigDict(extra='forbid')
    status:Literal['approved','rejected']
    feedback:str=Field(default='',max_length=2000)
    @field_validator('feedback')
    @classmethod
    def strip_feedback(cls,v):return v.strip()

def data(row):
    return {k:getattr(row,k) for k in ('id','title','summary','authors','path','status','reviewer_feedback','revision','project_slug','created_at','updated_at')}
def lock_user(db,user_id):
    # Write lock on SQLite and row lock on PostgreSQL, including account deletion races.
    db.execute(update(User).where(User.id==user_id).values(is_active=User.is_active))
    return db.scalar(select(User).where(User.id==user_id).with_for_update().execution_options(populate_existing=True))

@router.post('/me/project-submissions',status_code=201)
def submit(payload:SubmissionInput,request:Request,user=Depends(get_current_user),db:Session=Depends(get_db)):
    limit_auth(request,db,'project_submission',user.id)
    owner=lock_user(db,user.id)
    if not owner or not owner.is_active or not owner.email_verified:raise ApiError(401,'unauthorized','Sign in required.')
    row=ProjectSubmission(user_id=user.id,**payload.model_dump(),status='pending');db.add(row);db.commit();return {'data':data(row)}

@router.get('/me/project-submissions')
def mine(limit:int=Query(50,ge=1,le=100),offset:int=Query(0,ge=0,le=1000000),user=Depends(get_current_user),db:Session=Depends(get_db)):
    rows=db.scalars(select(ProjectSubmission).where(ProjectSubmission.user_id==user.id).order_by(ProjectSubmission.created_at.desc(),ProjectSubmission.id).offset(offset).limit(limit+1)).all()
    return {'data':[data(r) for r in rows[:limit]],'pagination':{'limit':limit,'offset':offset,'has_more':len(rows)>limit}}

@router.put('/me/project-submissions/{submission_id}')
def revise(submission_id:str,payload:SubmissionInput,request:Request,user=Depends(get_current_user),db:Session=Depends(get_db)):
    limit_auth(request,db,'project_submission',user.id)
    owner=lock_user(db,user.id)
    if not owner or not owner.is_active or not owner.email_verified:raise ApiError(401,'unauthorized','Sign in required.')
    row=db.scalar(select(ProjectSubmission).where(ProjectSubmission.id==submission_id,ProjectSubmission.user_id==user.id).with_for_update().execution_options(populate_existing=True))
    if not row:raise ApiError(404,'not_found','Submission not found.')
    if row.status!='rejected':raise ApiError(409,'not_editable','Only rejected submissions may be revised and resubmitted.')
    for key,value in payload.model_dump().items():setattr(row,key,value)
    row.status='pending';row.revision+=1;row.updated_at=datetime.now(timezone.utc)
    db.commit();return {'data':data(row)}

@router.delete('/me/project-submissions/{submission_id}')
def withdraw(submission_id:str,request:Request,user=Depends(get_current_user),db:Session=Depends(get_db)):
    limit_auth(request,db,'project_submission',user.id);lock_user(db,user.id)
    row=db.scalar(select(ProjectSubmission).where(ProjectSubmission.id==submission_id,ProjectSubmission.user_id==user.id).with_for_update())
    if not row:raise ApiError(404,'not_found','Submission not found.')
    slug=row.project_slug
    db.delete(row);db.flush()
    if slug:
        from app.modules.project_reports import ProjectReport
        db.execute(update(Project).where(Project.slug==slug).values(published=Project.published))
        db.execute(delete(ProjectReport).where(ProjectReport.project_slug==slug))
        db.execute(delete(Project).where(Project.slug==slug))
    db.commit();return {'data':{'deleted':True}}

@router.get('/admin/project-submissions')
def submissions(status:Literal['pending','approved','rejected']|None=None,limit:int=Query(50,ge=1,le=100),offset:int=Query(0,ge=0,le=1000000),admin=Depends(require_admin),db:Session=Depends(get_db)):
    q=select(ProjectSubmission,User.name,User.email,User.is_active).join(User,User.id==ProjectSubmission.user_id)
    if status:q=q.where(ProjectSubmission.status==status)
    rows=db.execute(q.order_by(ProjectSubmission.created_at,ProjectSubmission.id).offset(offset).limit(limit+1)).all()
    return {'data':[{**data(r),'owner_name':n,'owner_email':e,'owner_active':active} for r,n,e,active in rows[:limit]],'pagination':{'limit':limit,'offset':offset,'has_more':len(rows)>limit}}

@router.put('/admin/project-submissions/{submission_id}')
def review(submission_id:str,payload:Decision,admin=Depends(require_admin),db:Session=Depends(get_db)):
    candidate=db.get(ProjectSubmission,submission_id)
    if not candidate:raise ApiError(404,'not_found','Submission not found.')
    owner=lock_user(db,candidate.user_id)
    row=db.scalar(select(ProjectSubmission).where(ProjectSubmission.id==submission_id).with_for_update().execution_options(populate_existing=True))
    if not owner or not row:raise ApiError(404,'not_found','Submission not found.')
    if row.status!='pending':raise ApiError(409,'already_reviewed','Only pending submissions may be reviewed.')
    if payload.status=='approved':
        if not owner.is_active or not owner.email_verified:raise ApiError(409,'owner_ineligible','Owner must be active and verified.')
        slug='submission-'+row.id
        db.add(Project(slug=slug,title=row.title,summary=row.summary,authors=row.authors,path=row.path,published=True));db.flush();row.project_slug=slug
    row.status=payload.status;row.reviewer_feedback=payload.feedback;row.updated_at=datetime.now(timezone.utc)
    notify(db,row.user_id,'project_submission_'+payload.status,f'Your project submission {row.title} was {payload.status}.','/dashboard/projects')
    db.add(AdminAudit(actor_id=admin.id,action='project_submission_'+payload.status,target=row.id));db.commit()
    return {'data':data(row)}
