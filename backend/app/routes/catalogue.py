"""Stellar parameter extraction endpoints and the demo-data loader."""

from fastapi import APIRouter, HTTPException, Response

from app.astronomy.extraction import ExtractionError
from app.astronomy.parsing import ParseError
from app.services import catalogue as catalogue_service
from app.services import demo as demo_service
from app.services import uploads as upload_service

router = APIRouter(tags=["catalogue"])


@router.get("/uploads/{file_id}/stars")
def stars_in_file(file_id: str) -> dict:
    try:
        record = upload_service.get_upload(file_id)
        stars = catalogue_service.stars_for_upload(record)
    except upload_service.UploadError as err:
        raise HTTPException(status_code=err.status_code, detail=err.message) from None
    except (ParseError, ExtractionError) as err:
        raise HTTPException(status_code=422, detail=str(err)) from None
    return {"file": record, "stars": [s.to_dict() for s in stars]}


@router.get("/catalogue")
def catalogue() -> dict:
    return catalogue_service.full_catalogue()


@router.get("/catalogue.csv")
def catalogue_csv() -> Response:
    data = catalogue_service.full_catalogue()
    return Response(
        content=catalogue_service.catalogue_csv(data["stars"]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="astromind_star_catalogue.csv"'},
    )


@router.post("/demo/load")
def load_demo() -> dict:
    try:
        return demo_service.load_demo_files()
    except upload_service.UploadError as err:
        raise HTTPException(status_code=err.status_code, detail=err.message) from None
