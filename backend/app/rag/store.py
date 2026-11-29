"""ChromaDB vector store for knowledge-base chunks."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.rag.chunking import Chunk
from app.rag.embeddings import Embedder

COLLECTION = "astronomy_knowledge"
BATCH = 64


class VectorStore:
    def __init__(self, path: Path):
        path.mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(
            path=str(path), settings=ChromaSettings(anonymized_telemetry=False)
        )

    def _collection(self):
        # We always pass our own vectors, so Chroma's built-in embedding function is not used.
        return self._client.get_or_create_collection(
            COLLECTION, metadata={"hnsw:space": "cosine"}, embedding_function=None
        )

    def count(self) -> int:
        return self._collection().count()

    def rebuild(self, chunks: list[Chunk], embedder: Embedder,
                progress: Callable[[int, int], None] | None = None) -> None:
        """Replace the whole collection with these chunks."""
        try:
            self._client.delete_collection(COLLECTION)
        except Exception:  # noqa: BLE001 - collection did not exist yet
            pass
        collection = self._collection()
        for start in range(0, len(chunks), BATCH):
            batch = chunks[start:start + BATCH]
            collection.add(
                ids=[c.id for c in batch],
                documents=[c.text for c in batch],
                metadatas=[c.metadata for c in batch],
                embeddings=embedder.embed([c.text for c in batch]),
            )
            if progress:
                progress(min(start + BATCH, len(chunks)), len(chunks))

    def search(self, query: str, embedder: Embedder, top_k: int) -> list[dict]:
        collection = self._collection()
        if collection.count() == 0:
            return []
        result = collection.query(
            query_embeddings=embedder.embed([query]),
            n_results=min(top_k, collection.count()),
            include=["documents", "metadatas", "distances"],
        )
        hits = []
        for chunk_id, text, meta, distance in zip(
            result["ids"][0], result["documents"][0], result["metadatas"][0], result["distances"][0]
        ):
            similarity = max(0.0, min(1.0, 1.0 - float(distance)))  # cosine distance -> similarity
            hits.append({
                "chunk_id": chunk_id,
                "text": text,
                "similarity": round(similarity, 4),
                "match_percent": round(similarity * 100),
                **meta,
            })
        return hits
