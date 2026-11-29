"""Shared test setup."""

import os

# Tests use a fake embedder; never load the real model in the background.
os.environ["PRELOAD_MODELS"] = "false"

from pathlib import Path  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.config import PROJECT_ROOT, get_settings  # noqa: E402
from app.main import app  # noqa: E402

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
    old = (settings.upload_dir, settings.max_upload_mb, settings.reports_dir)
    settings.upload_dir = tmp_path
    settings.reports_dir = tmp_path.parent / f"{tmp_path.name}_reports"  # reports also go to a temp folder
    yield tmp_path
    settings.upload_dir, settings.max_upload_mb, settings.reports_dir = old


@pytest.fixture
def upload(client):
    """Upload bytes or a real file and return the new upload id."""

    def _upload(name: str, content: bytes | None = None, path: Path | None = None) -> str:
        data = path.read_bytes() if path is not None else content
        r = client.post("/api/uploads", files={"file": (name, data)})
        assert r.status_code == 201, r.text
        return r.json()["file"]["id"]

    return _upload
