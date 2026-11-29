import json

from fastapi import APIRouter, Depends, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from landrecord.auth.rbac import require
from landrecord.core.db import get_db
from landrecord.core.models import LandRecordRow, User
from landrecord.integration.exports import EXPORTABLE, export_approved, geojson_features

router = APIRouter(prefix="/exports", tags=["exports"])


@router.post("/lrmis")
def push_to_lrmis(db: Session = Depends(get_db), user: User = Depends(require("export:run"))):
    return export_approved(db, user.id)


@router.get("/geojson")
def geojson(db: Session = Depends(get_db), user: User = Depends(require("records:read"))):
    query = select(LandRecordRow).where(LandRecordRow.status.in_(EXPORTABLE))
    if user.role != "admin" and user.district:
        query = query.where(LandRecordRow.district == user.district)
    rows = db.execute(query).scalars().all()
    return Response(
        content=json.dumps(geojson_features(rows), ensure_ascii=False),
        media_type="application/geo+json",
    )
