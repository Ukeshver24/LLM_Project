"""Report generation endpoints."""

from fastapi import APIRouter, HTTPException, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.reports.builder import ReportError
from app.services import reports as service

router = APIRouter(prefix="/reports", tags=["reports"])


class ReportRequest(BaseModel):
    target: str = Field(min_length=1, max_length=200)
    planet: str | None = Field(default=None, max_length=200)
    include_ai: bool = True


def _fail(err: ReportError):
    raise HTTPException(status_code=err.status_code, detail=err.message) from None


@router.get("")
def list_reports() -> dict:
    return {"reports": service.list_reports()}


@router.post("", status_code=201)
def create_report(request: ReportRequest) -> dict:
    try:
        return service.generate(request.target, request.planet or None, request.include_ai)
    except ReportError as err:
        _fail(err)


@router.get("/{report_id}")
def get_report(report_id: str) -> dict:
    try:
        return service.get(report_id)
    except ReportError as err:
        _fail(err)


@router.get("/{report_id}/files/{name}")
def report_file(report_id: str, name: str) -> FileResponse:
    try:
        path = service.file_path(report_id, name)
    except ReportError as err:
        _fail(err)
    media = {"pdf": "application/pdf", "csv": "text/csv", "png": "image/png"}[path.suffix[1:]]
    report = service.get(report_id)
    download = f"astromind_report_{report['target']}.{path.suffix[1:]}".replace(" ", "_")
    if path.suffix == ".png":
        return FileResponse(path, media_type=media)
    return FileResponse(path, media_type=media, filename=download)


@router.delete("/{report_id}", status_code=204)
def delete_report(report_id: str) -> Response:
    try:
        service.delete(report_id)
    except ReportError as err:
        _fail(err)
    return Response(status_code=204)
