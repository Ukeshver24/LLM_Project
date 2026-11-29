"""Knowledge retrieval (RAG) endpoints."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.rag import service

router = APIRouter(prefix="/knowledge", tags=["knowledge"])


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    top_k: int | None = Field(default=None, ge=1, le=20)


def _fail(err: service.KnowledgeError):
    raise HTTPException(status_code=err.status_code, detail=err.message) from None


@router.get("/status")
def knowledge_status() -> dict:
    return service.status()


@router.post("/index", status_code=202)
def build_knowledge_index() -> dict:
    """Start (re)building the index in the background; poll /status for progress."""
    try:
        service.start_build()
    except service.KnowledgeError as err:
        _fail(err)
    return service.status()


@router.post("/search")
def search_knowledge(request: SearchRequest) -> dict:
    try:
        results = service.search(request.query, request.top_k)
    except service.KnowledgeError as err:
        _fail(err)
    return {"query": request.query, "results": results}
