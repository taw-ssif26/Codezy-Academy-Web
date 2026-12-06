"""Send each email at most once automatically, even across multiple workers.
A crash or uncertain provider response remains 'unknown' rather than retrying.
"""
import logging
from datetime import datetime,timezone,timedelta
import httpx
from sqlalchemy import select, update
from app.core.config import get_settings
from app.core.database import SessionLocal
from app.modules.admin_mail import AdminMailCampaign,AdminMailDelivery
from app.modules.users import User
log=logging.getLogger('codezy.admin_mail')

def configured():
    s=get_settings()
    return s.email_provider.lower()=='brevo' and bool(s.email_api_key) and bool(s.email_from_address) and not s.email_from_address.endswith('@example.com')

def render(text,name,email):return text.replace('{{name}}',name).replace('{{email}}',email)

def process_one(campaign_id,email):
    with SessionLocal() as db:
        # Commit the claim before network I/O. A crash cannot silently send twice.
        claimed=db.execute(update(AdminMailDelivery).where(AdminMailDelivery.campaign_id==campaign_id,AdminMailDelivery.email==email,AdminMailDelivery.status=='pending').values(status='sending',attempted_at=datetime.now(timezone.utc)).returning(AdminMailDelivery.campaign_id)).first()
        if not claimed:db.rollback();return
        db.commit()
        delivery=db.get(AdminMailDelivery,(campaign_id,email));campaign=db.get(AdminMailCampaign,campaign_id)
        if not delivery or not campaign:return
        if delivery.user_id:
            user=db.get(User,delivery.user_id)
            if not user or not user.is_active or not user.email_verified or user.email.lower()!=email.lower():
                delivery.status='skipped';delivery.finished_at=datetime.now(timezone.utc);db.commit();return
        if not configured():
            delivery.status='failed';delivery.finished_at=datetime.now(timezone.utc);db.commit();return
        s=get_settings();status='unknown'
        try:
            response=httpx.post('https://api.brevo.com/v3/smtp/email',headers={'api-key':s.email_api_key,'accept':'application/json'},json={'sender':{'name':s.email_from_name,'email':s.email_from_address},'to':[{'email':email,'name':delivery.name}],'subject':render(campaign.subject,delivery.name,email).replace('\r',' ').replace('\n',' '),'textContent':render(campaign.body,delivery.name,email)},timeout=10.0)
            if 200<=response.status_code<300:status='accepted'
            elif 400<=response.status_code<500 and response.status_code not in (408,409,429):status='failed'
        except httpx.HTTPError:
            pass
        # Do not log addresses, text, secrets or provider bodies.
        db.execute(update(AdminMailDelivery).where(AdminMailDelivery.campaign_id==campaign_id,AdminMailDelivery.email==email,AdminMailDelivery.status=='sending').values(status=status,finished_at=datetime.now(timezone.utc)));db.commit()

def process_batch():
    if not configured():return
    with SessionLocal() as db:
        # A worker might have died after provider acceptance: never resend automatically.
        db.execute(update(AdminMailDelivery).where(AdminMailDelivery.status=='sending',AdminMailDelivery.attempted_at<datetime.now(timezone.utc)-timedelta(minutes=2)).values(status='unknown',finished_at=datetime.now(timezone.utc)));db.commit()
        rows=db.execute(select(AdminMailDelivery.campaign_id,AdminMailDelivery.email).where(AdminMailDelivery.status=='pending').order_by(AdminMailDelivery.campaign_id,AdminMailDelivery.email).limit(10)).all()
    for cid,email in rows:
        try:process_one(cid,email)
        except Exception:log.exception('Admin email job failed; inspect delivery state before retrying')
