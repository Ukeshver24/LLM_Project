"""Tests for report generation and export (Phase 10). Gemini and retrieval are faked."""

import csv
import io

import pytest
from pypdf import PdfReader

from app.llm import assistant
from app.llm.client import LLMError
from app.reports.builder import citation_coverage, data_quality
from tests.test_assistant import HITS, FakeLLM

NARRATIVE = (
    "Kepler-186 is an M1 dwarf with an effective temperature of 3788 K [Data]. Kepler-186f orbits "
    "in the habitable zone [1].\n\n"
    "- The measured transit depth agrees with the catalogue [Data].\n"
    "- Habitability is a preliminary interpretation that needs follow-up [1]."
)


@pytest.fixture
def setup(client, monkeypatch):
    assert client.post("/api/demo/load").status_code == 200
    monkeypatch.setattr(assistant.rag, "search", lambda q, k=None, e=None: [dict(h) for h in HITS])
    llm = FakeLLM(NARRATIVE)
    monkeypatch.setattr(assistant, "get_llm_client", lambda: llm)
    return llm


def create(client, **body):
    r = client.post("/api/reports", json={"target": "Kepler-186", "planet": "Kepler-186 f", **body})
    assert r.status_code == 201, r.text
    return r.json()


def test_full_report_for_kepler_186f(client, setup):
    report = create(client)
    metrics = {m["key"]: m for m in report["metrics"]}
    assert metrics["objects"]["value"] == "8 stars, 26 planets"
    assert metrics["transit_snr"]["value"] > 5
    assert metrics["data_quality"]["value"] == "High"
    assert metrics["agreement"]["value"] < 3
    assert metrics["spectrum"]["value"] == "No public spectrum"
    assert metrics["citations"]["value"] == "4 of 4 statements"
    assert all(m["method"] for m in report["metrics"])  # every number explains itself
    assert "confidence" not in str(report["metrics"]).lower()  # no invented AI-confidence score

    # the narrative was asked to use this analysis's own measurement as [Data]
    prompt = setup.calls[0][1][-1].text
    assert "Measurement from this analysis" in prompt and "ppm" in prompt
    assert report["references"][0]["citation"] == "Quintana et al. 2014"
    assert report["figures"] == ["light_curve"]
    assert report["star"]["object_id"] == "Kepler-186"
    assert len(report["planets"]) == 5 and len(report["catalogue"]) == 8
    assert report["warnings"] == []


def test_pdf_and_csv_downloads(client, setup):
    rid = create(client)["id"]
    pdf = client.get(f"/api/reports/{rid}/files/report.pdf")
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")
    assert "astromind_report_Kepler-186.pdf" in pdf.headers["content-disposition"]
    text = " ".join(page.extract_text() for page in PdfReader(io.BytesIO(pdf.content)).pages)
    for phrase in ("Astronomical Insight Report", "Summary metrics", "Transit light curve",
                   "No public spectrum", "Host star parameters", "Quintana et al. 2014", "NASA Exoplanet Archive"):
        assert phrase in text, phrase
    assert "±" in text  # unicode symbols render with the embedded font

    rows = list(csv.DictReader(io.StringIO(client.get(f"/api/reports/{rid}/files/report.csv").text)))
    sections = {r["section"] for r in rows}
    assert {"metric", "star", "planet", "transit", "reference"} <= sections
    assert client.get(f"/api/reports/{rid}/files/light_curve.png").headers["content-type"] == "image/png"


def test_report_with_spectrum(client, setup):
    report = create(client, target="Kepler-62", planet="Kepler-62 f")
    assert report["figures"] == ["light_curve", "spectrum"]
    assert report["spectrum"]["meta"]["Pipeline class"] == "K3"


def test_report_without_ai(client, setup):
    report = create(client, include_ai=False)
    assert report["narrative"] is None
    assert setup.calls == []
    assert "citations" not in {m["key"] for m in report["metrics"]}


def test_ai_failure_does_not_stop_the_report(client, setup, monkeypatch):
    class Broken:
        model = "x"

        def generate(self, *a):
            raise LLMError("Gemini's free-tier rate limit was reached.", 429)

    monkeypatch.setattr(assistant, "get_llm_client", lambda: Broken())
    report = create(client)
    assert report["narrative"] is None
    assert any("rate limit" in w for w in report["warnings"])
    assert client.get(f"/api/reports/{report['id']}/files/report.pdf").status_code == 200


def test_list_get_delete_and_errors(client, setup):
    rid = create(client, include_ai=False)["id"]
    assert [r["id"] for r in client.get("/api/reports").json()["reports"]] == [rid]
    assert client.get(f"/api/reports/{rid}").json()["target"] == "Kepler-186"
    assert client.get(f"/api/reports/{rid}/files/../../.env").status_code == 404
    assert client.get(f"/api/reports/{rid}/files/report.json").status_code == 404
    assert client.delete(f"/api/reports/{rid}").status_code == 204
    assert client.get(f"/api/reports/{rid}").status_code == 404
    assert client.get("/api/reports/not-an-id").status_code == 404
    assert client.post("/api/reports", json={"target": "Nope"}).status_code == 404
    assert client.post("/api/reports", json={"target": "Kepler-186", "planet": "Kepler-186 z"}).status_code == 404


def test_report_without_uploaded_catalogue_warns(client, monkeypatch):
    monkeypatch.setattr(assistant.rag, "search", lambda *a, **k: [])
    r = client.post("/api/reports", json={"target": "Kepler-186", "planet": "Kepler-186 f", "include_ai": False})
    assert r.status_code == 201
    assert r.json()["star"] is None
    assert any("not in the uploaded catalogue" in w for w in r.json()["warnings"])


def test_quality_rules():
    assert data_quality(None) == "Not measurable"
    assert data_quality(12) == "High" and data_quality(8) == "Moderate" and data_quality(3) == "Low"
    assert citation_coverage("A fact here [1]. Another plain statement here.\n- Bullet with data [Data]") == (2, 3)
