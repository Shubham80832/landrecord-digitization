"""Orchestrates one document from raw file to a land record ready for review or export."""
import uuid
from pathlib import Path

from sqlalchemy.orm import Session

from landrecord.config import settings
from landrecord.core.audit import log_event
from landrecord.core.models import Document, LandRecordRow
from landrecord.pipeline.confidence import route
from landrecord.pipeline.extraction import extract_fields
from landrecord.pipeline.ocr import OCRError, extract_lines
from landrecord.pipeline.validation import check_master_data, find_duplicates, validate
from landrecord.schema import LandRecord

SYNCED_COLUMNS = ("state", "district", "village", "survey_number", "khasra_number", "owner_name")


def sync_columns(row: LandRecordRow, data: dict) -> None:
    for column in SYNCED_COLUMNS:
        setattr(row, column, data.get(column))


def run_checks(db: Session, record: LandRecord, exclude_id: str | None = None) -> list[str]:
    return (
        validate(record)
        + check_master_data(record)
        + find_duplicates(db, record, exclude_id=exclude_id)
    )


def process_document(db: Session, doc: Document, actor_id: str) -> LandRecordRow:
    """Run OCR, extraction, validation and routing for one stored document."""
    try:
        lines = extract_lines(Path(doc.storage_path), doc.content_type, settings.ocr_languages)
    except OCRError as exc:
        doc.status = "failed"
        doc.error = str(exc)
        log_event(db, actor_id, "document.failed", "document", doc.id, {"reason": str(exc)})
        db.commit()
        raise

    fields, confidence = extract_fields(lines)
    fields.setdefault("state", doc.state)
    record = LandRecord(
        record_id=uuid.uuid4().hex,
        source_document=doc.filename,
        field_confidence=confidence,
        **fields,
    )
    errors = run_checks(db, record)
    needs_review = bool(errors) or route(record, settings.confidence_threshold) == "manual_review"

    row = LandRecordRow(
        id=record.record_id,
        document_id=doc.id,
        status="pending_review" if needs_review else "auto_accepted",
        data=fields,
        field_confidence=confidence,
        validation_errors=errors,
    )
    sync_columns(row, fields)

    doc.status = "processed"
    doc.extracted_text = "\n".join(text for text, _ in lines)
    doc.ocr_confidence = round(sum(c for _, c in lines) / len(lines), 3) if lines else 0.0
    db.add(row)
    log_event(db, actor_id, "record.created", "record", row.id, {
        "document": doc.id, "status": row.status, "errors": len(errors),
    })
    db.commit()
    return row
