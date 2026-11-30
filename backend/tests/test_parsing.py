"""Tests for FITS / table parsing and cleaning (Phase 5), using the real demo data."""

import io

import numpy as np
from astropy.io import fits

from tests.conftest import KEPLER186_DIR, SYSTEMS_DIR

LC_Q2 = KEPLER186_DIR / "lightcurves" / "kplr008120608-2009259160929_llc.fits"


def parsed(client, file_id):
    r = client.get(f"/api/uploads/{file_id}/parsed")
    assert r.status_code == 200, r.text
    return r.json()


def test_kepler_light_curve(client, upload):
    data = parsed(client, upload(LC_Q2.name, path=LC_Q2))
    assert data["data_type"] == "light_curve"
    assert data["time_column"] == "TIME" and data["flux_column"] == "PDCSAP_FLUX"
    meta = {m["label"]: m["value"] for m in data["metadata"]}
    assert meta["Object"] == "KIC 8120608"
    assert meta["Kepler ID"] == 8120608
    assert meta["Effective temperature (K)"] == 3755
    assert meta["Quarter"] == 2
    assert [h["name"] for h in data["hdus"]] == ["PRIMARY", "LIGHTCURVE", "APERTURE"]
    # cleaning removed missing/flagged rows and normalised the flux
    assert 0 < data["rows_after"] < data["rows_before"] == 4354
    actions = [c["action"] for c in data["cleaning"]]
    assert "Normalised flux" in actions
    norm = next(c for c in data["columns"] if c["name"] == "FLUX_NORM")
    assert 0.9 < norm["min"] < 1.0 < norm["max"] < 1.1
    time = next(c for c in data["columns"] if c["name"] == "TIME")
    assert time["unit"] == "BJD - 2454833"


def test_planet_table_csv(client, upload):
    path = KEPLER186_DIR / "kepler186_planets_pscomppars.csv"
    data = parsed(client, upload(path.name, path=path))
    assert data["data_type"] == "table"
    assert data["rows_after"] == 5
    names = [c["name"] for c in data["columns"]]
    assert {"pl_name", "hostname", "st_teff", "ra", "dec"} <= set(names)
    # the archive table has many empty columns; cleaning removes them
    assert data["column_count"] < 703
    assert any(c["action"] == "Removed empty columns" for c in data["cleaning"])


def test_koi_table_with_comment_lines(client, upload):
    path = SYSTEMS_DIR / "kepler_systems_koi_cumulative.csv"
    data = parsed(client, upload(path.name, path=path))
    assert data["rows_after"] == 24
    assert "kepoi_name" in data["preview"]["columns"]
    # koi_quarters is a 32-digit code; it must stay text, not become a number
    quarters = next(c for c in data["columns"] if c["name"] == "koi_quarters")
    assert quarters["type"] == "text"


def test_codes_with_leading_zeros_stay_text(client, upload):
    data = parsed(client, upload("codes.csv", b"code,value\n007,1.5\n010,2.5\n"))
    cols = {c["name"]: c["type"] for c in data["columns"]}
    assert cols == {"code": "text", "value": "number"}
    assert data["preview"]["rows"][0][0] == "007"


def test_messy_csv_cleaning(client, upload):
    csv = (
        b"# demo\n"
        b"name , teff, mag\n"
        b" A , 5000 , 10.5\n"
        b"B,inf,11\n"
        b",,\n"
        b" A , 5000 , 10.5\n"
    )
    data = parsed(client, upload("messy.csv", csv))
    assert data["rows_before"] == 4
    assert data["rows_after"] == 2  # empty row and duplicate removed
    cols = {c["name"]: c for c in data["columns"]}
    assert set(cols) == {"name", "teff", "mag"}  # header spaces trimmed
    assert cols["teff"]["type"] == "number" and cols["teff"]["missing"] == 1  # inf -> missing
    actions = [c["action"] for c in data["cleaning"]]
    assert "Replaced infinite values" in actions
    assert "Removed empty rows" in actions
    assert "Removed duplicate rows" in actions
    assert data["preview"]["rows"][0] == ["A", 5000, 10.5]


def test_whitespace_txt_table(client, upload):
    txt = b"# catalogue\nid ra dec\nS1 10.0 -5.0\nS2 20.5 30.25\n"
    data = parsed(client, upload("cat.txt", txt))
    assert data["preview"]["columns"] == ["id", "ra", "dec"]
    assert data["rows_after"] == 2


def test_fits_image(client, upload):
    buf = io.BytesIO()
    hdu = fits.PrimaryHDU(np.zeros((4, 6), dtype=np.float32))
    hdu.header["OBJECT"] = "Test field"
    hdu.writeto(buf)
    data = parsed(client, upload("image.fits", buf.getvalue()))
    assert data["data_type"] == "image"
    meta = {m["label"]: m["value"] for m in data["metadata"]}
    assert meta["Object"] == "Test field"
    assert meta["Image size"] == "4 × 6"


def test_lamost_spectrum_is_recognised(client, upload):
    path = SYSTEMS_DIR.parent / "spectra" / "Kepler-452_lamost_dr6_247708059.fits"
    data = parsed(client, upload(path.name, path=path))
    assert data["data_type"] == "spectrum"
    meta = {m["label"]: m["value"] for m in data["metadata"]}
    assert meta["Spectrum points"] == 3909
    assert meta["Wavelength range (Å)"] == "3700 – 9099"


def test_broken_csv_gives_clear_error(client, upload):
    # every row has too many values (pandas would silently make an index of them)
    r = client.get(f"/api/uploads/{upload('bad1.csv', b'a,b' + bytes([10]) + b'1,2,3,4' + bytes([10]))}/parsed")
    assert r.status_code == 422
    assert "more values than there are column names" in r.json()["detail"]
    # one row in the middle has too many values
    bad = b"a,b\n1,2\n3,4,5,6\n"
    r = client.get(f"/api/uploads/{upload('bad2.csv', bad)}/parsed")
    assert r.status_code == 422
    assert "Could not read the table" in r.json()["detail"]


def test_unknown_upload_404(client):
    assert client.get("/api/uploads/" + "0" * 32 + "/parsed").status_code == 404
