"""Read and clean uploaded astronomy files.

FITS files (Astropy): list HDUs, read the primary header, pick out common metadata
keywords, and load the first table HDU as a DataFrame. Kepler/TESS-style light
curves (TIME + a flux column) get light-curve cleaning.

Text tables (Pandas): CSV / TSV / whitespace TXT with leading '#' comment lines.

Cleaning never invents values: it only removes unusable rows/columns, trims text,
and converts number-like text to numbers. Every step is reported.
"""

from __future__ import annotations

import math
import warnings
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from astropy.io import fits
from astropy.table import Table

LIGHTCURVE_FLUX_COLUMNS = ("PDCSAP_FLUX", "SAP_FLUX", "FLUX")
QUALITY_COLUMNS = ("QUALITY", "SAP_QUALITY")
NORMALISED_FLUX = "FLUX_NORM"

# label shown to the user -> header keywords to try (first found wins)
METADATA_KEYWORDS: dict[str, tuple[str, ...]] = {
    "Object": ("OBJECT",),
    "Telescope": ("TELESCOP",),
    "Instrument": ("INSTRUME",),
    "Kepler ID": ("KEPLERID",),
    "TIC ID": ("TICID",),
    "RA (deg)": ("RA_OBJ", "RA"),
    "Dec (deg)": ("DEC_OBJ", "DEC"),
    "Equinox": ("EQUINOX",),
    "Effective temperature (K)": ("TEFF",),
    "Surface gravity (log g)": ("LOGG",),
    "Stellar radius (solar radii)": ("RADIUS",),
    "Kepler magnitude": ("KEPMAG",),
    "TESS magnitude": ("TESSMAG",),
    "Quarter": ("QUARTER",),
    "Sector": ("SECTOR",),
    "Observation start": ("DATE-OBS", "TSTART"),
    "Observation end": ("DATE-END", "TSTOP"),
}


class ParseError(Exception):
    """The file could not be parsed; the message is safe to show to the user."""


@dataclass
class CleaningStep:
    action: str
    detail: str
    rows_removed: int = 0


@dataclass
class ParsedDataset:
    kind: str  # "fits" | "table"
    data_type: str  # "light_curve" | "table" | "image" | "header_only"
    table: pd.DataFrame | None = None  # cleaned data
    rows_before: int = 0
    table_source: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    header: list[dict[str, Any]] = field(default_factory=list)
    hdus: list[dict[str, Any]] = field(default_factory=list)
    units: dict[str, str] = field(default_factory=dict)
    cleaning: list[CleaningStep] = field(default_factory=list)
    # light curves only
    time_column: str | None = None
    flux_column: str | None = None


# ---------------------------------------------------------------- helpers


def jsonable(value: Any) -> Any:
    """Convert numpy/pandas/astropy values into plain JSON-safe Python values."""
    if value is None or value is pd.NA or value is pd.NaT:
        return None
    if isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, float):
        return None if math.isnan(value) or math.isinf(value) else value
    if isinstance(value, (bool, int, str)):
        return value
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    if isinstance(value, (datetime, date, pd.Timestamp)):
        return value.isoformat()
    if isinstance(value, fits.card.Undefined):
        return None
    return str(value)


def _is_text_column(series: pd.Series) -> bool:
    return not (pd.api.types.is_numeric_dtype(series) or pd.api.types.is_bool_dtype(series))


# ---------------------------------------------------------------- cleaning


def clean_table(df: pd.DataFrame) -> tuple[pd.DataFrame, list[CleaningStep]]:
    """General cleaning for catalogue-style tables."""
    steps: list[CleaningStep] = []
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]

    # 1. trim text and treat empty strings as missing
    for col in df.columns:
        if _is_text_column(df[col]):
            df[col] = df[col].map(lambda v: v.strip() if isinstance(v, str) else v)
            df[col] = df[col].replace("", np.nan)

    # 2. text columns that are entirely numbers -> numeric
    converted, kept_codes = [], []
    for col in df.columns:
        series = df[col]
        if not _is_text_column(series):
            continue
        non_null = series.notna().sum()
        if non_null == 0:
            continue
        numbers = pd.to_numeric(series, errors="coerce")
        if numbers.notna().sum() != non_null:
            continue
        # Keep codes as text: leading zeros ("007") or >15 digits (e.g. Kepler's
        # koi_quarters bit-string) would be changed by converting to a number.
        text = series.dropna().astype(str)
        if text.str.fullmatch(r"[+-]?0\d+").any() or text.str.count(r"\d").gt(15).any():
            kept_codes.append(col)
            continue
        df[col] = numbers
        converted.append(col)
    if converted:
        steps.append(CleaningStep("Detected number columns",
                                  f"{len(converted)} column(s) contain only numbers"))
    if kept_codes:
        steps.append(CleaningStep("Kept codes as text",
                                  f"{_names(kept_codes)} (leading zeros or very long digit codes)"))

    # 3. infinite values -> missing
    numeric = df.select_dtypes(include="number")
    n_inf = int(np.isinf(numeric.to_numpy(dtype=float, na_value=np.nan)).sum()) if not numeric.empty else 0
    if n_inf:
        df[numeric.columns] = numeric.replace([np.inf, -np.inf], np.nan)
        steps.append(CleaningStep("Replaced infinite values", f"{n_inf} value(s) set to missing"))

    # 4. completely empty columns
    empty_cols = [c for c in df.columns if df[c].isna().all()]
    if empty_cols:
        df = df.drop(columns=empty_cols)
        steps.append(CleaningStep("Removed empty columns",
                                  f"{len(empty_cols)} column(s) had no values: {_names(empty_cols)}"))

    # 5. completely empty rows
    before = len(df)
    df = df.dropna(how="all")
    if len(df) < before:
        steps.append(CleaningStep("Removed empty rows", f"{before - len(df)} row(s)", before - len(df)))

    # 6. exact duplicate rows
    before = len(df)
    df = df.drop_duplicates()
    if len(df) < before:
        steps.append(CleaningStep("Removed duplicate rows", f"{before - len(df)} row(s)", before - len(df)))

    if not steps:
        steps.append(CleaningStep("No cleaning needed", "The table was already clean."))
    return df.reset_index(drop=True), steps


