

from landrecord.pipeline.extraction import extract_fields


def test_english_labels_extracted_with_line_confidence():
    lines = [
        ("District: Indore", 0.9),
        ("Village: Rau", 0.8),
        ("Survey No: 45/2", 0.7),
        ("Owner Name: Ramesh Patel", 0.6),
    ]
    fields, conf = extract_fields(lines)
    assert fields["district"] == "Indore"
    assert fields["village"] == "Rau"
    assert fields["survey_number"] == "45/2"
    assert fields["owner_name"] == "Ramesh Patel"
    assert conf["survey_number"] == 0.7


def test_hindi_labels_and_hectare_conversion():
    lines = [
        ("जिला: इंदौर", 0.9),
        ("गांव: राऊ", 0.9),
        ("खसरा नं.: 12", 0.9),
        ("रकबा: 2 हेक्टेयर", 0.9),
    ]
    fields, _ = extract_fields(lines)
    assert fields["district"] == "इंदौर"
    assert fields["khasra_number"] == "12"
    assert fields["plot_area_sqm"] == 20000.0


def test_sqm_area_kept_as_is():
    fields, _ = extract_fields([("Area: 350.5 sq m", 1.0)])
    assert fields["plot_area_sqm"] == 350.5


def test_unlabelled_text_extracts_nothing():
    fields, conf = extract_fields([("Some free text with no labels", 0.9)])
    assert fields == {} and conf == {}
