"""Health and readiness endpoints (unauthenticated, no sensitive data)."""

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.database import get_db

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict:
    return {"data": {"status": "ok"}}


@router.get("/ready")
def ready(db: Session = Depends(get_db)) -> dict:
    """Readiness: database reachable. Used by load balancers/orchestrators."""
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        return {"data": {"status": "not_ready", "database": "unreachable"}}
    return {"data": {"status": "ready", "database": "ok"}}
