"""Document intake: type checks, size limits, content hashing and storage."""
import hashlib
from pathlib import Path

from landrecord.config import settings

ALLOWED_TYPES: dict[str, str] = {
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".tif": "image/tiff",
    ".tiff": "image/tiff",
    ".txt": "text/plain",
}


class IntakeError(ValueError):
    pass


def check_upload(filename: str, data: bytes) -> str:
    """Validate an upload and return its MIME type."""
    suffix = Path(filename).suffix.lower()
    if suffix not in ALLOWED_TYPES:
        raise IntakeError(f"Unsupported file type '{suffix or 'none'}'. Upload PDF, image or TXT.")
    if len(data) == 0:
        raise IntakeError("The file is empty.")
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise IntakeError(f"The file is larger than {settings.max_upload_mb} MB.")
    return ALLOWED_TYPES[suffix]


def store_upload(filename: str, data: bytes) -> tuple[str, str]:
    """Write the file to the document store under its SHA-256 hash. Returns (sha256, path)."""
    digest = hashlib.sha256(data).hexdigest()
    store = Path(settings.document_store_path)
    store.mkdir(parents=True, exist_ok=True)
    path = store / f"{digest}{Path(filename).suffix.lower()}"
    if not path.exists():
        path.write_bytes(data)
    return digest, str(path)
