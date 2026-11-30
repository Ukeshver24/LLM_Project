"""Tests for grounded LLM question answering (Phase 8). Gemini is replaced by fakes."""

import httpx
import pytest

from app.config import get_settings
from app.llm import assistant
from app.llm.assistant import Turn, answer_question, check_citations, find_targets
from app.llm.client import GeminiClient, LLMError, LLMResult, Message
from app.rag import service as rag
from app.services import catalogue as catalogue_service

HITS = [
    {"chunk_id": "q-p4-c0", "doc_id": "quintana2014", "citation": "Quintana et al. 2014",
     "title": "An Earth-sized Planet in the Habitable Zone of a Cool Star", "page": 4,
     "text": "Kepler-186f lies in the habitable zone.", "similarity": 0.81, "match_percent": 81,
     "url": "https://arxiv.org/pdf/1404.5667", "doi": "10.1126/science.1249403", "mentions": []},
    {"chunk_id": "k-p4-c1", "doc_id": "kopparapu2013", "citation": "Kopparapu et al. 2013",
     "title": "Habitable Zones Around Main-Sequence Stars", "page": 4,
     "text": "Habitable zone boundaries depend on stellar flux.", "similarity": 0.6,
     "match_percent": 60, "url": "https://arxiv.org/pdf/1301.6674", "doi": "", "mentions": []},
]


class FakeLLM:
    model = "fake-gemini"

    def __init__(self, reply="Kepler-186f is in the habitable zone [1] and has a 129.9-day orbit [Data]."):
        self.reply = reply
        self.calls = []

    def generate(self, system, messages):
        self.calls.append((system, messages))
        return LLMResult(text=self.reply, model=self.model, seconds=0.1,
                         finish_reason="STOP", usage={"totalTokenCount": 42})


@pytest.fixture
def demo(client):
    assert client.post("/api/demo/load").status_code == 200


@pytest.fixture
def fake_search(monkeypatch):
    calls = []

    def search(query, top_k=None, embedder=None):
        calls.append(query)
        return [dict(h) for h in HITS]

    monkeypatch.setattr(assistant.rag, "search", search)
    return calls


# ------------------------------------------------------------ pipeline


def test_answer_uses_catalogue_and_literature(demo, fake_search):
    llm = FakeLLM()
    result = answer_question("Is Kepler-186f in the habitable zone?", llm=llm)

    assert result.targets == ["Kepler-186"]
    assert [p["name"] for p in result.planets][-1] == "Kepler-186 f"
    assert result.cited == ["1", "Data"]
    assert [s["number"] for s in result.sources] == [1, 2]
    assert all(step.status == "ok" for step in result.trace)
    assert [step.step for step in result.trace] == [
        "Understand the question", "Look up catalogue data", "Search the literature",
        "Generate the answer", "Check citations"]

    system, messages = llm.calls[0]
    prompt = messages[-1].text
    assert "First use the provided sources" in system
    assert "Star Kepler-186" in prompt and "KOI-571" in prompt
    assert "Planet Kepler-186 f" in prompt and "period days 129.9" in prompt
    assert "[1] Quintana et al. 2014" in prompt
    assert prompt.rstrip().endswith("QUESTION: Is Kepler-186f in the habitable zone?")


def test_follow_up_question_keeps_the_object(demo, fake_search):
    history = [Turn("Tell me about Kepler-62.", "Kepler-62 is a K2 V star [Data].")]
    llm = FakeLLM("Its effective temperature is 4925 K [Data].")
    result = answer_question("What is its temperature?", history, llm=llm)
    assert result.targets == ["Kepler-62"]
    assert "Kepler-62" in fake_search[0]  # retrieval knows what "its" refers to
    roles = [m.role for m in llm.calls[0][1]]
    assert roles == ["user", "model", "user"]


def test_without_knowledge_base_still_answers_with_warning(demo, monkeypatch):
    def not_built(*args, **kwargs):
        raise rag.KnowledgeError("The knowledge base has not been built yet.", 409)

    monkeypatch.setattr(assistant.rag, "search", not_built)
    result = answer_question("What is the temperature of Kepler-22?",
                             llm=FakeLLM("Kepler-22 has Teff 5596 K [Data]."))
    step = next(s for s in result.trace if s.step == "Search the literature")
    assert step.status == "warning"
    assert result.cited == ["Data"]


def test_no_uploaded_data(fake_search):
    result = answer_question("What is a transit?", llm=FakeLLM("A transit is a dip in brightness [2]."))
    assert result.targets == []
    assert result.trace[1].status == "warning"
    assert result.cited == ["2"]


# ------------------------------------------------------------ citation checking


def test_invalid_citations_are_removed():
    text, cited, problems = check_citations("Fact one [1]. Made up [7]. Data [Data].", 2, False)
    assert text == "Fact one [1]. Made up. Data."
    assert cited == ["1"]
    assert len(problems) == 2


def test_grouped_citations_are_split():
    text, cited, _ = check_citations("Both agree [1, 2].", 2, False)
    assert text == "Both agree [1][2]."
    assert cited == ["1", "2"]
    text, cited, _ = check_citations("A G2 star [Data, 1].", 1, True)
    assert text == "A G2 star [Data][1]."
    assert cited == ["Data", "1"]


