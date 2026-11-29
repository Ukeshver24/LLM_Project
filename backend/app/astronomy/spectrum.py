"""Read 1-D stellar spectra and measure absorption lines.

Supported: LAMOST low-resolution FITS (primary HDU rows: flux, inverse variance,
wavelength, and-mask, or-mask), SDSS-style FITS tables (loglam/flux/ivar), FITS tables
or CSV/TSV/TXT files with wavelength and flux columns, and 1-D FITS images with a
linear CRVAL1/CDELT1 wavelength axis.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from astropy.io import fits

from app.astronomy.parsing import ParseError, jsonable, read_text_table

MAX_POINTS = 4000
SPEED_OF_LIGHT_KMS = 299792.458

# Common absorption lines (Angstrom). Vacuum and air wavelengths differ by ~1-2 Å.
LINES = [
    {"name": "H-beta", "vacuum": 4862.68, "air": 4861.33},
    {"name": "Mg I b", "vacuum": 5185.05, "air": 5183.60},
    {"name": "Na I D", "vacuum": 5894.6, "air": 5892.9},
    {"name": "H-alpha", "vacuum": 6564.61, "air": 6562.80},
]


@dataclass
class Spectrum:
    wavelength: np.ndarray
    flux: np.ndarray
    good: np.ndarray
    vacuum: bool | None
    meta: dict = field(default_factory=dict)
    redshift: float | None = None  # from the file header (e.g. LAMOST "Z"); None if unknown


def _wave_flux_columns(names: list[str]) -> tuple[str | None, str | None, bool]:
    lower = {n.lower(): n for n in names}
    if "loglam" in lower and "flux" in lower:
        return lower["loglam"], lower["flux"], True
    wave = next((lower[n] for n in lower if n in ("wavelength", "wave", "lambda", "wl", "wavelength_a")
                 or n.startswith("wave")), None)
    flux = next((lower[n] for n in lower if n == "flux" or n.startswith("flux")), None)
    return wave, flux, False


def read_spectrum(path: Path) -> Spectrum:
    if path.suffix.lower() in (".csv", ".tsv", ".txt"):
        df = read_text_table(path)
        wave, flux, _ = _wave_flux_columns(list(df.columns))
        if not wave or not flux:
            raise ParseError("No wavelength and flux columns found in this table.")
        w = np.asarray(df[wave], dtype=float)
        f = np.asarray(df[flux], dtype=float)
        return Spectrum(w, f, np.isfinite(w) & np.isfinite(f), None, {"Source file": path.name})

    try:
        hdul = fits.open(path, memmap=False)
    except (OSError, ValueError) as err:
        raise ParseError(f"Could not read the FITS file: {err}") from None
    with hdul:
        h0 = hdul[0].header
        meta = {label: jsonable(h0[key]) for label, key in [
            ("Telescope", "TELESCOP"), ("Designation", "DESIG"), ("Object", "OBJECT"),
            ("Observation ID", "OBSID"), ("Observed", "DATE-OBS"), ("Pipeline class", "SUBCLASS"),
            ("Data release", "DATA_V"), ("SNR (g band)", "SNRG"), ("SNR (r band)", "SNRR"),
        ] if key in h0 and jsonable(h0[key]) not in (None, "")}
        vacuum = bool(h0["VACUUM"]) if "VACUUM" in h0 else None
        z = h0.get("Z")
        redshift = float(z) if isinstance(z, (int, float)) and abs(z) < 0.01 else None  # stars only
        data = hdul[0].data

        if str(h0.get("TELESCOP", "")).upper() == "LAMOST" and data is not None and data.ndim == 2:
            flux, ivar, wave, andmask = data[0], data[1], data[2], data[3]
            good = (ivar > 0) & (andmask == 0) & np.isfinite(flux)
            return Spectrum(wave.astype(float), flux.astype(float), good, vacuum, meta, redshift)

        for hdu in hdul[1:]:
            if isinstance(hdu, (fits.BinTableHDU, fits.TableHDU)) and hdu.data is not None:
                wave, flux, is_log = _wave_flux_columns(hdu.columns.names)
                if wave and flux:
                    w = np.asarray(hdu.data[wave], dtype=float).ravel()
                    f = np.asarray(hdu.data[flux], dtype=float).ravel()
                    if is_log:
                        w, vacuum = 10 ** w, True if vacuum is None else vacuum
                    good = np.isfinite(w) & np.isfinite(f)
                    if "ivar" in [c.lower() for c in hdu.columns.names]:
                        good &= np.asarray(hdu.data[[c for c in hdu.columns.names if c.lower() == "ivar"][0]]).ravel() > 0
                    return Spectrum(w, f, good, vacuum, meta)

        if data is not None and data.ndim == 1 and "CRVAL1" in h0 and "CDELT1" in h0:
            crpix = float(h0.get("CRPIX1", 1.0))
            w = float(h0["CRVAL1"]) + (np.arange(data.size) + 1 - crpix) * float(h0["CDELT1"])
            f = data.astype(float)
            return Spectrum(w, f, np.isfinite(f), vacuum, meta)
    raise ParseError("This file does not look like a 1-D spectrum (no wavelength/flux found).")


def looks_like_spectrum(path: Path) -> bool:
    try:
        read_spectrum(path)
        return True
    except ParseError:
        return False


def line_depths(spec: Spectrum, flux_norm: np.ndarray) -> list[dict]:
    """Depth of each line at its observed position (rest wavelength shifted by the
    star's radial velocity). Depth = 1 - (mean of the 2 lowest pixels within ±3 Å)
    / (median continuum 15-40 Å away)."""
    frame = "vacuum" if spec.vacuum is not False else "air"
    shift = 1 + (spec.redshift or 0.0)
    out = []
    for line in LINES:
        rest = line[frame]
        lam = rest * shift
        offset = np.abs(spec.wavelength - lam)
        core = spec.good & (offset < 3)
        cont = spec.good & (offset > 15) & (offset < 40)
        entry = {"name": line["name"], "rest_wavelength": rest, "wavelength": round(lam, 2)}
        if core.sum() >= 2 and cont.sum() >= 5:
            lowest = np.sort(flux_norm[core])[:2].mean()
            entry["depth_percent"] = round(float(1 - lowest / np.median(flux_norm[cont])) * 100, 1)
        else:
            entry["depth_percent"] = None  # line outside the observed range
        out.append(entry)
    return out


def analyse(path: Path, smooth_pixels: int = 1) -> dict:
    spec = read_spectrum(path)
    if spec.good.sum() < 10:
        raise ParseError("The spectrum has too few valid points.")
    order = np.argsort(spec.wavelength)
    spec = Spectrum(spec.wavelength[order], spec.flux[order], spec.good[order], spec.vacuum,
                    spec.meta, spec.redshift)
    flux = spec.flux / np.median(spec.flux[spec.good])

    shown = flux.copy()
    k = max(1, int(smooth_pixels))
    if k > 1:  # running mean over k pixels (good pixels only)
        f = np.where(spec.good, flux, 0.0)
        w = spec.good.astype(float)
        kernel = np.ones(k)
        shown = np.convolve(f, kernel, "same") / np.maximum(np.convolve(w, kernel, "same"), 1e-9)

    idx = np.flatnonzero(spec.good)
    step = max(1, int(np.ceil(idx.size / MAX_POINTS)))
    points = [{"x": round(float(spec.wavelength[i]), 2), "y": round(float(shown[i]), 4)} for i in idx[::step]]
    frame = "vacuum" if spec.vacuum is not False else "air"
    return {
        "points": points,
        "wavelength_range": [round(float(spec.wavelength[spec.good].min()), 1),
                             round(float(spec.wavelength[spec.good].max()), 1)],
        "wavelength_frame": frame if spec.vacuum is not None else "unknown (assumed air)",
        "smooth_pixels": k,
        "radial_velocity_kms": round(spec.redshift * SPEED_OF_LIGHT_KMS, 1) if spec.redshift is not None else None,
        "lines": line_depths(spec, flux),
        "meta": spec.meta,
    }
