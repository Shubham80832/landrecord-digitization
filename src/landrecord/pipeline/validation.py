"""Business-rule, master-data and duplicate checks for extracted land records."""
import json
from functools import lru_cache
from pathlib import Path

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from landrecord.config import settings
from landrecord.core.models import LandRecordRow
from landrecord.schema import LandRecord

REQUIRED_FIELDS = ("state", "district", "village", "owner_name")


def validate(record: LandRecord) -> list[str]:
    """Rules that every record must satisfy. Empty list means the rules pass."""
    errors: list[str] = []
    for name in REQUIRED_FIELDS:
        if not getattr(record, name):
            errors.append(f"Missing required field: {name.replace('_', ' ')}.")
    if not record.survey_number and not record.khasra_number:
        errors.append("Enter a survey number or a khasra number.")
    if record.plot_area_sqm is not None and record.plot_area_sqm <= 0:
        errors.append("Plot area must be greater than zero.")
    return errors


@lru_cache(maxsize=1)
def _master_villages() -> dict[str, list[str]]:
    path = Path(settings.master_data_path)
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def check_master_data(record: LandRecord) -> list[str]:
    """If the district is in the master list, the village must be too."""
    masters = _master_villages()
    if record.district in masters and record.village and record.village not in masters[record.district]:
        return [f"Village '{record.village}' is not in the master list for {record.district}."]
    return []


def find_duplicates(db: Session, record: LandRecord, exclude_id: str | None = None) -> list[str]:
    """Flag live records in the same district with the same survey or khasra number."""
    if not record.district or not (record.survey_number or record.khasra_number):
        return []
    match = []
    if record.survey_number:
        match.append(LandRecordRow.survey_number == record.survey_number)
    if record.khasra_number:
        match.append(LandRecordRow.khasra_number == record.khasra_number)
    query = select(LandRecordRow.id).where(
        LandRecordRow.district == record.district,
        LandRecordRow.status != "rejected",
        or_(*match),
    )
    if exclude_id:
        query = query.where(LandRecordRow.id != exclude_id)
    duplicate_id = db.execute(query.limit(1)).scalar_one_or_none()
    if duplicate_id:
        return [f"Possible duplicate of record {duplicate_id} (same district and parcel number)."]
    return []
