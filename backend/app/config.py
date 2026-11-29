"""Application settings.

All configuration comes from environment variables or the `.env` file in the
project root. Nothing secret is hard-coded here. Use `get_settings()` anywhere
in the backend to read a setting.
"""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/app/config.py -> parents[2] is the project root (LLM_Project/)
PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",  # ignore unknown variables instead of crashing
    )

    # ---- App ----
    app_name: str = "ASTROMIND – LLM"
    app_version: str = "0.1.0"
    app_env: str = "development"
    backend_host: str = "127.0.0.1"
    backend_port: int = 8000
    frontend_origin: str = "http://localhost:5173"

    # ---- Storage (relative paths are resolved from the project root) ----
    upload_dir: Path = Path("data/uploads")
    reports_dir: Path = Path("data/reports")
    knowledge_base_dir: Path = Path("data/knowledge_base")
    chroma_db_dir: Path = Path("chroma_db")
    database_url: str = "sqlite:///./astromind.db"

    # ---- Uploads ----
    max_upload_mb: int = 50

    # ---- RAG ----
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    chunk_size: int = 1000
    chunk_overlap: int = 150
    retrieval_top_k: int = 5
    # Load the embedding model in the background at startup so the first search is fast.
    preload_models: bool = True

    # ---- LLM (configured in Phase 8) ----
    llm_provider: str = ""
    llm_model: str = ""
    llm_api_key: str = ""
    llm_timeout_s: float = 60.0

    def resolve(self, path: Path) -> Path:
        """Turn a relative path from settings into an absolute path."""
        return path if path.is_absolute() else PROJECT_ROOT / path

    @property
    def llm_configured(self) -> bool:
        return bool(self.llm_provider and self.llm_model)


@lru_cache
def get_settings() -> Settings:
    """Load settings once and reuse them (cached)."""
    return Settings()