def clean_light_curve(df: pd.DataFrame, time_col: str, flux_col: str) -> tuple[pd.DataFrame, list[CleaningStep]]:
    """Light-curve cleaning: drop unusable measurements and normalise the flux."""
    steps: list[CleaningStep] = []
    df = df.copy()

    before = len(df)
    df = df[np.isfinite(df[time_col].astype(float))]
    if len(df) < before:
        steps.append(CleaningStep("Removed rows without a time", f"{before - len(df)} row(s)", before - len(df)))

    before = len(df)
    df = df[np.isfinite(df[flux_col].astype(float))]
    if len(df) < before:
        steps.append(CleaningStep(f"Removed rows without {flux_col}", f"{before - len(df)} row(s)",
                                  before - len(df)))

    quality_col = next((c for c in QUALITY_COLUMNS if c in df.columns), None)
    if quality_col:
        before = len(df)
        df = df[df[quality_col] == 0]
        if len(df) < before:
            steps.append(CleaningStep("Removed flagged measurements",
                                      f"{before - len(df)} row(s) had a non-zero {quality_col} flag",
                                      before - len(df)))

    if df.empty:
        raise ParseError("No usable light-curve measurements remain after cleaning.")

    median = float(np.median(df[flux_col].astype(float)))
    if median != 0:
        df[NORMALISED_FLUX] = df[flux_col].astype(float) / median
        steps.append(CleaningStep("Normalised flux",
                                  f"{NORMALISED_FLUX} = {flux_col} / median ({median:,.2f}), so 1.0 = normal brightness"))
    df = df.sort_values(time_col)
    return df.reset_index(drop=True), steps


def _names(cols: list[str], limit: int = 8) -> str:
    shown = ", ".join(cols[:limit])
    return shown + (f" … (+{len(cols) - limit} more)" if len(cols) > limit else "")


# ---------------------------------------------------------------- readers


def _leading_comment_lines(path: Path) -> int:
    count = 0
    with path.open("r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if line.strip() == "" or line.lstrip().startswith("#"):
                count += 1
            else:
                break
    return count


def read_text_table(path: Path) -> pd.DataFrame:
    skip = _leading_comment_lines(path)
    ext = path.suffix.lower()
    # Read every value as text; clean_table() decides which columns are numbers.
    opts = {"skiprows": skip, "dtype": str}
    try:
        if ext == ".csv":
            df = pd.read_csv(path, sep=",", **opts)
        elif ext == ".tsv":
            df = pd.read_csv(path, sep="\t", **opts)
        else:  # .txt: let pandas detect the separator, fall back to whitespace
            df = pd.read_csv(path, sep=None, engine="python", **opts)
            if df.shape[1] == 1:
                df = pd.read_csv(path, sep=r"\s+", **opts)
    except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError, ValueError) as err:
        raise ParseError(f"Could not read the table: {err}") from None
    # If rows have more values than the header has names, pandas silently turns the
    # extra leading values into a row index. Treat that as a broken table instead.
    if not isinstance(df.index, pd.RangeIndex):
        raise ParseError(
            "Could not read the table: some rows have more values than there are column names."
        )
    if df.empty or df.shape[1] == 0:
        raise ParseError("The table has no data rows.")
    return df


def _find_keyword(headers: list[fits.Header], keys: tuple[str, ...]) -> Any:
    for header in headers:
        for key in keys:
            if key in header and jsonable(header[key]) not in (None, ""):
                return jsonable(header[key])
    return None


def _table_hdu_to_frame(hdu) -> tuple[pd.DataFrame, dict[str, str]]:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # e.g. non-standard units such as "BJD - 2454833"
        table = Table.read(hdu)
    one_d = [n for n in table.colnames if len(table[n].shape) <= 1]
    units = {n: str(table[n].unit) for n in one_d if table[n].unit is not None}
    df = table[one_d].to_pandas()
    return df, units


