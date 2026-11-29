from landrecord.pipeline.confidence import route, uncertain_fields
from landrecord.pipeline.validation import validate
from landrecord.schema import LandRecord


def make(**overrides) -> LandRecord:
    base = dict(
        record_id="R1", source_document="doc.pdf", state="Madhya Pradesh",
        district="Indore", village="Rau", owner_name="Test Owner", survey_number="45/2",
    )
    base.update(overrides)
    return LandRecord(**base)


def test_complete_record_passes():
    assert validate(make()) == []


def test_missing_owner_reported():
    assert "Missing required field: owner name." in validate(make(owner_name=None))


def test_needs_survey_or_khasra():
    assert any("survey number or a khasra" in e for e in validate(make(survey_number=None)))


def test_non_positive_area_rejected():
    assert "Plot area must be greater than zero." in validate(make(plot_area_sqm=0))


def test_low_confidence_routes_to_review():
    record = make(field_confidence={"owner_name": 0.5, "village": 0.95})
    assert route(record, 0.85) == "manual_review"
    assert uncertain_fields(record, 0.85) == ["owner_name"]


def test_high_confidence_auto_accepts():
    assert route(make(field_confidence={"owner_name": 0.99}), 0.85) == "auto_accept"
