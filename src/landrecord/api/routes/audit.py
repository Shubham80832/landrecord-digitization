from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from landrecord.auth.rbac import require
from landrecord.core.db import get_db
from landrecord.core.models import AuditEvent, User

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("")
def list_events(
    action: str | None = None,
    limit: int = Query(default=100, le=500),
    db: Session = Depends(get_db),
    user: User = Depends(require("audit:read")),
):
    query = select(AuditEvent).order_by(AuditEvent.id.desc()).limit(limit)
    if action:
        query = query.where(AuditEvent.action == action)
    events = db.execute(query).scalars().all()
    return [
        {
            "id": e.id,
            "actor_id": e.actor_id,
            "action": e.action,
            "entity": e.entity,
            "entity_id": e.entity_id,
            "detail": e.detail,
            "created_at": e.created_at.isoformat(),
        }
        for e in events
    ]
