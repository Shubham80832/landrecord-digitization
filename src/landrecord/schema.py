"""Pydantic models shared by the pipeline and the API."""
from pydantic import BaseModel, Field


class RecordFields(BaseModel):
    """Editable land record fields. Any field left out of an update is kept as it was."""

    state: str | None = None
    district: str | None = None
    tehsil: str | None = None
    village: str | None = None
    survey_number: str | None = None
    khasra_number: str | None = None
    khata_number: str | None = None
    plot_area_sqm: float | None = None
    land_classification: str | None = None
    owner_name: str | None = None
    ownership_type: str | None = None
    mutation_reference: str | None = None
    registration_number: str | None = None


class LandRecord(RecordFields):
    record_id: str
    source_document: str
    field_confidence: dict[str, float] = Field(default_factory=dict)
