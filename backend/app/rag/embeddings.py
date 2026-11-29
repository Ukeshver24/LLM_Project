"""Text embeddings with a local Sentence Transformers model (no API key needed)."""

from __future__ import annotations

from functools import lru_cache
from typing import Protocol

from app.config import get_settings


class Embedder(Protocol):
    name: str

    def embed(self, texts: list[str]) -> list[list[float]]: ...


class SentenceTransformerEmbedder:
    """Wraps a sentence-transformers model. Vectors are normalised (cosine similarity)."""

    def __init__(self, model_name: str):
        # Imported here because loading PyTorch is slow; only needed when embedding.
        from sentence_transformers import SentenceTransformer

        self.name = model_name
        self._model = SentenceTransformer(model_name, device="cpu")

    def embed(self, texts: list[str]) -> list[list[float]]:
        vectors = self._model.encode(texts, batch_size=32, normalize_embeddings=True,
                                     show_progress_bar=False)
        return vectors.tolist()


@lru_cache
def get_embedder() -> SentenceTransformerEmbedder:
    """Load the model once per process (first use downloads it, ~90 MB)."""
    return SentenceTransformerEmbedder(get_settings().embedding_model)
