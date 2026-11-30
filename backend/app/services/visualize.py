"""Which light curves and spectra exist for which star (demo data + uploads)."""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from astropy.io import fits

from app.astronomy import lightcurve as lc
from app.astronomy import spectrum as sp
from app.astronomy.parsing import ParseError
from app.config import PROJECT_ROOT
from app.services import uploads as upload_service

ASTRO = PROJECT_ROOT / "data" / "astronomy"
KOI_FILE = ASTRO / "kepler_systems" / "kepler_systems_koi_cumulative.csv"
MAIN_STAR = "Kepler-186"


class VisualizeError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


@dataclass
class Target:
    name: str
    kic: int | None = None
    light_curves: list[dict] = field(default_factory=list)  # {ref, label, path}
    spectra: list[dict] = field(default_factory=list)
    ephemerides: list[lc.Ephemeris] = field(default_factory=list)


@lru_cache
def _koi() -> pd.DataFrame:
    return pd.read_csv(KOI_FILE, comment="#") if KOI_FILE.exists() else pd.DataFrame()


def _ephemerides(kic: int) -> list[lc.Ephemeris]:
    koi = _koi()
    rows = koi[(koi.kepid == kic) & (koi.koi_disposition == "CONFIRMED")]
    return [lc.Ephemeris(planet=r.kepler_name, period_days=float(r.koi_period),
                         epoch_bkjd=float(r.koi_time0bk), duration_hours=float(r.koi_duration),
                         catalogue_depth_ppm=float(r.koi_depth) if pd.notna(r.koi_depth) else None,
                         disposition=r.koi_disposition)
            for r in rows.sort_values("koi_period").itertuples()]


def _name_for_kic(kic: int | None) -> str | None:
    koi = _koi()
    if kic is None or koi.empty:
        return None
    names = koi[(koi.kepid == kic) & koi.kepler_name.notna()].kepler_name
    return names.iloc[0].rsplit(" ", 1)[0] if len(names) else None


MATCH_ARCSEC = 3.0


def _kic_near(ra, dec) -> int | None:
    """KIC id of a known demo star within MATCH_ARCSEC of (ra, dec) in degrees, if any."""
    koi = _koi()
    if koi.empty or not isinstance(ra, (int, float)) or not isinstance(dec, (int, float)):
        return None
    stars = koi.groupby("kepid")[["ra", "dec"]].first()
    # small-angle separation in arcseconds
    d_ra = (stars.ra - ra) * np.cos(np.radians(dec))
    sep = np.hypot(d_ra, stars.dec - dec) * 3600
    best = sep.idxmin()
    return int(best) if sep[best] <= MATCH_ARCSEC else None


def _quarter_label(path: Path) -> str:
    q = fits.getheader(path).get("QUARTER")
    return f"Kepler Q{q}" if q is not None else path.name


@lru_cache
def _demo_targets() -> dict[str, Target]:
    targets: dict[str, Target] = {}
    koi = _koi()
    for kic in sorted(set(koi.kepid)) if not koi.empty else []:
        name = _name_for_kic(int(kic))
        if not name:
            continue
        t = Target(name=name, kic=int(kic), ephemerides=_ephemerides(int(kic)))
        lc_dir = ASTRO / "kepler186" / "lightcurves" if name == MAIN_STAR else \
            ASTRO / "kepler_systems" / "lightcurves" / name
        for path in sorted(lc_dir.glob("*_llc.fits")):
            t.light_curves.append({"ref": f"demo:{path.relative_to(ASTRO).as_posix()}",
                                   "label": f"{_quarter_label(path)} (NASA demo)", "path": path})
        for path in sorted((ASTRO / "spectra").glob(f"{name}_lamost*.fits")):
            t.spectra.append({"ref": f"demo:{path.relative_to(ASTRO).as_posix()}",
                              "label": "LAMOST DR6 (demo)", "path": path})
        targets[name] = t
    return targets


