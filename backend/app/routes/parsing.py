"""Parsing endpoint: read and clean an uploaded file."""

from fastapi import APIRouter, HTTPException

from app.astronomy.parsing import ParseError, parse_file, summarize
from app.services import uploads as upload_service

router = APIRouter(prefix="/uploads", tags=["parsing"])


@router.get("/{file_id}/parsed")
def parsed_file(file_id: str, preview_rows: int = 20) -> dict:
    try:
        record = upload_service.get_upload(file_id)
    except upload_service.UploadError as err:
        raise HTTPException(status_code=err.status_code, detail=err.message) from None

    preview_rows = max(1, min(preview_rows, 200))
    try:
        dataset = parse_file(upload_service.upload_path(record), record.kind)
    except ParseError as err:
        raise HTTPException(status_code=422, detail=str(err)) from None
    return {"file": record, **summarize(dataset, preview_rows)}
