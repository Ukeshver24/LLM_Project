"""Upload endpoints: send a file, list files, delete a file."""

from fastapi import APIRouter, File, HTTPException, Response, UploadFile

from app.config import get_settings
from app.services import uploads as service

router = APIRouter(prefix="/uploads", tags=["uploads"])


@router.get("")
def list_files() -> dict:
    return {
        "files": service.list_uploads(),
        "max_upload_mb": get_settings().max_upload_mb,
        "allowed_extensions": list(service.ALLOWED_EXTENSIONS),
    }


@router.post("", status_code=201)
def upload_file(file: UploadFile = File(...)) -> dict:
    try:
        record, log = service.save_upload(file.file, file.filename or "")
    except service.UploadError as err:
        raise HTTPException(status_code=err.status_code, detail=err.message) from None
    return {"file": record, "log": log}


@router.delete("/{file_id}", status_code=204)
def delete_file(file_id: str) -> Response:
    try:
        service.delete_upload(file_id)
    except service.UploadError as err:
        raise HTTPException(status_code=err.status_code, detail=err.message) from None
    return Response(status_code=204)
