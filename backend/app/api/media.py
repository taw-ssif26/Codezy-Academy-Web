"""Admin-only image upload, private object storage, explicit public delivery."""
import io,uuid,warnings
from datetime import datetime,timezone,timedelta
from fastapi import APIRouter,Depends,Request,Query
from fastapi.responses import Response
from starlette.concurrency import run_in_threadpool
from PIL import Image,ImageOps,UnidentifiedImageError
from sqlalchemy import select,update
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.errors import ApiError
from app.core.security import require_admin
from app.core.rate_limit import limit_auth
from app.modules.media import MediaAsset
from app.modules.admin import AdminAudit
from app.services import media_storage

router=APIRouter(tags=['media'])
MAX_UPLOAD=5*1024*1024
MAX_PIXELS=16_000_000

def sanitize(blob:bytes):
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error',Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(blob),formats=['JPEG','PNG','WEBP']) as image:
                if image.width*image.height>MAX_PIXELS or image.width>8000 or image.height>8000:raise ValueError('Image too large')
                if getattr(image,'n_frames',1)!=1:raise ValueError('Animation not supported')
                image.load();image=ImageOps.exif_transpose(image)
                # Re-encode without metadata or user-provided file names; preserve alpha.
                image=image.convert('RGBA' if 'A' in image.getbands() or 'transparency' in image.info else 'RGB')
                out=io.BytesIO();image.save(out,format='WEBP',quality=85,method=4)
                result=out.getvalue()
                if len(result)>MAX_UPLOAD:raise ValueError('Output too large')
                return result,image.width,image.height
    except (UnidentifiedImageError,Image.DecompressionBombError,Image.DecompressionBombWarning,OSError,ValueError,SyntaxError):
        raise ApiError(422,'invalid_image','Use a valid non-animated JPEG, PNG or WebP under the size and dimension limits.')

def data(row):
    return {'id':row.id,'label':row.label,'content_type':row.content_type,'width':row.width,'height':row.height,'size_bytes':row.size_bytes,'state':row.state,'created_at':row.created_at,'url':f'/api/v1/media/{row.id}'}

@router.post('/admin/media',status_code=201)
async def upload(request:Request,label:str=Query(min_length=1,max_length=160),admin=Depends(require_admin),db:Session=Depends(get_db)):
    limit_auth(request,db,'media_upload',admin.id)
    label=label.strip()
    if not label:raise ApiError(422,'validation_error','A label is required.')
    if request.headers.get('content-type','').split(';')[0] not in ('image/jpeg','image/png','image/webp'):
        raise ApiError(415,'unsupported_media','Upload a JPEG, PNG or WebP image.')
    length=request.headers.get('content-length')
    if length:
        try:
            if int(length)>MAX_UPLOAD:raise ApiError(413,'too_large','Image exceeds 5 MiB.')
        except ValueError:raise ApiError(400,'invalid_length','Invalid content length.')
    chunks=[];size=0
    async for chunk in request.stream():
        size+=len(chunk)
        if size>MAX_UPLOAD:raise ApiError(413,'too_large','Image exceeds 5 MiB.')
        chunks.append(chunk)
    result,width,height=await run_in_threadpool(sanitize,b''.join(chunks));ident=str(uuid.uuid4())
    # Persist pending first so failed/interrupted writes remain discoverable for cleanup.
    row=MediaAsset(id=ident,object_key=f'images/{ident}.webp',label=label,content_type='image/webp',width=width,height=height,size_bytes=len(result),state='pending');db.add(row);db.commit()
    try:await run_in_threadpool(media_storage.put,row.object_key,result,row.content_type)
    except Exception:
        row.state='failed';db.commit()
        raise ApiError(503,'storage_unavailable','Image storage failed. A cleanup record was retained.')
    row.state='ready';db.add(AdminAudit(actor_id=admin.id,action='media_uploaded',target=row.id));db.commit()
    return {'data':data(row)}

@router.get('/admin/media')
def listing(q:str=Query(default='',max_length=160),limit:int=Query(50,ge=1,le=100),offset:int=Query(0,ge=0,le=1000000),admin=Depends(require_admin),db:Session=Depends(get_db)):
    stmt=select(MediaAsset)
    if q:stmt=stmt.where(MediaAsset.label.icontains(q,autoescape=True))
    rows=db.scalars(stmt.order_by(MediaAsset.created_at.desc(),MediaAsset.id).offset(offset).limit(limit+1)).all()
    return {'data':[data(x) for x in rows[:limit]],'pagination':{'limit':limit,'offset':offset,'has_more':len(rows)>limit}}

@router.get('/media/{asset_id}')
def download(asset_id:str,db:Session=Depends(get_db)):
    row=db.get(MediaAsset,asset_id)
    if not row or row.state!='ready':raise ApiError(404,'not_found','Image not found.')
    try:blob=media_storage.get(row.object_key)
    except Exception:raise ApiError(503,'storage_unavailable','Image storage unavailable.')
    if len(blob)>MAX_UPLOAD:raise ApiError(503,'storage_unavailable','Image storage returned invalid data.')
    return Response(content=blob,media_type='image/webp',headers={'X-Content-Type-Options':'nosniff','Content-Security-Policy':"default-src 'none'; sandbox",'Cache-Control':'no-store'})

@router.delete('/admin/media/{asset_id}')
def delete_asset(asset_id:str,admin=Depends(require_admin),db:Session=Depends(get_db)):
    db.execute(update(MediaAsset).where(MediaAsset.id==asset_id).values(state=MediaAsset.state))
    row=db.scalar(select(MediaAsset).where(MediaAsset.id==asset_id).with_for_update().execution_options(populate_existing=True))
    if not row:raise ApiError(404,'not_found','Image not found.')
    # Avoid deleting a row while its upload is still writing to storage.
    created=row.created_at if row.created_at.tzinfo else row.created_at.replace(tzinfo=timezone.utc)
    if row.state=='pending' and created>datetime.now(timezone.utc)-timedelta(minutes=10):
        raise ApiError(409,'upload_in_progress','Wait for the upload to finish before cleanup.')
    # No consumer references are supported yet; prevent deletion if a profile uses the public URL.
    from app.modules.team import TeamMember
    url=f'/api/v1/media/{row.id}'
    if db.scalar(select(TeamMember.id).where(TeamMember.portrait.like('%'+url))):raise ApiError(409,'media_in_use','Remove this portrait from team profiles before deleting.')
    row.state='deleting';db.commit()
    try:media_storage.remove(row.object_key)
    except Exception:raise ApiError(503,'storage_unavailable','Storage deletion failed; retry cleanup.')
    db.delete(row);db.add(AdminAudit(actor_id=admin.id,action='media_deleted',target=asset_id));db.commit();return {'data':{'deleted':True}}
