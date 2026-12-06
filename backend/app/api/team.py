"""Team endpoints: public read + admin CMS write.

Public: GET /team returns published profiles ordered for display.
Admin (role=admin required): full CRUD + reorder + publish/unpublish.
"""

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import select,update
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.errors import ApiError
from app.core.security import require_admin
from app.modules.admin import AdminAudit
from app.modules.team import TeamMember, TeamMemberCreate, TeamMemberOut, TeamMemberUpdate

router = APIRouter(tags=["team"])

def lock_portrait(db,portrait):
    if not portrait or not portrait.startswith('/api/v1/media/'):return
    from app.modules.media import MediaAsset
    ident=portrait.rsplit('/',1)[-1]
    # Serialize reference assignment with media deletion, including SQLite.
    exists=db.execute(update(MediaAsset).where(MediaAsset.id==ident,MediaAsset.state=='ready').values(state=MediaAsset.state).returning(MediaAsset.id)).first()
    if not exists:raise ApiError(409,'media_unavailable','Selected media is unavailable or is being deleted.')



@router.get("/team", response_model=dict)
def list_team(db: Session = Depends(get_db)) -> dict:
    rows = db.scalars(
        select(TeamMember)
        .where(TeamMember.published)
        .order_by(TeamMember.order, TeamMember.name)
    ).all()
    return {"data": [TeamMemberOut.model_validate(m).model_dump() for m in rows]}


@router.get("/admin/team", response_model=dict)
def admin_list_team(db: Session = Depends(get_db), _admin=Depends(require_admin)) -> dict:
    rows = db.scalars(select(TeamMember).order_by(TeamMember.order, TeamMember.name)).all()
    return {"data": [TeamMemberOut.model_validate(m).model_dump() for m in rows]}


@router.post("/admin/team", response_model=dict, status_code=201)
def admin_create_team(
    payload: TeamMemberCreate,
    db: Session = Depends(get_db),
    _admin=Depends(require_admin),
) -> dict:
    lock_portrait(db,payload.portrait)
    member = TeamMember(id=str(uuid.uuid4()), **payload.model_dump())
    db.add(member)
    db.add(AdminAudit(actor_id=_admin.id, action='team_created', target=member.id))
    db.commit()
    db.refresh(member)
    return {"data": TeamMemberOut.model_validate(member).model_dump()}


@router.patch("/admin/team/{member_id}", response_model=dict)
def admin_update_team(
    member_id: str,
    payload: TeamMemberUpdate,
    db: Session = Depends(get_db),
    _admin=Depends(require_admin),
) -> dict:
    member = db.scalar(select(TeamMember).where(TeamMember.id==member_id).with_for_update())
    if member is None:
        raise ApiError(404, "not_found", "Team member not found.")
    if "portrait" in payload.model_fields_set:lock_portrait(db,payload.portrait)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(member, field, value)
    db.add(AdminAudit(actor_id=_admin.id, action='team_updated', target=member.id))
    db.commit()
    db.refresh(member)
    return {"data": TeamMemberOut.model_validate(member).model_dump()}


@router.delete("/admin/team/{member_id}", response_model=dict)
def admin_delete_team(
    member_id: str,
    db: Session = Depends(get_db),
    _admin=Depends(require_admin),
) -> dict:
    member = db.scalar(select(TeamMember).where(TeamMember.id==member_id).with_for_update())
    if member is None:
        raise ApiError(404, "not_found", "Team member not found.")
    db.add(AdminAudit(actor_id=_admin.id, action='team_deleted', target=member.id))
    db.delete(member)
    db.commit()
    return {"data": {"deleted": member_id}}
