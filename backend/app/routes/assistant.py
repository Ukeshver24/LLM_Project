"""LLM reasoning endpoints: grounded astronomy Q&A."""

from dataclasses import asdict

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.config import get_settings
from app.llm.assistant import Turn, answer_question
from app.llm.client import LLMError

router = APIRouter(prefix="/assistant", tags=["assistant"])


class HistoryTurn(BaseModel):
    question: str = Field(max_length=2000)
    answer: str = Field(max_length=8000)


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    history: list[HistoryTurn] = Field(default_factory=list, max_length=10)


@router.get("/status")
def assistant_status() -> dict:
    s = get_settings()
    return {"configured": bool(s.llm_configured and s.llm_api_key),
            "provider": s.llm_provider or None, "model": s.llm_model or None}


@router.post("/ask")
def ask(request: AskRequest) -> dict:
    if not request.question.strip():
        raise HTTPException(status_code=422, detail="Please type a question.")
    try:
        result = answer_question(request.question,
                                 [Turn(t.question, t.answer) for t in request.history])
    except LLMError as err:
        raise HTTPException(status_code=err.status_code, detail=err.message) from None
    return asdict(result)
