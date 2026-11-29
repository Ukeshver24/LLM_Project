"""Build star catalogues from uploaded files."""

from __future__ import annotations

import io

import pandas as pd

from app.astronomy.extraction import ExtractionError, Star, extract_stars, merge_catalogues
from app.astronomy.parsing import ParseError, parse_file
from app.services import uploads as upload_service

CSV_COLUMNS = ["object_id", "ra_deg", "dec_deg", "ra_hms", "dec_dms", "magnitude",
               "magnitude_band", "spectral_type", "teff_k", "status", "aliases", "planets",
               "sources", "notes"]


def stars_for_upload(record: upload_service.UploadRecord) -> list[Star]:
    """Parse one upload and extract its stars (raises ParseError / ExtractionError)."""
    dataset = parse_file(upload_service.upload_path(record), record.kind)
    return extract_stars(dataset, record.original_name)


def full_catalogue() -> dict:
    """Stars from every upload, merged so each real star appears once."""
    all_stars: list[Star] = []
    used, skipped = [], []
    for record in upload_service.list_uploads():
        try:
            stars = stars_for_upload(record)
        except (ParseError, ExtractionError) as err:
            skipped.append({"file": record.original_name, "reason": str(err)})
            continue
        all_stars += stars
        used.append(record.original_name)
    merged = sorted(merge_catalogues(all_stars), key=lambda s: s.object_id)
    return {"stars": [s.to_dict() for s in merged], "files_used": used, "files_skipped": skipped}


def catalogue_csv(stars: list[dict]) -> str:
    rows = []
    for s in stars:
        row = {k: s.get(k) for k in CSV_COLUMNS}
        for key in ("aliases", "planets", "sources"):
            row[key] = "; ".join(s[key])
        row["notes"] = " | ".join(s["notes"])
        rows.append(row)
    buffer = io.StringIO()
    pd.DataFrame(rows, columns=CSV_COLUMNS).to_csv(buffer, index=False)
    return buffer.getvalue()
