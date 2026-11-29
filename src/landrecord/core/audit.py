from sqlalchemy.orm import Session

from landrecord.core.models import AuditEvent


def log_event(
    db: Session,
    actor_id: str | None,
    action: str,
    entity: str,
    entity_id: str | None = None,
    detail: dict | None = None,
) -> None:
    """Add an audit event to the current transaction. The caller commits."""
    db.add(AuditEvent(
        actor_id=actor_id, action=action, entity=entity,
        entity_id=entity_id, detail=detail or {},
    ))
