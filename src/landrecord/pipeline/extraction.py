"""Rule-based field extraction for labelled records, in English and Hindi.

Each rule looks for a label such as "Survey No:" or "खसरा:" followed by a value.
The line's OCR confidence becomes the field's confidence. Fields with no match
are left empty and will be flagged by validation or review.
"""
import re

from landrecord.pipeline.ocr import Line

SEP = r"\s*[:\-]\s*"

PATTERNS: dict[str, list[str]] = {
    "state": [rf"(?:state|राज्य){SEP}(.+)"],
    "district": [rf"(?:district|जिला){SEP}(.+)"],
    "tehsil": [rf"(?:tehsil|tahsil|तहसील){SEP}(.+)"],
    "village": [rf"(?:village|गांव|गाँव|ग्राम){SEP}(.+)"],
    "survey_number": [rf"(?:survey\s*(?:no\.?|number)|सर्वे\s*नं\.?|सर्वे नंबर){SEP}([0-9A-Za-z/\-]+)"],
    "khasra_number": [rf"(?:khasra\s*(?:no\.?|number)?|खसरा\s*नं\.?|खसरा){SEP}([0-9A-Za-z/\-]+)"],
    "khata_number": [rf"(?:khata\s*(?:no\.?|number)?|खाता\s*नं\.?|खाता){SEP}([0-9A-Za-z/\-]+)"],
    "plot_area_sqm": [
        rf"(?:plot\s*area|area|क्षेत्रफल|रकबा){SEP}([\d.]+)\s*(sq\.?\s*m|sqm|वर्ग\s*मीटर|hectares?|ha|हेक्टेयर)?"
    ],
    "land_classification": [rf"(?:classification|land\s*type|भूमि\s*प्रकार|वर्गीकरण){SEP}(.+)"],
    "owner_name": [rf"(?:owner(?:'s)?\s*name|owner|khatedar|मालिक(?:\s*का\s*नाम)?|खातेदार){SEP}(.+)"],
    "ownership_type": [rf"(?:ownership\s*type|स्वामित्व\s*प्रकार){SEP}(.+)"],
    "mutation_reference": [rf"(?:mutation(?:\s*no\.?)?|दाखिल\s*खारिज(?:\s*नं\.?)?){SEP}([0-9A-Za-z/\-]+)"],
    "registration_number": [rf"(?:registration(?:\s*no\.?)?|पंजीकरण(?:\s*संख्या)?){SEP}([0-9A-Za-z/\-]+)"],
}

HECTARE_UNITS = {"ha", "hectare", "hectares", "हेक्टेयर"}


def _value(match: re.Match, field: str) -> str | float | None:
    if field == "plot_area_sqm":
        amount = float(match.group(1))
        unit = (match.group(2) or "sqm").lower().replace(" ", "").replace(".", "")
        return round(amount * 10_000, 2) if unit in HECTARE_UNITS else round(amount, 2)
    text = match.group(1).strip().rstrip(".;,")
    return text or None


def extract_fields(lines: list[Line]) -> tuple[dict, dict[str, float]]:
    fields: dict = {}
    confidence: dict[str, float] = {}
    for text, line_conf in lines:
        for field, patterns in PATTERNS.items():
            if field in fields:
                continue
            for pattern in patterns:
                match = re.search(pattern, text, re.IGNORECASE)
                if not match:
                    continue
                value = _value(match, field)
                if value not in (None, ""):
                    fields[field] = value
                    confidence[field] = line_conf
                    break
    return fields, confidence
