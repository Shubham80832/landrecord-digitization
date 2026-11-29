from pathlib import Path

import pytest

from landrecord.pipeline.ocr import OCRError, extract_lines


def test_text_engine_reads_lines(tmp_path: Path):
    f = tmp_path / "a.txt"
    f.write_text("District: Indore\n\nVillage: Rau\n", encoding="utf-8")
    assert extract_lines(f, "text/plain", "eng") == [("District: Indore", 1.0), ("Village: Rau", 1.0)]


def test_scanned_pdf_without_text_layer_gives_clear_error(tmp_path: Path):
    from pypdf import PdfWriter

    f = tmp_path / "blank.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    with f.open("wb") as fh:
        writer.write(fh)
    with pytest.raises(OCRError, match="no text layer"):
        extract_lines(f, "application/pdf", "eng")
