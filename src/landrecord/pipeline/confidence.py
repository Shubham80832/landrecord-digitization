"""Confidence routing: decide which fields need a person to check them."""
from landrecord.schema import LandRecord


def uncertain_fields(record: LandRecord, threshold: float) -> list[str]:
    return sorted(f for f, c in record.field_confidence.items() if c < threshold)


def route(record: LandRecord, threshold: float) -> str:
    """'auto_accept' when every scored field clears the threshold, else 'manual_review'."""
    return "manual_review" if uncertain_fields(record, threshold) else "auto_accept"
