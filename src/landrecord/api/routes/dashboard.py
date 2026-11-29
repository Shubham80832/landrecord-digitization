from collections import Counter

from fastapi import APIRouter, Depends
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from landrecord.auth.rbac import require
from landrecord.core.db import get_db
from landrecord.core.models import Document, LandRecordRow, User

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("")
def dashboard(db: Session = Depends(get_db), user: User = Depends(require("dashboard:read"))):
    scope = []
    if user.role != "admin" and user.district:
        scope.append(LandRecordRow.district == user.district)

    by_status = dict(db.execute(
        select(LandRecordRow.status, func.count()).where(*scope).group_by(LandRecordRow.status)
    ).all())

    by_district = db.execute(
        select(
            LandRecordRow.state, LandRecordRow.district, func.count(),
            func.sum(case((LandRecordRow.status.in_(("auto_accepted", "approved")), 1), else_=0)),
        ).where(*scope).group_by(LandRecordRow.state, LandRecordRow.district)
    ).all()

    # Human-reviewed records: how many needed a correction. Accuracy is the share that did not.
    reviewed = db.execute(
        select(func.count(), func.sum(case((LandRecordRow.corrected.is_(True), 1), else_=0)))
        .where(LandRecordRow.reviewed_by.is_not(None), *scope)
    ).one()
    reviewed_count = reviewed[0] or 0
    corrected_count = int(reviewed[1] or 0)

    errors = Counter()
    for (validation_errors,) in db.execute(select(LandRecordRow.validation_errors).where(*scope)):
        errors.update(validation_errors or [])

    doc_total = db.execute(select(func.count()).select_from(Document)).scalar_one()
    doc_failed = db.execute(
        select(func.count()).select_from(Document).where(Document.status == "failed")
    ).scalar_one()
    confidences = [c for (c,) in db.execute(
        select(Document.ocr_confidence).where(Document.ocr_confidence.is_not(None))
    )]

    total = sum(by_status.values())
    return {
        "records_total": total,
        "by_status": {s: by_status.get(s, 0) for s in ("auto_accepted", "pending_review", "approved", "rejected")},
        "pending_review": by_status.get("pending_review", 0),
        "documents_total": doc_total,
        "documents_failed": doc_failed,
        "extraction_accuracy": round((reviewed_count - corrected_count) / reviewed_count, 3) if reviewed_count else None,
        "avg_ocr_confidence": round(sum(confidences) / len(confidences), 3) if confidences else None,
        "by_district": [
            {"state": s, "district": d, "total": n, "ready": int(ready or 0)}
            for s, d, n, ready in sorted(by_district, key=lambda r: (r[0] or "", r[1] or ""))
        ],
        "top_errors": [{"message": m, "count": c} for m, c in errors.most_common(5)],
    }
