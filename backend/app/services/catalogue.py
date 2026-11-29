"""Build star catalogues (and planet lists) from uploaded files."""

from __future__ import annotations

import io

import pandas as pd

from app.astronomy.extraction import (
    ExtractionError,
    Star,
    extract_planets,
    extract_stars,
    merge_catalogues,
)
from app.astronomy.parsing import ParseError, parse_file
from app.services import uploads as upload_service

CSV_COLUMNS = ["object_id", "ra_deg", "dec_deg", "ra_hms", "dec_dms", "magnitude",
               "magnitude_band", "spectral_type", "teff_k", "status", "aliases", "planets",
               "sources", "notes"]


def stars_for_upload(record: upload_service.UploadRecord) -> list[Star]:
    """Parse one upload and extract its stars (raises ParseError / ExtractionError)."""
    dataset = parse_file(upload_service.upload_path(record), record.kind)
    return extract_stars(dataset, record.original_name)


def collect() -> tuple[list[Star], list[dict], list[str], list[dict]]:
    """Merged stars, planets, files used and files skipped, from every upload."""
    all_stars: list[Star] = []
    planets: list[dict] = []
    used, skipped = [], []
    for record in upload_service.list_uploads():
        try:
            dataset = parse_file(upload_service.upload_path(record), record.kind)
            stars = extract_stars(dataset, record.original_name)
        except (ParseError, ExtractionError) as err:
            skipped.append({"file": record.original_name, "reason": str(err)})
            continue
        all_stars += stars
        if dataset.data_type == "table" and dataset.table is not None:
            planets += extract_planets(dataset.table, record.original_name)
        used.append(record.original_name)
    merged = sorted(merge_catalogues(all_stars), key=lambda s: s.object_id)
    return merged, _merge_planets(planets, merged), used, skipped


def _merge_planets(planets: list[dict], stars: list[Star]) -> list[dict]:
    """One entry per planet, named after its (merged) host star, most complete source first."""
    host_of = {}
    for star in stars:
        for name in [star.object_id, *star.aliases]:
            host_of[name] = star.object_id
    merged: dict[tuple[str, str], dict] = {}
    for p in sorted(planets, key=lambda p: -sum(v is not None for v in p.values())):
        host = host_of.get(p["host"], host_of.get(p["name"].rsplit(" ", 1)[0], p["host"]))
        letter = p["name"].rsplit(" ", 1)[-1]
        key = (host, letter)
        if key in merged:
            for k, v in p.items():  # fill gaps from other sources
                if merged[key].get(k) is None and v is not None:
                    merged[key][k] = v
        else:
            merged[key] = {**p, "host": host, "name": f"{host} {letter}"}
    return sorted(merged.values(), key=lambda p: p["name"])


def full_catalogue() -> dict:
    """Stars from every upload, merged so each real star appears once."""
    stars, _, used, skipped = collect()
    return {"stars": [s.to_dict() for s in stars], "files_used": used, "files_skipped": skipped}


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
