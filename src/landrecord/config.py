"""Environment-driven settings. Every deployment-specific value lives here."""
import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()


def _csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./data/landrecord.db")
    jwt_secret: str = os.getenv("JWT_SECRET", "dev-only-change-me")
    jwt_expiry_minutes: int = int(os.getenv("JWT_EXPIRY_MINUTES", "480"))
    confidence_threshold: float = float(os.getenv("CONFIDENCE_THRESHOLD", "0.85"))
    document_store_path: str = os.getenv("DOCUMENT_STORE_PATH", "./data/raw")
    max_upload_mb: int = int(os.getenv("MAX_UPLOAD_MB", "25"))
    ocr_languages: str = os.getenv("OCR_LANGUAGES", "eng+hin")
    default_state: str = os.getenv("DEFAULT_STATE", "Madhya Pradesh")
    master_data_path: str = os.getenv("MASTER_DATA_PATH", "./data/master/villages.json")
    integration_outbox: str = os.getenv("INTEGRATION_OUTBOX", "./data/outbox")
    lrmis_url: str = os.getenv("LRMIS_URL", "")
    lrmis_api_key: str = os.getenv("LRMIS_API_KEY", "")
    seed_admin_email: str = os.getenv("SEED_ADMIN_EMAIL", "admin@example.gov.in")
    seed_admin_password: str = os.getenv("SEED_ADMIN_PASSWORD", "change-me-now")
    cors_origins: list[str] = field(
        default_factory=lambda: _csv(os.getenv("CORS_ORIGINS", "http://localhost:5173"))
    )


settings = Settings()
