"""Tests for the RAG knowledge base (Phase 7).

A small fake embedding model (word hashing) keeps these tests fast and offline;
the real Sentence Transformers model is checked in the end-to-end run.
"""

import hashlib
import json
import math

import pytest

from app.config import get_settings
from app.rag import service
from app.rag.chunking import chunk_pages, is_useful
from app.rag.documents import DocumentInfo, Page, clean_text, pages_from_raw
from app.rag.ranking import find_identifiers, rerank


class FakeEmbedder:
    name = "fake-hashing-embedder"

    def embed(self, texts):
        vectors = []
        for text in texts:
            v = [0.0] * 256
            for word in text.lower().split():
                word = word.strip(".,:;()")
                v[int(hashlib.md5(word.encode()).hexdigest(), 16) % 256] += 1.0
            norm = math.sqrt(sum(x * x for x in v)) or 1.0
            vectors.append([x / norm for x in v])
        return vectors


PAPER = DocumentInfo(id="paper1", group="B", citation="Doe et al. 2020", title="A paper",
                     authors="Doe", year=2020, venue="ApJ", doi="10.1/x", arxiv=None,
                     url="https://example.org/p1", topic="t")
MANUAL = DocumentInfo(id="manual1", group="C", citation="Manual 2016", title="A manual",
                      authors="Team", year=2016, venue="NASA", doi=None, arxiv=None,
                      url="https://example.org/m1", topic="t")

HABITABLE = ("Kepler-186f orbits within the habitable zone of its cool M dwarf host star, "
             "where liquid water could exist on the surface of a rocky planet. ") * 3
FITS_TEXT = ("The PDCSAP_FLUX column contains the flux after removal of instrumental "
             "systematics by the presearch data conditioning module of the pipeline. ") * 3


@pytest.fixture
def kb(tmp_path, monkeypatch):
    """A temporary knowledge base with two documents and a fresh Chroma folder."""
    kb_dir = tmp_path / "kb"
    (kb_dir / "papers").mkdir(parents=True)
    docs = [{k: getattr(d, k) for k in DocumentInfo.__dataclass_fields__} for d in (PAPER, MANUAL)]
    (kb_dir / "documents.json").write_text(json.dumps({"documents": docs}), encoding="utf-8")
    for d in (PAPER, MANUAL):
        (kb_dir / "papers" / f"{d.id}.pdf").write_bytes(b"%PDF-placeholder")

    texts = {"paper1": [HABITABLE], "manual1": [FITS_TEXT]}
    monkeypatch.setattr(service, "extract_pages",
                        lambda path, doc: (pages_from_raw(texts[doc.id], doc), []))

    settings = get_settings()
    old = (settings.knowledge_base_dir, settings.chroma_db_dir)
    settings.knowledge_base_dir, settings.chroma_db_dir = kb_dir, tmp_path / "chroma"
    service._state.update(status="idle", step=None, done=0, total=0, error=None)
    yield kb_dir
    settings.knowledge_base_dir, settings.chroma_db_dir = old
    service._state.update(status="idle", step=None, done=0, total=0, error=None)


# ------------------------------------------------------------ text processing


def test_clean_text_repairs_pdf_artefacts():
    raw = "An  Earth-­sized planet in the habit-\nable zone of Kepler-​186. ﬁrst  result"
    assert clean_text(raw) == "An Earth-sized planet in the habitable zone of Kepler-186. first result"


def test_identifiers_found_in_questions():
    assert find_identifiers("How was Kepler-452b validated?") == ["Kepler-452"]
    assert find_identifiers("Compare Kepler-62 f and KOI-571.05") == ["Kepler-62", "KOI-571"]
    assert find_identifiers("What does PDCSAP_FLUX mean for KIC 8120608?") == ["KIC 8120608", "PDCSAP_FLUX"]
    assert find_identifiers("what is a transit?") == []


def test_rerank_puts_passages_naming_the_object_first():
    hits = [
        {"text": "Validation of a different planet using statistics.", "similarity": 0.70},
        {"text": "We validate Kepler-452 b with BLENDER.", "similarity": 0.62},
    ]
    ranked = rerank(hits, "How was Kepler-452b validated?", 2)
    assert ranked[0]["mentions"] == ["Kepler-452"]
    assert ranked[0]["similarity"] == 0.62  # match % is still the real similarity
    assert ranked[1]["mentions"] == []


