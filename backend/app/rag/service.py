"""Knowledge-base service: build the index (in the background) and search it."""

from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path

from app.config import get_settings
from app.rag.chunking import chunk_pages
from app.rag.documents import extract_pages, load_catalogue, pdf_path
from app.rag.embeddings import Embedder, get_embedder
from app.rag.ranking import rerank
from app.rag.store import VectorStore

INFO_FILE = "index_info.json"


class KnowledgeError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


_lock = threading.Lock()
_state: dict = {"status": "idle", "step": None, "done": 0, "total": 0, "error": None}
_stores: dict[Path, VectorStore] = {}


def _chroma_dir() -> Path:
    settings = get_settings()
    return settings.resolve(Path(settings.chroma_db_dir))


def _store() -> VectorStore:
    path = _chroma_dir()
    if path not in _stores:
        _stores[path] = VectorStore(path)
    return _stores[path]


def _read_info() -> dict | None:
    path = _chroma_dir() / INFO_FILE
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def _set(**changes) -> None:
    _state.update(changes)


def build_index(embedder: Embedder | None = None) -> dict:
    """Extract, chunk, embed and store every available document. Returns the index info."""
    settings = get_settings()
    docs = load_catalogue()
    all_chunks, per_doc, missing = [], [], []
    for n, doc in enumerate(docs, start=1):
        _set(step=f"Reading {doc.citation}", done=n - 1, total=len(docs))
        path = pdf_path(doc.id)
        if not path.exists():
            missing.append(doc.id)
            continue
        pages, skipped = extract_pages(path, doc)
        chunks = chunk_pages(doc, pages, settings.chunk_size, settings.chunk_overlap)
        all_chunks += chunks
        per_doc.append({"id": doc.id, "pages": len(pages), "chunks": len(chunks),
                        "unreadable_pages": skipped})
    if not all_chunks:
        raise KnowledgeError(
            "No documents found. Run backend/scripts/download_knowledge_base.py first.", 409)

    _set(step="Loading embedding model")
    embedder = embedder or get_embedder()
    _set(step="Creating embeddings", done=0, total=len(all_chunks))
    _store().rebuild(all_chunks, embedder, progress=lambda d, t: _set(done=d, total=t))

    info = {
        "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "embedding_model": embedder.name,
        "chunk_size": settings.chunk_size,
        "chunk_overlap": settings.chunk_overlap,
        "chunk_count": len(all_chunks),
        "documents": per_doc,
        "missing": missing,
    }
    (_chroma_dir() / INFO_FILE).write_text(json.dumps(info, indent=2), encoding="utf-8")
    return info


def _run_build(embedder: Embedder | None) -> None:
    try:
        build_index(embedder)
        _set(status="ready", step=None, error=None)
    except KnowledgeError as err:
        _set(status="error", step=None, error=err.message)
    except Exception as err:  # noqa: BLE001 - report any failure to the user
        _set(status="error", step=None, error=f"Index build failed: {err}")
    finally:
        _lock.release()


def start_build(embedder: Embedder | None = None, background: bool = True) -> None:
    if not _lock.acquire(blocking=False):
        raise KnowledgeError("The knowledge base is already being built.", 409)
    _set(status="building", step="Starting", done=0, total=0, error=None)
    if background:
        threading.Thread(target=_run_build, args=(embedder,), daemon=True).start()
    else:
        _run_build(embedder)


def status() -> dict:
    info = _read_info()
    built = {d["id"]: d for d in (info or {}).get("documents", [])}
    documents = []
    for doc in load_catalogue():
        documents.append({
            "id": doc.id,
            "group": doc.group,
            "citation": doc.citation,
            "title": doc.title,
            "year": doc.year,
            "venue": doc.venue,
            "doi": doc.doi,
            "url": doc.url,
            "topic": doc.topic,
            "downloaded": pdf_path(doc.id).exists(),
            "pages": built.get(doc.id, {}).get("pages"),
            "chunks": built.get(doc.id, {}).get("chunks"),
        })
    state = dict(_state)
    if state["status"] == "idle":
        state["status"] = "ready" if info else "not_built"
    return {"build": state, "index": info, "documents": documents}


def search(query: str, top_k: int | None = None, embedder: Embedder | None = None) -> list[dict]:
    query = query.strip()
    if not query:
        raise KnowledgeError("Please type a question or search words.")
    if len(query) > 1000:
        raise KnowledgeError("The search text is too long (max 1000 characters).")
    if _state["status"] == "building":
        raise KnowledgeError("The knowledge base is being rebuilt. Try again in a moment.", 409)
    if _read_info() is None:
        raise KnowledgeError("The knowledge base has not been built yet.", 409)
    k = max(1, min(top_k or get_settings().retrieval_top_k, 20))
    # Fetch extra candidates by meaning, then rank passages naming the asked-about object first.
    candidates = _store().search(query, embedder or get_embedder(), min(k * 6, 60))
    return rerank(candidates, query, k)