def test_general_knowledge_label_is_kept():
    text, cited, problems = check_citations("A black hole traps light [General]. Kepler-186f is in the HZ [1].", 2, False)
    assert text == "A black hole traps light [General]. Kepler-186f is in the HZ [1]."
    assert cited == ["General", "1"] and problems == []
    text, cited, _ = check_citations("Mixed [general, 1].", 1, False)
    assert text == "Mixed [General][1]." and cited == ["General", "1"]


def test_general_question_is_answered_not_refused(fake_search):
    llm = FakeLLM("A black hole is a region where gravity is so strong that not even light escapes [General].")
    result = answer_question("What is a black hole?", llm=llm)
    assert result.cited == ["General"]
    assert result.trace[-1].status == "ok"
    assert "general knowledge" in result.trace[-1].detail
    system = llm.calls[0][0]
    assert "[General]" in system and "Never refuse" in system


def test_uncited_answer_gets_a_warning(fake_search):
    result = answer_question("What is a transit?", llm=FakeLLM("A transit is when a planet passes."))
    assert result.trace[-1].status == "warning"
    assert "no citations" in result.trace[-1].detail


def test_not_in_sources_answer_is_fine(fake_search):
    result = answer_question("Who won the 1998 World Cup?",
                             llm=FakeLLM("This is not in the available sources."))
    assert result.trace[-1].status == "ok"


# ------------------------------------------------------------ targets & planets


def test_target_matching_is_exact(demo):
    stars, *_ = catalogue_service.collect()
    assert [s.object_id for s in find_targets("Tell me about KOI-571", stars)] == ["Kepler-186"]
    assert find_targets("What about Kepler-18?", stars) == []
    assert [s.object_id for s in find_targets("kepler 452 b", stars)] == ["Kepler-452"]


def test_planets_are_merged_across_naming_schemes(demo):
    _, planets, _, _ = catalogue_service.collect()
    k90 = [p["name"] for p in planets if p["host"] == "Kepler-90"]
    assert len(k90) == 8 and "Kepler-90 i" in k90
    f = next(p for p in planets if p["name"] == "Kepler-186 f")
    assert round(f["period_days"], 1) == 129.9
    assert f["disposition"] == "CONFIRMED"  # filled in from the KOI table


# ------------------------------------------------------------ API


def test_ask_endpoint(client, demo, fake_search, monkeypatch):
    monkeypatch.setattr(assistant, "get_llm_client", lambda: FakeLLM())
    r = client.post("/api/assistant/ask", json={"question": "Is Kepler-186f habitable?"})
    assert r.status_code == 200
    body = r.json()
    assert body["cited"] == ["1", "Data"]
    assert body["sources"][0]["citation"] == "Quintana et al. 2014"
    assert body["trace"][0]["step"] == "Understand the question"


def test_ask_when_llm_not_configured(client, fake_search):
    settings = get_settings()
    old = settings.llm_model
    settings.llm_model = ""
    try:
        r = client.post("/api/assistant/ask", json={"question": "Hello?"})
        assert r.status_code == 503
        assert "not configured" in r.json()["detail"]
        assert client.get("/api/assistant/status").json()["configured"] is False
    finally:
        settings.llm_model = old


def test_ask_validation(client):
    assert client.post("/api/assistant/ask", json={"question": ""}).status_code == 422
    assert client.post("/api/assistant/ask", json={"question": "x" * 1001}).status_code == 422


# ------------------------------------------------------------ Gemini client (fake network)


def gemini(handler):
    return GeminiClient("SECRET-KEY-123", "gemini-test", transport=httpx.MockTransport(handler))


def test_gemini_parses_answer_and_skips_thoughts():
    def handler(request):
        assert request.headers["x-goog-api-key"] == "SECRET-KEY-123"
        assert "SECRET" not in str(request.url)  # key never in the URL
        return httpx.Response(200, json={
            "candidates": [{"finishReason": "STOP", "content": {"parts": [
                {"text": "thinking...", "thought": True}, {"text": "Answer [1]."}]}}],
            "usageMetadata": {"totalTokenCount": 10}})

    result = gemini(handler).generate("sys", [Message("user", "q")])
    assert result.text == "Answer [1]."
    assert result.usage["totalTokenCount"] == 10


@pytest.mark.parametrize("status,body,expected_status,phrase", [
    (429, {"error": {"status": "RESOURCE_EXHAUSTED", "message": "quota"}}, 429, "rate limit"),
    (400, {"error": {"status": "INVALID_ARGUMENT", "message": "API key not valid",
                     "details": [{"reason": "API_KEY_INVALID"}]}}, 401, "key was rejected"),
    (404, {"error": {"message": "not found"}}, 502, "not available"),
    (500, {"error": {"message": "boom"}}, 502, "temporary problem"),
    (418, {"error": {"message": "bad SECRET-KEY-123 here"}}, 502, "<API key>"),
])
def test_gemini_errors_are_friendly_and_hide_the_key(status, body, expected_status, phrase):
    with pytest.raises(LLMError) as err:
        gemini(lambda request: httpx.Response(status, json=body)).generate("s", [Message("user", "q")])
    assert err.value.status_code == expected_status
    assert phrase in err.value.message
    assert "SECRET-KEY-123" not in err.value.message


def test_gemini_timeout():
    def handler(request):
        raise httpx.ReadTimeout("slow", request=request)

    with pytest.raises(LLMError) as err:
        gemini(handler).generate("s", [Message("user", "q")])
    assert err.value.status_code == 504
