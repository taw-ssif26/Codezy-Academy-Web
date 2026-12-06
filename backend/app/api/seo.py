"""MFA-admin SEO configuration and published-only discovery."""
import re
from urllib.parse import urlsplit
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import Boolean, DateTime, String, Text, literal, select, union_all, or_
from sqlalchemy.orm import Mapped, mapped_column, Session
from app.core.database import Base, get_db
from app.core.errors import ApiError
from app.core.security import require_admin
from app.modules.admin import AdminAudit
from app.modules.catalog import Course, Event, Project

router=APIRouter(tags=['seo'])
STATIC={
 '/':('Codezy Academy — Build What Doesn’t Exist','A technology and learning community for young and beginner builders.'),
 '/about':('About Codezy','Meet the learning community helping builders turn ideas into reality.'),
 '/courses':('Courses','Practical courses for young and beginner builders.'),
 '/events':('Events','Build nights, hackathons and showcases for the Codezy community.'),
 '/projects':('Projects','Explore projects built by the Codezy community.'),
 '/bootcamps':('Bootcamps','Structured cohorts, mentors and capstone projects.'),
 '/team':('Team','Meet the people behind Codezy Academy.'),
 '/community':('Community','Find your people and build together at Codezy.'),
 '/pricing':('Pricing','Explore Codezy learning opportunities and pricing.'),
}
MODELS={'courses':Course,'events':Event,'projects':Project}
class SeoEntry(Base):
    __tablename__='seo_entries'
    path:Mapped[str]=mapped_column(String(180),primary_key=True)
    title:Mapped[str]=mapped_column(String(180),default='',nullable=False)
    description:Mapped[str]=mapped_column(String(320),default='',nullable=False)
    tags:Mapped[str]=mapped_column(Text,default='',nullable=False)
    og_image:Mapped[str]=mapped_column(String(1000),default='',nullable=False)
    noindex:Mapped[bool]=mapped_column(Boolean,default=False,nullable=False)
    updated_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc),nullable=False)

def valid_path(path,db,published=False):
    if path in STATIC:return True
    match=re.fullmatch(r'/(courses|events|projects)/([a-z0-9]+(?:-[a-z0-9]+)*)',path)
    if not match or len(path)>180:return False
    model=MODELS[match.group(1)];row=db.get(model,match.group(2))
    return bool(row and (row.published or not published))
def serialize(row,path):
    return {'path':path,'title':row.title if row else '', 'description':row.description if row else '', 'tags':row.tags if row else '', 'og_image':row.og_image if row else '', 'noindex':row.noindex if row else False}
class SeoInput(BaseModel):
    model_config=ConfigDict(extra='forbid')
    path:str=Field(min_length=1,max_length=180)
    title:str=Field(default='',max_length=180)
    description:str=Field(default='',max_length=320)
    tags:str=Field(default='',max_length=1500)
    og_image:str=Field(default='',max_length=1000)
    noindex:bool=False
    @field_validator('title','description','tags','og_image')
    @classmethod
    def normalize(cls,value):return value.strip()
    @field_validator('og_image')
    @classmethod
    def image_url(cls,value):
        if value:
            u=urlsplit(value)
            if u.scheme!='https' or not u.hostname or u.username or u.password or any(ord(c)<32 for c in value):raise ValueError('Use an absolute HTTPS image URL without credentials')
        return value

@router.get('/admin/seo')
def admin_get(path:str=Query('/',max_length=180),db:Session=Depends(get_db),admin=Depends(require_admin)):
    if not valid_path(path,db):raise ApiError(404,'not_found','Use a supported page path or an existing course, event or project.')
    return {'data':serialize(db.get(SeoEntry,path),path)}
@router.put('/admin/seo')
def admin_put(payload:SeoInput,db:Session=Depends(get_db),admin=Depends(require_admin)):
    if not valid_path(payload.path,db):raise ApiError(404,'not_found','Use a supported page path or an existing course, event or project.')
    row=db.get(SeoEntry,payload.path)
    if not row:row=SeoEntry(path=payload.path);db.add(row)
    for key in ('title','description','tags','og_image','noindex'):setattr(row,key,getattr(payload,key))
    row.updated_at=datetime.now(timezone.utc)
    db.add(AdminAudit(actor_id=admin.id,action='seo_updated',target=payload.path));db.commit()
    return {'data':serialize(row,payload.path)}

@router.get('/seo/resolve')
def resolve(path:str=Query('/',max_length=180),db:Session=Depends(get_db)):
    if not valid_path(path,db,published=True):raise ApiError(404,'not_found','Page not found.')
    row=db.get(SeoEntry,path)
    # Tags are used by the search index, not as a ranking meta tag.
    data=serialize(row,path);data.pop('tags');return {'data':data}

@router.get('/seo/sitemap')
def sitemap_paths(db:Session=Depends(get_db)):
    noindex=set(db.scalars(select(SeoEntry.path).where(SeoEntry.noindex.is_(True))).all())
    paths=[p for p in STATIC if p not in noindex]
    for kind,model in MODELS.items():
        paths.extend('/'+kind+'/'+slug for slug in db.scalars(select(model.slug).where(model.published).order_by(model.slug)) if '/'+kind+'/'+slug not in noindex)
    return {'data':paths}

@router.get('/search')
def search(q:str=Query(...,min_length=2,max_length=100),limit:int=Query(20,ge=1,le=50),offset:int=Query(0,ge=0,le=10000),db:Session=Depends(get_db)):
    q=q.strip()
    if len(q)<2:raise ApiError(422,'invalid_query','Enter at least two characters.')
    parts=[]
    for kind,model in MODELS.items():
        path=literal('/'+kind+'/')+model.slug
        extra = [model.authors.icontains(q,autoescape=True),model.path.icontains(q,autoescape=True)] if model is Project else [model.location.icontains(q,autoescape=True)] if model is Event else [model.level.icontains(q,autoescape=True),model.path.icontains(q,autoescape=True)]
        parts.append(select(path.label('path'),model.title.label('title'),model.summary.label('summary'),literal(kind).label('kind')).select_from(model).outerjoin(SeoEntry,SeoEntry.path==path).where(model.published,or_(model.title.icontains(q,autoescape=True),model.summary.icontains(q,autoescape=True),SeoEntry.tags.icontains(q,autoescape=True),*extra)))
    for path,(title,summary) in STATIC.items():
        parts.append(select(literal(path).label('path'),literal(title).label('title'),literal(summary).label('summary'),literal('pages').label('kind')).select_from(select(literal(1)).subquery()).outerjoin(SeoEntry,SeoEntry.path==path).where(or_(literal(title).icontains(q,autoescape=True),literal(summary).icontains(q,autoescape=True),SeoEntry.tags.icontains(q,autoescape=True))))
    results=union_all(*parts).subquery()
    rows=db.execute(select(results).order_by(results.c.title,results.c.path).limit(limit+1).offset(offset)).all()
    return {'data':[dict(r._mapping) for r in rows[:limit]],'meta':{'limit':limit,'offset':offset,'has_more':len(rows)>limit}}
