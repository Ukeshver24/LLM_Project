"""Light-curve analysis: stitch quarters, detrend, phase-fold and measure a transit.

Everything is computed from the real measurements. The transit depth is measured
from the folded data (median in-transit vs. nearby out-of-transit flux); the period,
epoch and duration come from the KOI catalogue.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from app.astronomy.parsing import NORMALISED_FLUX, ParseError, read_fits

MAX_POINTS = 4000


@dataclass
class Ephemeris:
    planet: str
    period_days: float
    epoch_bkjd: float  # mid-transit time, BJD - 2454833
    duration_hours: float
    catalogue_depth_ppm: float | None
    disposition: str | None = None


def load_light_curves(paths: list[Path]) -> pd.DataFrame:
    """Cleaned measurements of every file, each normalised to its own median."""
    frames = []
    for path in paths:
        ds = read_fits(path)
        if ds.data_type != "light_curve" or ds.table is None:
            raise ParseError(f"{path.name} is not a light curve.")
        df = ds.table
        err_col = f"{ds.flux_column}_ERR"
        median = float(np.median(df[ds.flux_column]))
        frames.append(pd.DataFrame({
            "time": df[ds.time_column].astype(float),
            "flux": df[NORMALISED_FLUX].astype(float),
            "flux_err": (df[err_col].astype(float) / median) if err_col in df else np.nan,
            "segment": ds.metadata.get("Quarter", ds.metadata.get("Sector", path.name)),
        }))
    data = pd.concat(frames, ignore_index=True).sort_values("time")
    # The same quarter may be present twice (e.g. a demo file that was also uploaded):
    # keep each measurement time once so no data point is counted double.
    data = data.drop_duplicates(subset="time").reset_index(drop=True)
    return data[np.isfinite(data.time) & np.isfinite(data.flux)]


def phase_hours(time: np.ndarray, eph: Ephemeris) -> np.ndarray:
    """Time from the nearest mid-transit, in hours."""
    p = eph.period_days
    return ((time - eph.epoch_bkjd + 0.5 * p) % p - 0.5 * p) * 24.0


def detrend(data: pd.DataFrame, eph: Ephemeris | None, window_days: float = 1.0) -> np.ndarray:
    """Divide by a running median (per segment), ignoring in-transit points of `eph`."""
    flux = data.flux.to_numpy(copy=True)
    masked = flux.copy()
    if eph is not None:
        masked[np.abs(phase_hours(data.time.to_numpy(), eph)) < eph.duration_hours] = np.nan
    trend = np.empty_like(flux)
    for _, idx in data.groupby("segment").indices.items():
        t = pd.to_timedelta(data.time.to_numpy()[idx], unit="D")
        s = pd.Series(masked[idx], index=t)
        rolled = s.rolling(pd.Timedelta(days=window_days), center=True, min_periods=5).median()
        trend[idx] = rolled.interpolate(limit_direction="both").to_numpy()
    trend[~np.isfinite(trend)] = 1.0
    return flux / trend


def measure_transit(dt_h: np.ndarray, flux: np.ndarray, time: np.ndarray, eph: Ephemeris) -> dict:
    dur = eph.duration_hours
    inside = np.abs(dt_h) < 0.4 * dur  # central part of the transit
    outside = (np.abs(dt_h) > 0.75 * dur) & (np.abs(dt_h) < 3 * dur)
    n_in, n_out = int(inside.sum()), int(outside.sum())
    epochs = np.round((time[inside] - eph.epoch_bkjd) / eph.period_days)
    result = {"points_in_transit": n_in, "transits_covered": int(len(np.unique(epochs)))}
    if n_in < 3 or n_out < 10:
        return {**result, "depth_ppm": None, "depth_err_ppm": None, "snr": None,
                "note": "Not enough measurements during transit to measure the depth."}
    baseline = float(np.median(flux[outside]))
    depth = 1 - float(np.median(flux[inside])) / baseline
    # error of a median ≈ 1.25 × scatter / sqrt(n)
    err = 1.2533 * float(np.std(flux[outside] / baseline)) / np.sqrt(n_in)
    out = {**result, "depth_ppm": round(depth * 1e6), "depth_err_ppm": round(err * 1e6),
           "snr": round(depth / err, 1) if err > 0 else None}
    if eph.catalogue_depth_ppm:
        out["catalogue_depth_ppm"] = round(eph.catalogue_depth_ppm)
        out["difference_sigma"] = round(abs(depth * 1e6 - eph.catalogue_depth_ppm) / (err * 1e6), 1) if err > 0 else None
    return out


def bin_series(x: np.ndarray, y: np.ndarray, width: float, lo: float, hi: float) -> list[dict]:
    edges = np.arange(lo, hi + width, width)
    idx = np.digitize(x, edges)
    out = []
    for i in range(1, len(edges)):
        sel = idx == i
        if sel.any():  # with a single transit a bin may hold just one measurement
            out.append({"x": round(float((edges[i - 1] + edges[i]) / 2), 4),
                        "y": round(float(np.median(y[sel])), 6), "n": int(sel.sum())})
    return out


def thin(x: np.ndarray, y: np.ndarray, max_points: int = MAX_POINTS, digits: int = 5) -> list[dict]:
    """Evenly spaced subset for plotting (keeps the look of the raw scatter)."""
    step = max(1, int(np.ceil(len(x) / max_points)))
    return [{"x": round(float(a), digits), "y": round(float(b), 6)} for a, b in zip(x[::step], y[::step])]


def analyse(paths: list[Path], eph: Ephemeris | None, bin_minutes: float = 60.0) -> dict:
    data = load_light_curves(paths)
    flux = detrend(data, eph)
    time = data.time.to_numpy()
    result = {
        "segments": sorted({str(s) for s in data.segment}, key=lambda s: (len(s), s)),
        "points": int(len(data)),
        "time_unit": "BKJD (BJD − 2454833, days)",
        "full": thin(time, flux),
        "scatter_ppm": round(float(np.std(flux)) * 1e6),
    }
    if eph is None:
        return result

    dt = phase_hours(time, eph)
    window = max(3 * eph.duration_hours, 6.0)
    near = np.abs(dt) <= window
    measured = measure_transit(dt, flux, time, eph)
    width = max(bin_minutes, 10.0) / 60.0
    result.update({
        "ephemeris": vars(eph),
        "window_hours": round(window, 2),
        "folded": thin(dt[near], flux[near], digits=3),
        "binned": bin_series(dt[near], flux[near], width, -window, window),
        "measurement": measured,
    })
    if measured.get("depth_ppm") is not None:
        d = 1 - measured["depth_ppm"] / 1e6
        h = eph.duration_hours / 2
        result["model"] = [{"x": -window, "y": 1.0}, {"x": -h, "y": 1.0}, {"x": -h, "y": d},
                           {"x": h, "y": d}, {"x": h, "y": 1.0}, {"x": window, "y": 1.0}]
    return result
