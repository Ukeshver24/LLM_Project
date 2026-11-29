"""Data visualization endpoints: light curves and spectra."""

from fastapi import APIRouter, HTTPException, Query

from app.services import visualize as service

router = APIRouter(prefix="/visualize", tags=["visualize"])


def _fail(err: service.VisualizeError):
    raise HTTPException(status_code=err.status_code, detail=err.message) from None


@router.get("/targets")
def visualize_targets() -> dict:
    return {"targets": service.list_targets()}


@router.get("/lightcurve")
def visualize_light_curve(target: str, planet: str | None = None,
                          bin_minutes: float = Query(60.0, ge=10, le=360)) -> dict:
    try:
        return service.light_curve(target, planet, bin_minutes)
    except service.VisualizeError as err:
        _fail(err)


@router.get("/spectrum")
def visualize_spectrum(ref: str, smooth: int = Query(1, ge=1, le=25)) -> dict:
    try:
        return service.spectrum(ref, smooth)
    except service.VisualizeError as err:
        _fail(err)
