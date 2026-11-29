"""Tests for file upload and validation (Phase 4)."""

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app

client = TestClient(app)


def make_fits_bytes() -> bytes:
    """Smallest valid FITS file: one 2880-byte header block, no data."""
    cards = [
        "SIMPLE  =                    T",
        "BITPIX  =                    8",
        "NAXIS   =                    0",
        "END",
    ]
    header = "".join(card.ljust(80) for card in cards)
    return header.ljust(2880).encode("ascii")


CSV_BYTES = b"# comment line\nobject_id,ra,dec\nA,1.0,2.0\n"


@pytest.fixture(autouse=True)
def temp_upload_dir(tmp_path):
    """Send all uploads in these tests to a temporary folder."""
    settings = get_settings()
    old = (settings.upload_dir, settings.max_upload_mb)
    settings.upload_dir = tmp_path
    yield tmp_path
    settings.upload_dir, settings.max_upload_mb = old


def post(name: str, content: bytes):
    return client.post("/api/uploads", files={"file": (name, content)})


def test_valid_fits_upload(temp_upload_dir):
    r = post("kepler.fits", make_fits_bytes())
    assert r.status_code == 201
    body = r.json()
    assert body["file"]["kind"] == "fits"
    assert body["file"]["original_name"] == "kepler.fits"
    assert body["file"]["size_bytes"] == 2880
    assert any(e["level"] == "SUCCESS" for e in body["log"])
    assert not any(e["level"] == "WARNING" for e in body["log"])
    file_id = body["file"]["id"]
    assert (temp_upload_dir / f"{file_id}.fits").exists()
    assert (temp_upload_dir / f"{file_id}.json").exists()


def test_valid_csv_upload():
    r = post("catalog.csv", CSV_BYTES)
    assert r.status_code == 201
    assert r.json()["file"]["kind"] == "table"


def test_truncated_fits_gives_warning():
    r = post("short.fits", make_fits_bytes()[:1000])
    assert r.status_code == 201
    assert any(e["level"] == "WARNING" for e in r.json()["log"])


def test_rejects_unsupported_extension():
    r = post("virus.exe", b"MZ....")
    assert r.status_code == 400
    assert "not supported" in r.json()["detail"]


def test_rejects_fake_fits():
    r = post("fake.fits", b"hello, I am not a FITS file")
    assert r.status_code == 400
    assert "FITS" in r.json()["detail"]


def test_rejects_binary_csv():
    r = post("data.csv", b"\x00\x01\x02binary")
    assert r.status_code == 400


def test_rejects_comment_only_csv():
    r = post("empty.csv", b"# only a comment\n\n")
    assert r.status_code == 400


def test_rejects_empty_file():
    r = post("empty.fits", b"")
    assert r.status_code == 400
    assert "empty" in r.json()["detail"]


def test_rejects_too_large_file(temp_upload_dir):
    get_settings().max_upload_mb = 1
    r = post("big.csv", b"a,b\n" + b"1" * (1024 * 1024))
    assert r.status_code == 413
    # nothing (not even a partial file) is left behind
    assert list(temp_upload_dir.iterdir()) == []


def test_path_tricks_stay_inside_upload_folder(temp_upload_dir):
    r = post("../../evil.csv", CSV_BYTES)
    assert r.status_code == 201
    assert r.json()["file"]["original_name"] == "evil.csv"
    stored = r.json()["file"]["stored_name"]
    assert (temp_upload_dir / stored).exists()
    assert not (temp_upload_dir.parent.parent / "evil.csv").exists()


def test_list_and_delete():
    file_id = post("catalog.csv", CSV_BYTES).json()["file"]["id"]

    listing = client.get("/api/uploads").json()
    assert [f["id"] for f in listing["files"]] == [file_id]
    assert listing["max_upload_mb"] == get_settings().max_upload_mb
    assert ".fits" in listing["allowed_extensions"]

    assert client.delete(f"/api/uploads/{file_id}").status_code == 204
    assert client.get("/api/uploads").json()["files"] == []


def test_delete_unknown_or_invalid_id():
    assert client.delete("/api/uploads/" + "0" * 32).status_code == 404
    assert client.delete("/api/uploads/not-a-valid-id").status_code == 404
