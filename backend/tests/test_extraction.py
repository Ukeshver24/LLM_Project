"""Tests for stellar parameter extraction and the catalogue (Phase 6), using real demo data."""

from tests.conftest import KEPLER186_DIR, SYSTEMS_DIR

PLANETS = SYSTEMS_DIR / "kepler_systems_planets_pscomppars.csv"
LC_Q3 = KEPLER186_DIR / "lightcurves" / "kplr008120608-2009350155506_llc.fits"


def stars(client, file_id):
    r = client.get(f"/api/uploads/{file_id}/stars")
    assert r.status_code == 200, r.text
    return {s["object_id"]: s for s in r.json()["stars"]}


def test_planet_table_gives_one_row_per_star(client, upload):
    result = stars(client, upload(PLANETS.name, path=PLANETS))
    assert len(result) == 8  # 26 planets around 8 stars

    k186 = result["Kepler-186"]
    assert k186["status"] == "Extracted"
    assert k186["spectral_type"] == "M1"
    assert k186["teff_k"] == 3788.0  # most common value; one planet row says 3755
    assert any("differs between rows" in n for n in k186["notes"])
    assert k186["magnitude"] == 15.138 and k186["magnitude_band"] == "V"
    assert abs(k186["ra_deg"] - 298.652736) < 1e-6
    assert k186["ra_hms"] == "19h 54m 36.66s"
    assert k186["dec_dms"].startswith("+43° 57′")
    assert len(k186["planets"]) == 5

    # the archive files Kepler-90 under KOI-351; the common name is preferred
    k90 = result["Kepler-90"]
    assert "KOI-351" in k90["aliases"]
    assert len(k90["planets"]) == 8

    # missing spectral types are reported, never invented
    k10 = result["Kepler-10"]
    assert k10["spectral_type"] is None
    assert k10["status"] == "Partial"
    assert any("spectral type" in n for n in k10["notes"])


def test_light_curve_header_gives_one_star(client, upload):
    result = stars(client, upload(LC_Q3.name, path=LC_Q3))
    assert list(result) == ["KIC 8120608"]
    star = result["KIC 8120608"]
    assert star["magnitude"] == 14.625 and star["magnitude_band"] == "Kepler"
    assert star["teff_k"] == 3755.0
    assert star["status"] == "Partial"  # FITS header has no spectral type


def test_demo_load_and_merged_catalogue(client):
    first = client.post("/api/demo/load").json()
    assert len(first["added"]) == 3
    assert client.post("/api/demo/load").json() == {"added": [], "skipped": first["added"]}

    cat = client.get("/api/catalogue").json()
    assert cat["files_skipped"] == []
    by_name = {s["object_id"]: s for s in cat["stars"]}
    assert len(by_name) == 8  # the light curve star merged into Kepler-186

    k186 = by_name["Kepler-186"]
    assert {"KIC 8120608", "KOI-571"} <= set(k186["aliases"])
    assert len(k186["sources"]) == 3
    assert k186["teff_k"] == 3788.0  # most complete source wins
    assert any("differs between sources" in n for n in k186["notes"])
    assert {"band": "Kepler", "value": 14.625} in [
        {k: m[k] for k in ("band", "value")} for m in k186["other_magnitudes"]
    ]


def test_validation_flags_bad_values(client, upload):
    csv = (
        b"name,ra,dec,vmag,sptype,teff\n"
        b"Good,10.5,-20.25,9.1,G2V,5800\n"
        b"BadRA,400,10,9,K0,5000\n"
        b"HotM,1,1,9,M2V,9000\n"
        b"Weird,1,1,9,XYZ,5000\n"
        b"NoTemp,2,2,9,G5,\n"
    )
    result = stars(client, upload("validation.csv", csv))
    assert result["Good"]["status"] == "Extracted"
    assert result["BadRA"]["status"] == "Check"
    assert any("outside 0–360" in n for n in result["BadRA"]["notes"])
    assert result["HotM"]["status"] == "Check"
    assert any("unusual for spectral class M" in n for n in result["HotM"]["notes"])
    assert result["Weird"]["status"] == "Check"
    assert result["NoTemp"]["status"] == "Partial"
    assert result["NoTemp"]["teff_k"] is None


def test_sexagesimal_coordinates_and_rows_without_names(client, upload):
    csv = b"rastr,decstr,teff\n19h54m36.66s,+43d57m17.96s,3788\n"
    star = next(iter(stars(client, upload("coords.csv", csv)).values()))
    assert star["object_id"] == "Row 1"
    assert abs(star["ra_deg"] - 298.65275) < 1e-4
    assert abs(star["dec_deg"] - 43.954989) < 1e-4


def test_table_without_star_columns_is_rejected(client, upload):
    r = client.get(f"/api/uploads/{upload('other.csv', b'x,y' + bytes([10]) + b'1,2' + bytes([10]))}/stars")
    assert r.status_code == 422
    assert "No stellar parameters found" in r.json()["detail"]


def test_catalogue_csv_download(client):
    client.post("/api/demo/load")
    r = client.get("/api/catalogue.csv")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/csv")
    lines = r.text.splitlines()
    assert lines[0].startswith("object_id,ra_deg,dec_deg,ra_hms,dec_dms,magnitude")
    assert len(lines) == 9  # header + 8 stars
    assert any(line.startswith("Kepler-186,") for line in lines)


def test_empty_catalogue(client):
    assert client.get("/api/catalogue").json() == {"stars": [], "files_used": [], "files_skipped": []}
