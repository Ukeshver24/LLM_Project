"""Knowledge retrieval (RAG) endpoints."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.llm.assistant import find_targets
from app.rag import service
from app.services import catalogue as catalogue_service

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
    return {"query": request.query, "results": results, "data": data_for_query(request.query)}


def data_for_query(query: str) -> dict:
    """Stars named in the query and their planets, from the uploaded data."""
    stars, planets, _, _ = catalogue_service.collect()
    targets = find_targets(query, stars)
    names = {s.object_id for s in targets}
    return {"stars": [s.to_dict() for s in targets],
            "planets": [p for p in planets if p["host"] in names]}


@router.get("/planets")
def all_planets() -> dict:
    """Every planet found in the uploaded catalogue files."""
    _, planets, _, _ = catalogue_service.collect()
    return {"planets": planets}
