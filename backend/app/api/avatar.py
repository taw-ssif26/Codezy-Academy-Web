"""Private, owner-only account avatars stored in the database."""
import io,uuid,warnings
from datetime import datetime,timezone
from fastapi import APIRouter,Depends,Request
from fastapi.responses import Response
from PIL import Image,ImageOps,UnidentifiedImageError
from sqlalchemy import LargeBinary,String,ForeignKey,DateTime,update
from sqlalchemy.orm import Mapped,mapped_column,Session
from starlette.concurrency import run_in_threadpool
from app.core.database import Base,get_db
from app.core.security import get_current_user
from app.core.rate_limit import limit_auth
from app.core.errors import ApiError
from app.modules.users import User
router=APIRouter(tags=['profile picture'])
MAX_UPLOAD=2*1024*1024
MAX_PIXELS=16_000_000
class UserAvatar(Base):
    __tablename__='user_avatars'
    user_id:Mapped[str]=mapped_column(ForeignKey('users.id',ondelete='CASCADE'),primary_key=True)
    image:Mapped[bytes]=mapped_column(LargeBinary,nullable=False)
    updated_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),nullable=False,default=lambda:datetime.now(timezone.utc))

def normalize(blob):
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error',Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(blob),formats=['JPEG','PNG','WEBP']) as image:
                if image.width*image.height>MAX_PIXELS or image.width>8000 or image.height>8000 or getattr(image,'n_frames',1)!=1:raise ValueError('Image exceeds limits')
                image.load();image=ImageOps.exif_transpose(image);image=image.convert('RGB');image=ImageOps.fit(image,(512,512),method=Image.Resampling.LANCZOS,centering=(.5,.5));out=io.BytesIO();image.save(out,format='WEBP',quality=80,method=4)
                if len(out.getvalue())>512*1024:raise ValueError('Output too large')
                return out.getvalue()
    except (UnidentifiedImageError,Image.DecompressionBombError,Image.DecompressionBombWarning,OSError,ValueError,SyntaxError):raise ApiError(422,'invalid_image','Use a valid non-animated JPEG, PNG or WebP under the image limits.')

def locked_user(db,uid):
    db.execute(update(User).where(User.id==uid).values(avatar_version=User.avatar_version))
    user=db.get(User,uid,populate_existing=True,with_for_update=True)
    if not user or not user.is_active or not user.email_verified:raise ApiError(401,'unauthorized','Sign in required.')
    return user
@router.get('/me/avatar')
def avatar(user=Depends(get_current_user),db:Session=Depends(get_db)):
    row=db.get(UserAvatar,user.id)
    if not row:raise ApiError(404,'not_found','No profile picture.')
    return Response(row.image,media_type='image/webp',headers={'Cache-Control':'private, no-store','X-Content-Type-Options':'nosniff','Content-Security-Policy':"default-src 'none'; sandbox"})
@router.put('/me/avatar')
async def upload(request:Request,user=Depends(get_current_user),db:Session=Depends(get_db)):
    limit_auth(request,db,'avatar_upload',user.id)
    if request.headers.get('content-type','').split(';')[0] not in ('image/jpeg','image/png','image/webp'):raise ApiError(415,'unsupported_media','Use a JPEG, PNG or WebP image.')
    length=request.headers.get('content-length')
    if length:
        try:
            if int(length)>MAX_UPLOAD:raise ApiError(413,'too_large','Image exceeds 2 MiB.')
        except ValueError:raise ApiError(400,'invalid_length','Invalid content length.')
    chunks=[];size=0
    async for chunk in request.stream():
        size+=len(chunk)
        if size>MAX_UPLOAD:raise ApiError(413,'too_large','Image exceeds 2 MiB.')
        chunks.append(chunk)
    normalized=await run_in_threadpool(normalize,b''.join(chunks))
    user=locked_user(db,user.id);row=db.get(UserAvatar,user.id)
    if row:row.image=normalized;row.updated_at=datetime.now(timezone.utc)
    else:db.add(UserAvatar(user_id=user.id,image=normalized))
    user.avatar_version=uuid.uuid4().hex;db.commit()
    return {'data':{'avatar_version':user.avatar_version}}
@router.delete('/me/avatar')
def remove(user=Depends(get_current_user),db:Session=Depends(get_db)):
    user=locked_user(db,user.id);row=db.get(UserAvatar,user.id)
    if row:db.delete(row)
    user.avatar_version=None;db.commit()
    return {'data':{'avatar_version':None}}
