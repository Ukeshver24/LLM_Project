"""Tests for light-curve and spectrum visualization (Phase 9), using the real demo data."""

import pytest

from tests.conftest import DEMO_DIR, KEPLER186_DIR


@pytest.fixture
def targets(client):
    r = client.get("/api/visualize/targets")
    assert r.status_code == 200
    return {t["name"]: t for t in r.json()["targets"]}


def test_targets_list_demo_data(client, targets):
    names = list(targets)
    assert names[0] == "Kepler-186"  # main demo star first
    k186 = targets["Kepler-186"]
    assert len(k186["light_curves"]) == 17
    assert k186["spectra"] == []  # LAMOST never observed Kepler-186
    assert [p["planet"] for p in k186["planets"]][-1] == "Kepler-186 f"
    assert len(targets["Kepler-452"]["spectra"]) == 1
    assert "path" not in k186["light_curves"][0]  # server paths are not exposed


def test_kepler_186f_transit_is_measured_from_real_data(client):
    r = client.get("/api/visualize/lightcurve", params={"target": "Kepler-186", "planet": "Kepler-186 f"})
    assert r.status_code == 200, r.text
    data = r.json()
    m = data["measurement"]
    assert m["transits_covered"] == 10
    assert m["snr"] > 5
    # agrees with the KOI catalogue depth (500 ppm) within 3 sigma
    assert abs(m["depth_ppm"] - m["catalogue_depth_ppm"]) < 3 * m["depth_err_ppm"]
    assert len(data["folded"]) <= 4000 and len(data["full"]) <= 4000
    assert data["binned"] and len(data["model"]) == 6
    assert data["ephemeris"]["period_days"] == pytest.approx(129.945, abs=0.01)
    assert len(data["segments"]) == 17


def test_light_curve_without_planet_and_bin_width(client):
    data = client.get("/api/visualize/lightcurve", params={"target": "Kepler-452"}).json()
    assert data["full"] and "folded" not in data
    narrow = client.get("/api/visualize/lightcurve",
                        params={"target": "Kepler-452", "planet": "Kepler-452 b", "bin_minutes": 30}).json()
    wide = client.get("/api/visualize/lightcurve",
                      params={"target": "Kepler-452", "planet": "Kepler-452 b", "bin_minutes": 180}).json()
    assert len(narrow["binned"]) > len(wide["binned"])


def test_planet_without_transit_in_data_is_reported(client):
    data = client.get("/api/visualize/lightcurve",
                      params={"target": "Kepler-442", "planet": "Kepler-442 b"}).json()
    assert data["measurement"]["depth_ppm"] is None
    assert "Not enough measurements" in data["measurement"]["note"]


def test_light_curve_errors(client):
    assert client.get("/api/visualize/lightcurve", params={"target": "Nope"}).status_code == 404
    assert client.get("/api/visualize/lightcurve",
                      params={"target": "Kepler-186", "planet": "Kepler-186 z"}).status_code == 404
    assert client.get("/api/visualize/lightcurve",
                      params={"target": "Kepler-186", "bin_minutes": 1}).status_code == 422


def test_spectra_show_temperature_pattern(client, targets):
    def spec(name, smooth=1):
        r = client.get("/api/visualize/spectrum", params={"ref": targets[name]["spectra"][0]["ref"], "smooth": smooth})
        assert r.status_code == 200, r.text
        return r.json()

    k62, k90 = spec("Kepler-62"), spec("Kepler-90")
    lines62 = {line["name"]: line["depth_percent"] for line in k62["lines"]}
    lines90 = {line["name"]: line["depth_percent"] for line in k90["lines"]}
    # cooler K star: metal lines stronger than hydrogen; hotter G star: the opposite
    assert lines62["Mg I b"] > lines62["H-beta"]
    assert lines90["H-beta"] > lines90["Mg I b"]
    assert k62["wavelength_frame"] == "vacuum"
    assert k62["meta"]["Pipeline class"] == "K3"
    assert isinstance(k62["radial_velocity_kms"], float)
    assert len(k62["points"]) <= 4000

    k10 = spec("Kepler-10")
    assert k10["radial_velocity_kms"] < -50  # Kepler-10 moves towards us at ~100 km/s
    smooth = spec("Kepler-10", smooth=9)
    assert smooth["points"][100]["y"] != k10["points"][100]["y"]


def test_unknown_or_unsafe_spectrum_ref(client):
    assert client.get("/api/visualize/spectrum", params={"ref": "demo:../../.env"}).status_code == 404
    assert client.get("/api/visualize/spectrum", params={"ref": "upload:" + "0" * 32}).status_code == 404


def test_uploaded_light_curve_and_spectrum_join_their_star(client, upload):
    lc = KEPLER186_DIR / "lightcurves" / "kplr008120608-2009350155506_llc.fits"
    upload("my_kepler186_q3.fits", path=lc)  # same data, user's own file name
    sp = DEMO_DIR / "spectra" / "Kepler-452_lamost_dr6_247708059.fits"
    upload("my_spectrum.fits", path=sp)
    t = {x["name"]: x for x in client.get("/api/visualize/targets").json()["targets"]}
    assert len(t["Kepler-186"]["light_curves"]) == 18
    assert t["Kepler-186"]["light_curves"][-1]["label"].startswith("Uploaded:")
    assert [s["label"] for s in t["Kepler-452"]["spectra"]][-1].startswith("Uploaded:")
    # the duplicated quarter is not counted twice in the analysis
    data = client.get("/api/visualize/lightcurve", params={"target": "Kepler-186"}).json()
    assert data["points"] == 59401


def test_spectrum_without_kepler_id_is_matched_by_position(client, upload):
    # Kepler-62's LAMOST header has no "kplr" id; it must still join Kepler-62 (0.6" away)
    sp = DEMO_DIR / "spectra" / "Kepler-62_lamost_dr6_572012020.fits"
    upload("Kepler-62_spectrum_LAMOST.fits", path=sp)
    t = {x["name"]: x for x in client.get("/api/visualize/targets").json()["targets"]}
    assert [s["label"] for s in t["Kepler-62"]["spectra"]][-1] == "Uploaded: Kepler-62_spectrum_LAMOST.fits"
    assert not any(name.startswith("LAMOST J") for name in t)


def test_demo_file_uploaded_again_is_not_listed_twice(client):
    client.post("/api/demo/load")  # uploads Kepler-186 Q3, which is also a demo light curve
    t = {x["name"]: x for x in client.get("/api/visualize/targets").json()["targets"]}
    assert len(t["Kepler-186"]["light_curves"]) == 17


def test_uploaded_csv_spectrum(client, upload):
    # A small made-up table, only to test the CSV reader (not shown as real data).
    rows = "\n".join(f"{4800 + i * 2},{1.0 - (0.3 if abs(4800 + i * 2 - 4861) < 3 else 0.0)}"
                     for i in range(60))
    upload("test_spectrum.csv", ("wavelength,flux\n" + rows + "\n").encode())
    t = {x["name"]: x for x in client.get("/api/visualize/targets").json()["targets"]}
    ref = t["test_spectrum.csv"]["spectra"][0]["ref"]
    data = client.get("/api/visualize/spectrum", params={"ref": ref}).json()
    assert data["wavelength_frame"].startswith("unknown")
    lines = {line["name"]: line["depth_percent"] for line in data["lines"]}
    assert lines["H-beta"] == pytest.approx(30, abs=1)
    assert lines["H-alpha"] is None  # outside the wavelength range
