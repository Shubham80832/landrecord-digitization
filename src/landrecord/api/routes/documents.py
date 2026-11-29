from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from landrecord.config import settings
from landrecord.auth.rbac import require
from landrecord.core.audit import log_event
from landrecord.core.db import get_db
from landrecord.core.models import Document, LandRecordRow, User
from landrecord.pipeline.ingest import IntakeError, check_upload, store_upload
from landrecord.pipeline.ocr import OCRError
from landrecord.pipeline.service import process_document

router = APIRouter(prefix="/documents", tags=["documents"])


def _doc_out(doc: Document, record_id: str | None) -> dict:
    return {
        "id": doc.id,
        "filename": doc.filename,
        "content_type": doc.content_type,
        "state": doc.state,
        "status": doc.status,
        "error": doc.error,
        "ocr_confidence": doc.ocr_confidence,
        "created_at": doc.created_at.isoformat(),
        "record_id": record_id,
    }


@router.get("")
def list_documents(limit: int = 50, offset: int = 0, db: Session = Depends(get_db),
                   user: User = Depends(require("records:read"))):
    docs = db.execute(
        select(Document).order_by(Document.created_at.desc()).limit(min(limit, 200)).offset(offset)
    ).scalars().all()
    out = []
    for doc in docs:
        rec_id = db.execute(select(LandRecordRow.id).where(LandRecordRow.document_id == doc.id)).scalar_one_or_none()
        out.append(_doc_out(doc, rec_id))
    return out


@router.post("", status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    state: str = Form(default=None),
    db: Session = Depends(get_db),
    user: User = Depends(require("documents:write")),
):
    data = await file.read()
    try:
        mime = check_upload(file.filename or "upload", data)
    except IntakeError as exc:
        raise HTTPException(422, str(exc)) from exc

    digest, path = store_upload(file.filename or "upload", data)
    if db.execute(select(Document.id).where(Document.sha256 == digest)).first():
        raise HTTPException(status.HTTP_409_CONFLICT, "This file has already been uploaded.")

    doc = Document(
        filename=file.filename or "upload", content_type=mime, sha256=digest, storage_path=path,
        state=state or settings.default_state, uploaded_by=user.id,
    )
    db.add(doc)
    db.flush()
    log_event(db, user.id, "document.uploaded", "document", doc.id, {"filename": doc.filename})
    db.commit()

    try:
        row = process_document(db, doc, actor_id=user.id)
        return _doc_out(doc, row.id)
    except OCRError as exc:
        raise HTTPException(422, str(exc)) from exc