def _classify_upload(record) -> tuple[str | None, str | None, int | None]:
    """('light_curve'|'spectrum'|None, star name, KIC) for an uploaded file."""
    path = upload_service.upload_path(record)
    if record.kind == "fits":
        try:
            with fits.open(path, memmap=False) as hdul:
                h0 = hdul[0].header
                names = [h.name for h in hdul]
                tcomment = str(h0.get("TCOMMENT", ""))
                kic = h0.get("KEPLERID") or (int(tcomment[4:]) if tcomment.startswith("kplr") and tcomment[4:].isdigit() else None)
                obj = h0.get("OBJECT") or h0.get("DESIG")
                ra = h0.get("RA_OBJ", h0.get("RA"))
                dec = h0.get("DEC_OBJ", h0.get("DEC"))
        except (OSError, ValueError):
            return None, None, None
        if kic is None:
            kic = _kic_near(ra, dec)  # e.g. LAMOST spectra whose header has no Kepler id
        name = _name_for_kic(kic) or (str(obj).strip() if obj else None) or record.original_name
        if "LIGHTCURVE" in names:
            return "light_curve", name, kic
        return ("spectrum", name, kic) if sp.looks_like_spectrum(path) else (None, None, None)
    if sp.looks_like_spectrum(path):
        return "spectrum", record.original_name, None
    return None, None, None


def targets() -> dict[str, Target]:
    result = {name: Target(t.name, t.kic, list(t.light_curves), list(t.spectra), t.ephemerides)
              for name, t in _demo_targets().items()}
    for record in upload_service.list_uploads():
        kind, name, kic = _classify_upload(record)
        if kind is None:
            continue
        t = result.setdefault(name, Target(name=name, kic=kic, ephemerides=_ephemerides(kic) if kic else []))
        existing = t.light_curves if kind == "light_curve" else t.spectra
        if any(Path(x["path"]).name == record.original_name for x in existing):
            continue  # the same file is already in the demo data (e.g. after "Load demo data")
        entry = {"ref": f"upload:{record.id}", "label": f"Uploaded: {record.original_name}",
                 "path": upload_service.upload_path(record)}
        (t.light_curves if kind == "light_curve" else t.spectra).append(entry)
    return result


def list_targets() -> list[dict]:
    items = sorted(targets().values(), key=lambda t: (t.name != MAIN_STAR, t.name))
    return [{
        "name": t.name, "kic": t.kic,
        "light_curves": [{"ref": x["ref"], "label": x["label"]} for x in t.light_curves],
        "spectra": [{"ref": x["ref"], "label": x["label"]} for x in t.spectra],
        "planets": [vars(e) for e in t.ephemerides],
    } for t in items]


def _target(name: str) -> Target:
    t = targets().get(name)
    if t is None:
        raise VisualizeError(f"Unknown target '{name}'.", 404)
    return t


@lru_cache(maxsize=32)
def _cached_lightcurve(paths: tuple[tuple[str, float], ...], eph: tuple | None, bin_minutes: float) -> dict:
    ephemeris = lc.Ephemeris(*eph) if eph else None
    return lc.analyse([Path(p) for p, _ in paths], ephemeris, bin_minutes)


def light_curve(target: str, planet: str | None, bin_minutes: float) -> dict:
    t = _target(target)
    if not t.light_curves:
        raise VisualizeError(f"No light curve available for {target}.", 404)
    eph = None
    if planet:
        eph = next((e for e in t.ephemerides if e.planet == planet), None)
        if eph is None:
            raise VisualizeError(f"No orbit information for planet '{planet}'.", 404)
    key = tuple((str(x["path"]), x["path"].stat().st_mtime) for x in t.light_curves)
    eph_key = (eph.planet, eph.period_days, eph.epoch_bkjd, eph.duration_hours,
               eph.catalogue_depth_ppm, eph.disposition) if eph else None
    try:
        result = _cached_lightcurve(key, eph_key, float(bin_minutes))
    except ParseError as err:
        raise VisualizeError(str(err), 422) from None
    return {"target": target, "files": [x["label"] for x in t.light_curves], **result}


def spectrum(ref: str, smooth: int) -> dict:
    for t in targets().values():
        for s in t.spectra:
            if s["ref"] == ref:
                try:
                    return {"target": t.name, "label": s["label"], **sp.analyse(s["path"], smooth)}
                except ParseError as err:
                    raise VisualizeError(str(err), 422) from None
    raise VisualizeError("Unknown spectrum.", 404)