def test_papers_stop_at_references_but_manuals_do_not():
    raw = ["Intro text about planets.", "More results.\nReferences\nSmith 2001, ApJ", "Ref list"]
    paper_pages = pages_from_raw(raw, PAPER)
    assert [p.page for p in paper_pages] == [1, 2]
    assert "Smith" not in paper_pages[-1].text
    assert len(pages_from_raw(raw, MANUAL)) == 3


def test_chunks_keep_citation_and_skip_number_tables():
    table = "1.0 2.0 3.0 4.0 5.0 6.0 7.0 8.0 9.0 " * 20
    pages = [Page("paper1", 4, HABITABLE * 5), Page("paper1", 5, table)]
    chunks = chunk_pages(PAPER, pages, chunk_size=300, overlap=50)
    assert chunks and all(c.metadata["page"] == 4 for c in chunks)  # page 5 is a table
    assert chunks[0].metadata["citation"] == "Doe et al. 2020"
    assert chunks[0].metadata["doi"] == "10.1/x"
    assert len({c.id for c in chunks}) == len(chunks)
    assert all(len(c.text) <= 300 for c in chunks)
    assert not is_useful("too short")


# ------------------------------------------------------------ index + search


def test_build_and_search_ranks_relevant_passage_first(kb):
    service.start_build(FakeEmbedder(), background=False)
    status = service.status()
    assert status["build"]["status"] == "ready"
    assert status["index"]["chunk_count"] >= 2
    assert {d["id"]: d["downloaded"] for d in status["documents"]} == {"paper1": True, "manual1": True}

    hits = service.search("Is Kepler-186f in the habitable zone?", 2, FakeEmbedder())
    assert hits[0]["doc_id"] == "paper1"
    assert hits[0]["citation"] == "Doe et al. 2020"
    assert hits[0]["page"] == 1
    assert 0 <= hits[1]["match_percent"] <= hits[0]["match_percent"] <= 100

    hits = service.search("What does the PDCSAP_FLUX column contain?", 1, FakeEmbedder())
    assert hits[0]["doc_id"] == "manual1"


def test_search_before_build_and_bad_queries(kb, client):
    r = client.post("/api/knowledge/search", json={"query": "habitable zone"})
    assert r.status_code == 409
    assert "not been built" in r.json()["detail"]
    assert client.post("/api/knowledge/search", json={"query": ""}).status_code == 422
    assert client.post("/api/knowledge/search", json={"query": "x" * 1001}).status_code == 422


def test_status_endpoint_before_build(kb, client):
    data = client.get("/api/knowledge/status").json()
    assert data["build"]["status"] == "not_built"
    assert data["index"] is None
    assert [d["citation"] for d in data["documents"]] == ["Doe et al. 2020", "Manual 2016"]


def test_only_one_build_at_a_time(kb):
    service._lock.acquire()
    try:
        with pytest.raises(service.KnowledgeError) as err:
            service.start_build(FakeEmbedder(), background=False)
        assert err.value.status_code == 409
    finally:
        service._lock.release()


def test_missing_pdfs_are_reported(kb):
    (kb / "papers" / "manual1.pdf").unlink()
    info = service.build_index(FakeEmbedder())
    assert info["missing"] == ["manual1"]
    assert [d["id"] for d in info["documents"]] == ["paper1"]


def test_planets_endpoint_and_search_data(client, upload, monkeypatch):
    """Step 4 shows planet facts (name, temperature ...) from the uploaded NASA table."""
    from tests.conftest import SYSTEMS_DIR

    assert client.get("/api/knowledge/planets").json() == {"planets": []}
    upload("planets.csv", path=SYSTEMS_DIR / "kepler_systems_planets_pscomppars.csv")
    planets = client.get("/api/knowledge/planets").json()["planets"]
    assert len(planets) == 26
    f = next(p for p in planets if p["name"] == "Kepler-186 f")
    assert f["host"] == "Kepler-186" and f["period_days"] > 100

    from app.routes import knowledge as route
    data = route.data_for_query("Is Kepler-186f habitable?")
    assert [s["object_id"] for s in data["stars"]] == ["Kepler-186"]
    assert {p["name"] for p in data["planets"]} == {f"Kepler-186 {c}" for c in "bcdef"}
    assert route.data_for_query("What is a black hole?") == {"stars": [], "planets": []}
