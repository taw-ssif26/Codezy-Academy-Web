"""In-app notification inbox with owner-scoped read and delete."""
from datetime import datetime,timezone
from fastapi import APIRouter,Depends,Query
from sqlalchemy import select,update,delete,func
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.errors import ApiError
from app.core.security import get_current_user
from app.modules.notifications import Notification
router=APIRouter(tags=['notifications'])

def output(n):return {'id':n.id,'kind':n.kind,'message':n.message,'target':n.target,'created_at':n.created_at.isoformat(),'read_at':n.read_at.isoformat() if n.read_at else None}
def notify(db,user_id,kind,message,target):
    db.add(Notification(user_id=user_id,kind=kind,message=message,target=target))

@router.get('/me/notifications')
def inbox(limit:int=Query(30,ge=1,le=100),offset:int=Query(0,ge=0,le=1000000),user=Depends(get_current_user),db:Session=Depends(get_db)):
    rows=db.scalars(select(Notification).where(Notification.user_id==user.id).order_by(Notification.created_at.desc(),Notification.id.desc()).offset(offset).limit(limit+1)).all()
    unread=db.scalar(select(func.count()).select_from(Notification).where(Notification.user_id==user.id,Notification.read_at.is_(None))) or 0
    return {'data':[output(n) for n in rows[:limit]],'unread':unread,'pagination':{'limit':limit,'offset':offset,'has_more':len(rows)>limit}}

@router.put('/me/notifications/{notification_id}/read')
def mark_read(notification_id:str,user=Depends(get_current_user),db:Session=Depends(get_db)):
    row=db.execute(update(Notification).where(Notification.id==notification_id,Notification.user_id==user.id,Notification.read_at.is_(None)).values(read_at=datetime.now(timezone.utc)).returning(Notification.id)).first()
    if not row and not db.scalar(select(Notification.id).where(Notification.id==notification_id,Notification.user_id==user.id)):raise ApiError(404,'not_found','Notification not found.')
    db.commit();return {'data':{'read':True}}

@router.delete('/me/notifications/{notification_id}')
def remove(notification_id:str,user=Depends(get_current_user),db:Session=Depends(get_db)):
    row=db.execute(delete(Notification).where(Notification.id==notification_id,Notification.user_id==user.id).returning(Notification.id)).first()
    if not row:raise ApiError(404,'not_found','Notification not found.')
    db.commit();return {'data':{'deleted':True}}
