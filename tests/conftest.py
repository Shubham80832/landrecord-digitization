"""Isolated test environment: temporary SQLite database, document store and outbox."""
import os
import tempfile

_tmp = tempfile.mkdtemp(prefix="landrecord-test-")
os.environ.update({
    "DATABASE_URL": f"sqlite:///{_tmp}/test.db",
    "DOCUMENT_STORE_PATH": f"{_tmp}/raw",
    "INTEGRATION_OUTBOX": f"{_tmp}/outbox",
    "MASTER_DATA_PATH": f"{_tmp}/no-master.json",
    "LRMIS_URL": "",
    "SEED_ADMIN_EMAIL": "admin@test.gov",
    "SEED_ADMIN_PASSWORD": "admin-password-123",
    "JWT_SECRET": "test-secret-that-is-long-enough-for-hs256-0123456789",
})

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from landrecord.api.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client


def login(client, email: str, password: str) -> dict:
    response = client.post("/api/v1/auth/login", data={"username": email, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture(scope="session")
def admin_headers(client):
    return login(client, "admin@test.gov", "admin-password-123")
