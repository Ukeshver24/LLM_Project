"""Copy the bundled real NASA demo files into the uploads (one click demo)."""

from __future__ import annotations

from app.config import PROJECT_ROOT
from app.services import uploads as upload_service

ASTRO = PROJECT_ROOT / "data" / "astronomy"

# Real files from data/astronomy (see data/astronomy/SOURCES.md).
DEMO_FILES = [
    # 8 star systems, 26 planets (NASA Exoplanet Archive, pscomppars)
    ASTRO / "kepler_systems" / "kepler_systems_planets_pscomppars.csv",
    # Kepler Objects of Interest for the same stars (NASA Exoplanet Archive, cumulative)
    ASTRO / "kepler_systems" / "kepler_systems_koi_cumulative.csv",
    # Kepler-186 quarter 3 light curve: contains a transit of Kepler-186 f (BKJD 306.77)
    ASTRO / "kepler186" / "lightcurves" / "kplr008120608-2009350155506_llc.fits",
]


def load_demo_files() -> dict:
    existing = {r.original_name for r in upload_service.list_uploads()}
    added, skipped = [], []
    for path in DEMO_FILES:
        if path.name in existing:
            skipped.append(path.name)
            continue
        if not path.exists():
            raise upload_service.UploadError(
                f"Demo file missing: {path.name}. Run backend/scripts/download_demo_data.py.", 500)
        with path.open("rb") as fh:
            upload_service.save_upload(fh, path.name)
        added.append(path.name)
    return {"added": added, "skipped": skipped}
