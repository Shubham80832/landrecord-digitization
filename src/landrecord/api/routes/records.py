import datetime as dt

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from landrecord.api.schemas import Decision
from landrecord.auth.rbac import require
from landrecord.core.audit import log_event
from landrecord.core.db import get_db
from landrecord.core.models import LandRecordRow, User, utcnow
from landrecord.pipeline.service import run_checks, sync_columns
from landrecord.schema import LandRecord, RecordFields

router = APIRouter(prefix="/records", tags=["records"])
STATUSES = ("auto_accepted", "pending_review", "approved", "rejected")


def _scoped(query, user: User):
    """District-bound staff only see records from their district."""
    if user.role != "admin" and user.district:
        query = query.where(LandRecordRow.district == user.district)
    return query


def _get_visible(db: Session, user: User, record_id: str) -> LandRecordRow:
    row = db.execute(_scoped(select(LandRecordRow).where(LandRecordRow.id == record_id), user)).scalar_one_or_none()
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Record not found.")
    return row


def _out(row: LandRecordRow) -> dict:
    return {
        "id": row.id,
        "document_id": row.document_id,
        "source_document": row.document.filename if row.document else None,
        "status": row.status,
        "data": row.data,
        "field_confidence": row.field_confidence,
        "validation_errors": row.validation_errors,
        "corrected": row.corrected,
        "exported": row.exported,
        "reviewed_by": row.reviewed_by,
        "reviewed_at": row.reviewed_at.isoformat() if row.reviewed_at else None,
        "updated_at": row.updated_at.isoformat(),
    }


@router.get("")
def list_records(
    status_filter: str | None = Query(default=None, alias="status"),
    district: str | None = None,
    q: str | None = Query(default=None, max_length=100),
    limit: int = Query(default=50, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    user: User = Depends(require("records:read")),
):
    query = _scoped(select(LandRecordRow), user)
    if status_filter:
        query = query.where(LandRecordRow.status == status_filter)
    if district:
        query = query.where(LandRecordRow.district == district)
    if q:
        term = f"%{q}%"
        query = query.where(or_(
            LandRecordRow.owner_name.ilike(term),
            LandRecordRow.survey_number.ilike(term),
            LandRecordRow.khasra_number.ilike(term),
            LandRecordRow.village.ilike(term),
        ))
    rows = db.execute(query.order_by(LandRecordRow.updated_at.desc()).limit(limit).offset(offset)).scalars().all()
    return [_out(r) for r in rows]


@router.get("/{record_id}")
def get_record(record_id: str, db: Session = Depends(get_db), user: User = Depends(require("records:read"))):
    return _out(_get_visible(db, user, record_id))


@router.patch("/{record_id}")
def correct_record(
    record_id: str,
    body: RecordFields,
    db: Session = Depends(get_db),
    user: User = Depends(require("records:write")),
):
    row = _get_visible(db, user, record_id)
    if row.status in ("approved", "rejected"):
        raise HTTPException(status.HTTP_409_CONFLICT, "This record is closed. Reopen it before editing.")

    changes = body.model_dump(exclude_unset=True)
    old = dict(row.data)
    data = {**old, **changes}
    confidence = {**row.field_confidence, **{k: 1.0 for k in changes}}

    record = LandRecord(
        record_id=row.id,
        source_document=row.document.filename,
        field_confidence=confidence,
        **data,
    )
    errors = run_checks(db, record, exclude_id=row.id)

    changed = {k: {"from": old.get(k), "to": v} for k, v in changes.items() if old.get(k) != v}
    if changed:
        row.corrected = True
    row.data = data
    row.field_confidence = confidence
    row.validation_errors = errors
    row.updated_at = utcnow()
    sync_columns(row, data)
    log_event(db, user.id, "record.edited", "record", row.id, {"changes": changed})
    db.commit()
    return _out(row)


@router.post("/{record_id}/decision")
def decide(
    record_id: str,
    body: Decision,
    db: Session = Depends(get_db),
    user: User = Depends(require("records:decide")),
):
    row = _get_visible(db, user, record_id)
    if row.status in ("approved", "rejected") and row.reviewed_by:
        raise HTTPException(status.HTTP_409_CONFLICT, "This record already has a final decision.")

    if body.decision == "approve":
        if row.validation_errors:
            raise HTTPException(
                422,
                "Fix the validation errors before approving this record.",
            )
        row.status = "approved"
    else:
        row.status = "rejected"

    row.reviewed_by = user.id
    row.reviewed_at = utcnow()
    row.updated_at = utcnow()
    log_event(db, user.id, f"record.{body.decision}d", "record", row.id, {"note": body.note})
    db.commit()
    return _out(row)


@router.get("/meta/statuses")
def statuses():
    return {"statuses": STATUSES}
