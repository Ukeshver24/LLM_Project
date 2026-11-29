"""LLM provider client. Currently Google Gemini (REST API via httpx).

The API key is sent in a request header (never in the URL), so it does not appear
in request logs, and it is removed from any error text before it is shown.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Protocol

import httpx

from app.config import get_settings

GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta"


class LLMError(Exception):
    """A problem talking to the LLM; the message is safe to show to the user."""

    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


@dataclass
class Message:
    role: str  # "user" or "model"
    text: str


@dataclass
class LLMResult:
    text: str
    model: str
    seconds: float
    finish_reason: str | None = None
    usage: dict = field(default_factory=dict)


class LLMClient(Protocol):
    model: str

    def generate(self, system: str, messages: list[Message]) -> LLMResult: ...


class GeminiClient:
    def __init__(self, api_key: str, model: str, timeout: float = 60.0,
                 transport: httpx.BaseTransport | None = None):
        self._key = api_key
        self.model = model
        self._client = httpx.Client(timeout=timeout, transport=transport)
        self._timeout = timeout

    def _safe(self, text: str) -> str:
        return text.replace(self._key, "<API key>") if self._key else text

    def generate(self, system: str, messages: list[Message]) -> LLMResult:
        body = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": m.role, "parts": [{"text": m.text}]} for m in messages],
            "generationConfig": {"temperature": 0.2, "maxOutputTokens": 1500},
        }
        started = time.time()
        try:
            r = self._client.post(f"{GEMINI_BASE}/models/{self.model}:generateContent",
                                  headers={"x-goog-api-key": self._key}, json=body)
        except httpx.TimeoutException:
            raise LLMError(f"Gemini did not answer within {self._timeout:.0f} seconds. "
                           "Please try again.", 504) from None
        except httpx.HTTPError:
            raise LLMError("Could not connect to Gemini. Check your internet connection.", 502) from None

        if r.status_code != 200:
            raise self._error(r)
        data = r.json()
        feedback = data.get("promptFeedback", {})
        if feedback.get("blockReason"):
            raise LLMError(f"Gemini declined this request ({feedback['blockReason']}).", 422)
        candidates = data.get("candidates") or []
        if not candidates:
            raise LLMError("Gemini returned no answer. Please try again.", 502)
        cand = candidates[0]
        parts = cand.get("content", {}).get("parts", [])
        text = "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()
        finish = cand.get("finishReason")
        if finish in ("SAFETY", "RECITATION", "PROHIBITED_CONTENT", "BLOCKLIST"):
            raise LLMError(f"Gemini stopped the answer ({finish}).", 422)
        if not text:
            raise LLMError("Gemini returned an empty answer. Please try again.", 502)
        return LLMResult(text=text, model=self.model, seconds=round(time.time() - started, 2),
                         finish_reason=finish, usage=data.get("usageMetadata", {}))

    def _error(self, r: httpx.Response) -> LLMError:
        try:
            err = r.json().get("error", {})
        except ValueError:
            err = {}
        detail = self._safe(str(err.get("message", "")))[:300]
        reasons = str(err)
        if r.status_code == 400 and "API_KEY" in reasons or r.status_code == 401:
            return LLMError("The Gemini API key was rejected. Check LLM_API_KEY in your .env file.", 401)
        if r.status_code == 403:
            return LLMError("This Gemini API key is not allowed to use this model or service.", 403)
        if r.status_code == 404:
            return LLMError(f"The Gemini model '{self.model}' is not available. "
                            "Change LLM_MODEL in your .env file.", 502)
        if r.status_code == 429:
            return LLMError("Gemini's free-tier rate limit was reached. "
                            "Please wait about a minute and try again.", 429)
        if r.status_code >= 500:
            return LLMError("Gemini is having a temporary problem. Please try again shortly.", 502)
        return LLMError(f"Gemini request failed (HTTP {r.status_code}): {detail}", 502)


_client_cache: dict[tuple[str, str], GeminiClient] = {}


def get_llm_client() -> LLMClient:
    settings = get_settings()
    if not settings.llm_configured or not settings.llm_api_key:
        raise LLMError("The AI service is not configured. Set LLM_PROVIDER, LLM_MODEL and "
                       "LLM_API_KEY in your .env file.", 503)
    if settings.llm_provider.lower() != "gemini":
        raise LLMError(f"LLM provider '{settings.llm_provider}' is not supported yet "
                       "(supported: gemini).", 503)
    key = (settings.llm_model, settings.llm_api_key)
    if key not in _client_cache:
        _client_cache[key] = GeminiClient(settings.llm_api_key, settings.llm_model,
                                          timeout=settings.llm_timeout_s)
    return _client_cache[key]
