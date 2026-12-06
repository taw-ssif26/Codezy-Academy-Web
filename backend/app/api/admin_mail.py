"""MFA-protected, explicitly confirmed administrative email campaigns."""
import re, uuid
from datetime import datetime,timezone
from typing import Literal
from fastapi import APIRouter,Depends,Query,Request
from pydantic import BaseModel,ConfigDict,EmailStr,Field,field_validator,model_validator
from sqlalchemy import func,select,insert,literal
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.errors import ApiError
from app.core.security import require_admin
from app.core.rate_limit import limit_auth
from app.modules.admin import AdminAudit
from app.modules.admin_mail import AdminMailCampaign,AdminMailDelivery
from app.modules.users import User
from app.services.admin_mail import configured
router=APIRouter(tags=['admin email'])

class CampaignInput(BaseModel):
    model_config=ConfigDict(extra='forbid')
    request_id:uuid.UUID
    audience:Literal['single','all_users']
    email:EmailStr|None=None
    name:str=Field(default='',max_length=120)
    subject:str=Field(min_length=1,max_length=180)
    body:str=Field(min_length=1,max_length=10000)
    confirmed:bool
    @field_validator('subject','body')
    @classmethod
    def valid_template(cls,value,info):
        if not value.strip():raise ValueError('Message must not be blank')
        if info.field_name=='subject' and ('\n' in value or '\r' in value):raise ValueError('Subject must be one line')
        tokens=re.findall(r'\{\{.*?\}\}',value)
        if any(t not in ('{{name}}','{{email}}') for t in tokens):raise ValueError('Only {{name}} and {{email}} are supported')
        return value.strip()
    @model_validator(mode='after')
    def check_audience(self):
        if self.audience=='single' and not self.email:raise ValueError('Recipient email is required')
        if self.audience=='all_users' and self.email:raise ValueError('Do not specify an email for all users')
        if not self.confirmed:raise ValueError('Confirm before sending')
        return self

@router.get('/admin/mail/status')
def status(db:Session=Depends(get_db),admin=Depends(require_admin)):
    count=db.scalar(select(func.count()).select_from(User).where(User.is_active.is_(True),User.email_verified.is_(True))) or 0
    return {'data':{'configured':configured(),'eligible_users':count}}

@router.post('/admin/mail/campaigns',status_code=201)
def create_campaign(payload:CampaignInput,request:Request,db:Session=Depends(get_db),admin=Depends(require_admin)):
    limit_auth(request,db,'admin_mail',admin.id)
    if not configured():raise ApiError(503,'email_unavailable','Email sending is not configured. Configure and verify the Brevo sender first.')
    cid=str(payload.request_id)
    if db.get(AdminMailCampaign,cid):raise ApiError(409,'duplicate_request','This send request was already submitted. Check campaign history.')
    campaign=AdminMailCampaign(id=cid,actor_id=admin.id,subject=payload.subject,body=payload.body,audience=payload.audience)
    db.add(campaign)
    try:db.flush()
    except IntegrityError:
        db.rollback();raise ApiError(409,'duplicate_request','This send request was already submitted. Check campaign history.')
    if payload.audience=='single':
        email=str(payload.email).lower();user=db.scalar(select(User).where(User.email==email))
        if user and (not user.is_active or not user.email_verified):raise ApiError(409,'recipient_ineligible','This account is not active and verified.')
        db.add(AdminMailDelivery(campaign_id=cid,email=email,user_id=user.id if user else None,name=user.name if user else (payload.name.strip() or email),status='pending'))
        recipients=1
    else:
        users=select(literal(cid),User.email,User.id,User.name,literal('pending')).where(User.is_active.is_(True),User.email_verified.is_(True))
        result=db.execute(insert(AdminMailDelivery).from_select(['campaign_id','email','user_id','name','status'],users))
        recipients=result.rowcount
        if recipients==0:raise ApiError(409,'no_recipients','No active verified users are available.')
    db.add(AdminAudit(actor_id=admin.id,action='admin_email_queued',target=cid))
    try:db.commit()
    except IntegrityError:
        db.rollback();raise ApiError(409,'duplicate_request','This send request was already submitted. Check campaign history.')
    return {'data':{'id':cid,'queued':recipients}}

@router.get('/admin/mail/campaigns')
def campaigns(limit:int=Query(20,ge=1,le=100),offset:int=Query(0,ge=0,le=1000000),db:Session=Depends(get_db),admin=Depends(require_admin)):
    rows=db.scalars(select(AdminMailCampaign).order_by(AdminMailCampaign.created_at.desc(),AdminMailCampaign.id.desc()).offset(offset).limit(limit+1)).all()
    ids=[r.id for r in rows[:limit]]
    counts=db.execute(select(AdminMailDelivery.campaign_id,AdminMailDelivery.status,func.count()).where(AdminMailDelivery.campaign_id.in_(ids)).group_by(AdminMailDelivery.campaign_id,AdminMailDelivery.status)).all() if ids else []
    grouped={id:{} for id in ids}
    for cid,status,n in counts:grouped[cid][status]=n
    return {'data':[{'id':r.id,'subject':r.subject,'audience':r.audience,'created_at':r.created_at,'counts':grouped[r.id]} for r in rows[:limit]],'pagination':{'limit':limit,'offset':offset,'has_more':len(rows)>limit}}

@router.get('/admin/mail/campaigns/{campaign_id}/deliveries')
def deliveries(campaign_id:uuid.UUID,limit:int=Query(20,ge=1,le=100),offset:int=Query(0,ge=0,le=1000000),db:Session=Depends(get_db),admin=Depends(require_admin)):
    cid=str(campaign_id)
    if not db.get(AdminMailCampaign,cid):raise ApiError(404,'not_found','Campaign not found.')
    rows=db.scalars(select(AdminMailDelivery).where(AdminMailDelivery.campaign_id==cid).order_by(AdminMailDelivery.email).offset(offset).limit(limit+1)).all()
    return {'data':[{'email':d.email,'name':d.name,'status':d.status,'attempted_at':d.attempted_at,'finished_at':d.finished_at} for d in rows[:limit]],'pagination':{'limit':limit,'offset':offset,'has_more':len(rows)>limit}}
