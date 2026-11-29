"""ASTROMIND – LLM backend entry point.

Run from the `backend` folder:
    .venv\\Scripts\\python.exe -m uvicorn app.main:app --reload
Then open http://127.0.0.1:8000/docs for the interactive API page.
"""

import logging
import os
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.routes import assistant, catalogue, health, knowledge, parsing, reports, uploads, visualize

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("astromind")

# Hugging Face: no usage telemetry from this app.
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")

settings = get_settings()


def _preload_embedding_model() -> None:
    try:
        from app.rag.embeddings import get_embedder

        get_embedder()
        logger.info("Embedding model loaded.")
    except Exception:  # noqa: BLE001 - the app still works; the first search loads it instead
        logger.exception("Could not preload the embedding model.")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if settings.preload_models:
        threading.Thread(target=_preload_embedding_model, daemon=True).start()
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="LLM-powered astronomy data analysis and knowledge assistant.",
    lifespan=lifespan,
)

# CORS: allow only our own frontend (React dev server) to call this API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Make sure the data folders exist.
for folder in (settings.upload_dir, settings.reports_dir, settings.chroma_db_dir):
    settings.resolve(folder).mkdir(parents=True, exist_ok=True)


@app.exception_handler(Exception)
async def unhandled_error(request: Request, exc: Exception) -> JSONResponse:
    """Catch unexpected errors: log details on the server, send a safe message to the user."""
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error."})


# All API routes live under /api
app.include_router(health.router, prefix="/api")
app.include_router(uploads.router, prefix="/api")
app.include_router(parsing.router, prefix="/api")
app.include_router(catalogue.router, prefix="/api")
app.include_router(knowledge.router, prefix="/api")
app.include_router(assistant.router, prefix="/api")
app.include_router(visualize.router, prefix="/api")
app.include_router(reports.router, prefix="/api")


@app.get("/", include_in_schema=False)
def root() -> dict:
    return {"message": f"{settings.app_name} API is running. See /docs."}
