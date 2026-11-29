"""Outbound integration: push approved records to LRMS (or write them to an outbox),
and produce GeoJSON attribute files for GIS tools.

Parcel geometry is not captured by the current pipeline, so GeoJSON features carry
null geometry until boundary data is supplied by the survey department.
"""
import datetime as dt
import json
import logging
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from landrecord.config import settings
from landrecord.core.audit import log_event
from landrecord.core.models import LandRecordRow

log = logging.getLogger("landrecord")
EXPORTABLE = ("approved", "auto_accepted")


def exportable_rows(db: Session) -> list[LandRecordRow]:
    query = select(LandRecordRow).where(
        LandRecordRow.status.in_(EXPORTABLE), LandRecordRow.exported.is_(False)
    )
    return list(db.execute(query.order_by(LandRecordRow.created_at)).scalars())


def to_payload(row: LandRecordRow) -> dict:
    return {
        "record_id": row.id,
        "document_id": row.document_id,
        "status": row.status,
        "fields": row.data,
        "field_confidence": row.field_confidence,
        "reviewed_at": row.reviewed_at.isoformat() if row.reviewed_at else None,
    }


def push_batch(payloads: list[dict]) -> str:
    """POST to LRMS when a URL is configured, otherwise write a timestamped batch file."""
    if settings.lrmis_url:
        import httpx

        headers = {"Authorization": f"Bearer {settings.lrmis_api_key}"} if settings.lrmis_api_key else {}
        response = httpx.post(settings.lrmis_url, json={"records": payloads}, headers=headers, timeout=60)
        response.raise_for_status()
        return f"lrmis:{response.status_code}"

    outbox = Path(settings.integration_outbox)
    outbox.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    path = outbox / f"lrmis-batch-{stamp}.json"
    path.write_text(json.dumps({"records": payloads}, ensure_ascii=False, indent=2), encoding="utf-8")
    return f"outbox:{path.name}"


def export_approved(db: Session, actor_id: str) -> dict:
    rows = exportable_rows(db)
    if not rows:
        return {"exported": 0, "destination": None}
    destination = push_batch([to_payload(r) for r in rows])
    for row in rows:
        row.exported = True
    log_event(db, actor_id, "export.lrmis", "export", None, {
        "count": len(rows), "destination": destination,
    })
    db.commit()
    return {"exported": len(rows), "destination": destination}


def geojson_features(rows: list[LandRecordRow]) -> dict:
    features = [
        {
            "type": "Feature",
            "geometry": None,
            "properties": {
                "record_id": row.id,
                "status": row.status,
                **{k: v for k, v in row.data.items()},
            },
        }
        for row in rows
    ]
    return {"type": "FeatureCollection", "features": features}