def _is_lamost_spectrum(header: fits.Header, data) -> bool:
    return (str(header.get("TELESCOP", "")).upper() == "LAMOST" and data is not None
            and data.ndim == 2 and data.shape[0] >= 3)


def read_fits(path: Path) -> ParsedDataset:
    try:
        hdul = fits.open(path, memmap=False)
    except (OSError, ValueError) as err:
        raise ParseError(f"Could not read the FITS file: {err}") from None

    with hdul:
        ds = ParsedDataset(kind="fits", data_type="header_only")
        table_hdu = None
        image_hdu = None
        for i, hdu in enumerate(hdul):
            info: dict[str, Any] = {"index": i, "name": hdu.name or f"HDU {i}", "type": type(hdu).__name__}
            if isinstance(hdu, (fits.BinTableHDU, fits.TableHDU)):
                rows = 0 if hdu.data is None else len(hdu.data)
                info.update(rows=rows, columns=len(hdu.columns))
                if table_hdu is None and rows > 0:
                    table_hdu = (i, hdu)
            elif hdu.data is not None:
                info["shape"] = list(hdu.data.shape)
                if image_hdu is None:
                    image_hdu = (i, hdu)
            ds.hdus.append(info)

        primary = hdul[0].header
        ds.header = [
            {"key": card.keyword, "value": jsonable(card.value), "comment": card.comment}
            for card in primary.cards
            if card.keyword and card.keyword not in ("COMMENT", "HISTORY")
        ]
        headers = [primary] + [hdu.header for hdu in hdul[1:]]
        for label, keys in METADATA_KEYWORDS.items():
            value = _find_keyword(headers, keys)
            if value is not None:
                ds.metadata[label] = value

        if table_hdu is not None:
            index, hdu = table_hdu
            df, ds.units = _table_hdu_to_frame(hdu)
            ds.rows_before = len(df)
            ds.table_source = f"HDU {index} ({hdu.name})"
            flux_col = next((c for c in LIGHTCURVE_FLUX_COLUMNS if c in df.columns), None)
            if "TIME" in df.columns and flux_col:
                ds.data_type = "light_curve"
                ds.time_column, ds.flux_column = "TIME", flux_col
                ds.table, ds.cleaning = clean_light_curve(df, "TIME", flux_col)
            else:
                ds.data_type = "table"
                ds.table, ds.cleaning = clean_table(df)
        elif image_hdu is not None and _is_lamost_spectrum(primary, image_hdu[1].data):
            # LAMOST stores a 1-D spectrum as rows: flux, inverse variance, wavelength, masks
            data = image_hdu[1].data
            ds.data_type = "spectrum"
            ds.metadata["Spectrum points"] = int(data.shape[1])
            ds.metadata["Wavelength range (Å)"] = f"{float(data[2].min()):.0f} – {float(data[2].max()):.0f}"
            ds.cleaning = [CleaningStep("No table to clean",
                                        "This is a stellar spectrum; view it on the Visualize Data page.")]
        elif image_hdu is not None:
            ds.data_type = "image"
            ds.metadata["Image size"] = " × ".join(str(n) for n in image_hdu[1].data.shape)
            ds.cleaning = [CleaningStep("No table to clean", "This FITS file contains image data.")]
        else:
            ds.cleaning = [CleaningStep("No data to clean", "This FITS file only contains headers.")]
    return ds


def parse_file(path: Path, kind: str) -> ParsedDataset:
    if kind == "fits":
        return read_fits(path)
    raw = read_text_table(path)
    table, steps = clean_table(raw)
    return ParsedDataset(kind="table", data_type="table", table=table, rows_before=len(raw),
                         table_source="Text table", cleaning=steps)


# ---------------------------------------------------------------- API summary


def summarize(ds: ParsedDataset, preview_rows: int = 20) -> dict[str, Any]:
    """A JSON-safe overview of a parsed file for the frontend."""
    columns: list[dict[str, Any]] = []
    preview: dict[str, Any] = {"columns": [], "rows": []}
    df = ds.table
    if df is not None:
        for col in df.columns:
            s = df[col]
            numeric = pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s)
            info = {
                "name": col,
                "type": "number" if numeric else "text",
                "unit": ds.units.get(col),
                "missing": int(s.isna().sum()),
            }
            if numeric and s.notna().any():
                info["min"] = jsonable(s.min())
                info["max"] = jsonable(s.max())
            columns.append(info)
        head = df.head(preview_rows)
        preview = {
            "columns": [str(c) for c in head.columns],
            "rows": [[jsonable(v) for v in row] for row in head.itertuples(index=False, name=None)],
        }

    return {
        "kind": ds.kind,
        "data_type": ds.data_type,
        "table_source": ds.table_source,
        "rows_before": ds.rows_before,
        "rows_after": 0 if df is None else len(df),
        "column_count": len(columns),
        "metadata": [{"label": k, "value": v} for k, v in ds.metadata.items()],
        "header": ds.header,
        "hdus": ds.hdus,
        "cleaning": [vars(step) for step in ds.cleaning],
        "columns": columns,
        "preview": preview,
        "time_column": ds.time_column,
        "flux_column": ds.flux_column,
    }
