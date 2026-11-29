"""Shared test setup."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import PROJECT_ROOT, get_settings
from app.main import app

DEMO_DIR = PROJECT_ROOT / "data" / "astronomy"
KEPLER186_DIR = DEMO_DIR / "kepler186"
SYSTEMS_DIR = DEMO_DIR / "kepler_systems"


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture(autouse=True)
def temp_upload_dir(tmp_path):
    """Send all uploads in tests to a temporary folder (never the real data/uploads)."""
    settings = get_settings()
    old = (settings.upload_dir, settings.max_upload_mb)
    settings.upload_dir = tmp_path
    yield tmp_path
    settings.upload_dir, settings.max_upload_mb = old


@pytest.fixture
def upload(client):
    """Upload bytes or a real file and return the new upload id."""

    def _upload(name: str, content: bytes | None = None, path: Path | None = None) -> str:
        data = path.read_bytes() if path is not None else content
        r = client.post("/api/uploads", files={"file": (name, data)})
        assert r.status_code == 201, r.text
        return r.json()["file"]["id"]

    return _upload
