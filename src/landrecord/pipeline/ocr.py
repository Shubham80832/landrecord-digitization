"""Text recognition. Each engine returns (line_text, confidence) pairs with confidence in [0, 1].

- Plain text and PDFs with a text layer are read directly (high confidence).
- Images are read with Tesseract using the configured languages (e.g. eng+hin).
  This needs the `ocr` extra and the tesseract binary with the language packs installed.
- Scanned PDFs without a text layer need page rasterization before OCR. That step is not
  wired yet and is reported as a clear error instead of returning empty results.
"""
from pathlib import Path

Line = tuple[str, float]


class OCRError(RuntimeError):
    pass


def extract_lines(path: Path, mime: str, languages: str) -> list[Line]:
    if mime == "text/plain":
        return _read_text(path)
    if mime == "application/pdf":
        return _read_pdf(path)
    if mime.startswith("image/"):
        return _read_image(path, languages)
    raise OCRError(f"No text engine for {mime}")


def _read_text(path: Path) -> list[Line]:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    return [(line.strip(), 1.0) for line in lines if line.strip()]


def _read_pdf(path: Path) -> list[Line]:
    try:
        from pypdf import PdfReader
    except ImportError as exc:  # pragma: no cover
        raise OCRError("pypdf is not installed") from exc

    lines: list[Line] = []
    for page in PdfReader(str(path)).pages:
        for line in (page.extract_text() or "").splitlines():
            if line.strip():
                lines.append((line.strip(), 0.95))
    if not lines:
        raise OCRError(
            "This PDF has no text layer. Scanned PDFs need page images and OCR, "
            "which is not enabled on this deployment."
        )
    return lines


def _read_image(path: Path, languages: str) -> list[Line]:
    try:
        import pytesseract
        from PIL import Image
    except ImportError as exc:
        raise OCRError(
            "Image OCR is not available. Install the 'ocr' extra and the tesseract binary."
        ) from exc

    data = pytesseract.image_to_data(
        Image.open(path), lang=languages, output_type=pytesseract.Output.DICT
    )
    grouped: dict[tuple[int, int, int], list[tuple[str, float]]] = {}
    for i, word in enumerate(data["text"]):
        if not word.strip():
            continue
        key = (data["block_num"][i], data["par_num"][i], data["line_num"][i])
        conf = max(float(data["conf"][i]), 0.0) / 100
        grouped.setdefault(key, []).append((word, conf))

    lines: list[Line] = []
    for words in grouped.values():
        text = " ".join(w for w, _ in words)
        conf = sum(c for _, c in words) / len(words)
        lines.append((text, round(conf, 3)))
    return lines
