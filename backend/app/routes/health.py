"""Health check endpoint: a quick way to confirm the backend is running."""

from fastapi import APIRouter

from app.config import get_settings

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check() -> dict:
    settings = get_settings()
    return {
        "status": "ok",
        "app": settings.app_name,
        "version": settings.app_version,
        "environment": settings.app_env,
        # Report only whether an LLM is configured, never the key itself.
        "llm_configured": settings.llm_configured,
    }
