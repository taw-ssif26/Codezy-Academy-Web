"""Report public projects, and audit staff decisions to dismiss or unpublish."""
from datetime import datetime,timezone
from typing import Literal
from fastapi import APIRouter,Depends,Query,Request
from pydantic import BaseModel,ConfigDict,Field,field_validator
from sqlalchemy import select,update
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.errors import ApiError
from app.core.rate_limit import limit_auth
from app.core.security import get_current_user,require_admin
from app.modules.catalog import Project
from app.modules.users import User
from app.modules.project_reports import ProjectReport
from app.modules.admin import AdminAudit
from app.api.project_submissions import lock_user

router=APIRouter(tags=['project reports'])
class ReportInput(BaseModel):
    model_config=ConfigDict(extra='forbid')
    reason:str=Field(min_length=10,max_length=2000)
    @field_validator('reason')
    @classmethod
    def trimmed(cls,v):
        v=v.strip()
        if len(v)<10:raise ValueError('Please provide at least 10 characters.')
        return v
class Decision(BaseModel):
    model_config=ConfigDict(extra='forbid')
    action:Literal['dismiss','unpublish']

def output(row):return {'id':row.id,'project_slug':row.project_slug,'reason':row.reason,'status':row.status,'created_at':row.created_at.isoformat(),'resolved_at':row.resolved_at.isoformat() if row.resolved_at else None}

@router.post('/projects/{slug}/reports',status_code=201)
def report(slug:str,payload:ReportInput,request:Request,user=Depends(get_current_user),db:Session=Depends(get_db)):
    limit_auth(request,db,'project_report',user.id);owner=lock_user(db,user.id)
    if not owner or not owner.is_active or not owner.email_verified:raise ApiError(401,'unauthorized','Sign in required.')
    locked=db.execute(update(Project).where(Project.slug==slug).values(published=Project.published).returning(Project.slug)).first()
    if not locked:raise ApiError(404,'not_found','Project not found.')
    project=db.scalar(select(Project).where(Project.slug==slug).execution_options(populate_existing=True))
    if not project.published:raise ApiError(404,'not_found','Project not found.')
    existing=db.scalar(select(ProjectReport.id).where(ProjectReport.project_slug==slug,ProjectReport.reporter_id==user.id,ProjectReport.status=='open'))
    if existing:raise ApiError(409,'already_reported','You already have an open report for this project.')
    row=ProjectReport(reporter_id=user.id,project_slug=slug,reason=payload.reason,status='open');db.add(row);db.commit();return {'data':output(row)}

@router.get('/admin/project-reports')
def reports(status:Literal['open','dismissed','unpublished']|None='open',limit:int=Query(50,ge=1,le=100),offset:int=Query(0,ge=0,le=1000000),admin=Depends(require_admin),db:Session=Depends(get_db)):
    q=select(ProjectReport,Project.title,Project.published,User.name,User.email).join(Project,Project.slug==ProjectReport.project_slug).join(User,User.id==ProjectReport.reporter_id)
    if status:q=q.where(ProjectReport.status==status)
    rows=db.execute(q.order_by(ProjectReport.created_at,ProjectReport.id).offset(offset).limit(limit+1)).all()
    return {'data':[{**output(r),'project_title':t,'published':p,'reporter_name':n,'reporter_email':e} for r,t,p,n,e in rows[:limit]],'pagination':{'limit':limit,'offset':offset,'has_more':len(rows)>limit}}

@router.put('/admin/project-reports/{report_id}')
def review(report_id:str,payload:Decision,admin=Depends(require_admin),db:Session=Depends(get_db)):
    candidate=db.get(ProjectReport,report_id)
    if not candidate:raise ApiError(404,'not_found','Report not found.')
    # Project lock serializes unpublication and concurrent reports on SQLite and PostgreSQL.
    db.execute(update(Project).where(Project.slug==candidate.project_slug).values(published=Project.published))
    row=db.scalar(select(ProjectReport).where(ProjectReport.id==report_id).with_for_update().execution_options(populate_existing=True))
    if not row:raise ApiError(404,'not_found','Report not found.')
    if row.status!='open':raise ApiError(409,'already_resolved','Report has already been resolved.')
    project=db.get(Project,row.project_slug)
    if not project:raise ApiError(404,'not_found','Project not found.')
    if payload.action=='unpublish':project.published=False
    row.status='unpublished' if payload.action=='unpublish' else 'dismissed';row.resolved_at=datetime.now(timezone.utc)
    db.add(AdminAudit(actor_id=admin.id,action='project_report_'+row.status,target=row.id));db.commit()
    return {'data':output(row)}
