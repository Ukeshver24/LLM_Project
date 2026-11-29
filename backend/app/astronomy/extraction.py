"""Stellar parameter extraction: turn parsed files into a star catalogue.

For every star we extract Object ID, RA, Dec (J2000), apparent magnitude (with its
band), spectral type and effective temperature.

- Columns are found through lists of known names (aliases), case-insensitive.
- Planet/KOI tables have one row per planet, so rows are grouped per host star.
- A light-curve FITS file gives one star from its header keywords.
- Values are validated; problems are reported as notes. Missing values stay missing:
  nothing is estimated or invented.
- merge_catalogues() combines stars from several files that are the same object
  (same name, or positions within MATCH_RADIUS_ARCSEC).
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd
from astropy import units as u
from astropy.coordinates import Angle, SkyCoord

from app.astronomy.parsing import ParsedDataset, jsonable

MATCH_RADIUS_ARCSEC = 3.0

ID_ALIASES = ["hostname", "host_name", "star_name", "host", "object", "object_id", "objid",
              "main_id", "name", "target", "id", "designation", "source_id", "kepid", "tic_id"]
RA_ALIASES = ["ra", "ra_deg", "raj2000", "_raj2000", "ra_icrs", "radeg", "ra_obj"]
DEC_ALIASES = ["dec", "dec_deg", "dej2000", "_dej2000", "decj2000", "de_icrs", "dec_icrs",
               "dedeg", "dec_obj"]
RA_TEXT_ALIASES = ["rastr", "ra_str", "ra_hms", "ra_sexagesimal"]
DEC_TEXT_ALIASES = ["decstr", "dec_str", "dec_dms", "dec_sexagesimal"]
SPTYPE_ALIASES = ["st_spectype", "spectral_type", "spectype", "sptype", "sp_type", "spt",
                  "spec_type"]
TEFF_ALIASES = ["st_teff", "teff", "koi_steff", "teff_k", "t_eff", "teff_val"]
# (column names, band label) in order of preference
MAG_ALIASES: list[tuple[list[str], str]] = [
    (["sy_vmag", "vmag", "v_mag", "mag_v"], "V"),
    (["sy_kepmag", "kepmag", "koi_kepmag", "kp_mag"], "Kepler"),
    (["sy_gaiamag", "phot_g_mean_mag", "gaia_gmag"], "Gaia G"),
    (["sy_tmag", "tessmag", "tmag"], "TESS"),
    (["mag", "apparent_mag", "app_mag", "magnitude"], "unspecified"),
]

# Generous Teff ranges per spectral class, only used to flag clearly odd combinations.
CLASS_TEFF_RANGE = {
    "O": (25000, 60000), "B": (9000, 35000), "A": (7000, 11000), "F": (5800, 7700),
    "G": (5000, 6300), "K": (3700, 5400), "M": (2000, 4100),
}
SPTYPE_PATTERN = re.compile(r"^(sd|d)?([OBAFGKMLTY])", re.IGNORECASE)


class ExtractionError(Exception):
    """No stellar parameters could be extracted; message is safe to show."""


@dataclass
class Star:
    object_id: str
    ra_deg: float | None = None
    dec_deg: float | None = None
    magnitude: float | None = None
    magnitude_band: str | None = None
    spectral_type: str | None = None
    teff_k: float | None = None
    aliases: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)
    planets: list[str] = field(default_factory=list)
    other_magnitudes: list[dict[str, Any]] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    status: str = "Extracted"

    def to_dict(self) -> dict[str, Any]:
        ra_hms = dec_dms = None
        if self.ra_deg is not None and self.dec_deg is not None:
            ra_hms = Angle(self.ra_deg, u.deg).to_string(unit=u.hour, sep=("h ", "m ", "s"), precision=2)
            dec_dms = Angle(self.dec_deg, u.deg).to_string(unit=u.deg, sep=("° ", "′ ", "″"),
                                                           precision=1, alwayssign=True)
        return {
            "object_id": self.object_id,
            "ra_deg": _round(self.ra_deg, 6),
            "dec_deg": _round(self.dec_deg, 6),
            "ra_hms": ra_hms,
            "dec_dms": dec_dms,
            "magnitude": _round(self.magnitude, 3),
            "magnitude_band": self.magnitude_band,
            "spectral_type": self.spectral_type,
            "teff_k": _round(self.teff_k, 1),
            "aliases": self.aliases,
            "planets": self.planets,
            "other_magnitudes": self.other_magnitudes,
            "sources": self.sources,
            "notes": self.notes,
            "status": self.status,
        }


def _round(value: float | None, digits: int) -> float | None:
    return None if value is None else round(float(value), digits)


# ---------------------------------------------------------------- column lookup


def _find_column(df: pd.DataFrame, aliases: list[str]) -> str | None:
    lower = {str(c).lower(): c for c in df.columns}
    for alias in aliases:
        if alias in lower and df[lower[alias]].notna().any():
            return lower[alias]
    return None


def _number(value: Any) -> float | None:
    value = jsonable(value)
    if isinstance(value, bool) or value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if np.isfinite(number) else None


def _text(value: Any) -> str | None:
    value = jsonable(value)
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _most_common(values: list[Any], label: str, unit: str, notes: list[str]) -> Any:
    """Pick the most common value; add a note when rows disagree."""
    present = [v for v in values if v is not None]
    if not present:
        return None
    counts = Counter(present)
    value = counts.most_common(1)[0][0]
    if len(counts) > 1:
        shown = ", ".join(f"{v}{unit}" for v in sorted(counts, key=str))
        notes.append(f"{label} differs between rows ({shown}); showing the most common value.")
    return value


# ---------------------------------------------------------------- validation


def validate(star: Star) -> Star:
    """Check ranges and consistency; set status. Safe to call more than once."""
    notes = star.notes
    problems = False

    def problem(text: str) -> None:
        nonlocal problems
        problems = True
        if text not in notes:
            notes.append(text)

    if star.ra_deg is not None and not 0 <= star.ra_deg < 360:
        problem(f"RA {star.ra_deg} is outside 0–360°.")
    if star.dec_deg is not None and not -90 <= star.dec_deg <= 90:
        problem(f"Dec {star.dec_deg} is outside −90…+90°.")
    if star.teff_k is not None and not 2000 <= star.teff_k <= 60000:
        problem(f"Teff {star.teff_k:g} K is outside the normal stellar range (2000–60000 K).")
    if star.magnitude is not None and not -2 <= star.magnitude <= 30:
        problem(f"Magnitude {star.magnitude:g} is outside the usual range (−2…30).")
    if star.spectral_type:
        match = SPTYPE_PATTERN.match(star.spectral_type)
        if not match:
            problem(f"Spectral type '{star.spectral_type}' is not in a recognised format.")
        elif star.teff_k is not None:
            cls = match.group(2).upper()
            low_high = CLASS_TEFF_RANGE.get(cls)
            if low_high and not low_high[0] <= star.teff_k <= low_high[1]:
                problem(f"Teff {star.teff_k:g} K is unusual for spectral class {cls} "
                        f"(typical {low_high[0]}–{low_high[1]} K).")

    missing = [label for label, value in [
        ("RA/Dec", star.ra_deg if star.dec_deg is not None else None),
        ("magnitude", star.magnitude), ("spectral type", star.spectral_type),
        ("effective temperature", star.teff_k),
    ] if value is None]
    notes[:] = [n for n in notes if not n.startswith("Not in the data")]
    if missing:
        notes.append("Not in the data: " + ", ".join(missing) + ".")

    star.status = "Check" if problems else ("Partial" if missing else "Extracted")
    return star


# ---------------------------------------------------------------- extraction


def _koi_alias(kepoi_name: str | None) -> str | None:
    """'K00571.01' -> 'KOI-571'."""
    if not kepoi_name:
        return None
    m = re.match(r"K0*(\d+)\.\d+", kepoi_name)
    return f"KOI-{m.group(1)}" if m else None


def extract_from_table(df: pd.DataFrame, source: str) -> list[Star]:
    id_col = _find_column(df, ID_ALIASES)
    ra_col, dec_col = _find_column(df, RA_ALIASES), _find_column(df, DEC_ALIASES)
    ra_txt, dec_txt = _find_column(df, RA_TEXT_ALIASES), _find_column(df, DEC_TEXT_ALIASES)
    sp_col, teff_col = _find_column(df, SPTYPE_ALIASES), _find_column(df, TEFF_ALIASES)
    mag_col, mag_band = None, None
    for aliases, band in MAG_ALIASES:
        mag_col = _find_column(df, aliases)
        if mag_col:
            mag_band = band
            break

    has_coords = (ra_col and dec_col) or (ra_txt and dec_txt)
    if not id_col and not has_coords:
        raise ExtractionError("No stellar parameters found: the table needs an object name "
                              "column or RA/Dec columns.")

    lower = {str(c).lower(): c for c in df.columns}
    pl_col = lower.get("pl_name") or lower.get("kepler_name")
    koi_col = lower.get("kepoi_name")
    is_kic = id_col is not None and id_col.lower() == "kepid"

    if id_col:
        keys = df[id_col].map(_text)
        groups = [(key, df[keys == key]) for key in dict.fromkeys(keys.dropna())]
    else:
        groups = [(None, df.iloc[[i]]) for i in range(len(df))]

    stars = []
    for n, (key, rows) in enumerate(groups, start=1):
        notes: list[str] = []
        object_id = (f"KIC {key}" if is_kic else key) if key else f"Row {n}"
        star = Star(object_id=object_id, sources=[source], notes=notes)

        if ra_col and dec_col:
            star.ra_deg = _most_common([_number(v) for v in rows[ra_col]], "RA", "°", notes)
            star.dec_deg = _most_common([_number(v) for v in rows[dec_col]], "Dec", "°", notes)
        if (star.ra_deg is None or star.dec_deg is None) and ra_txt and dec_txt:
            ra_s, dec_s = _text(rows[ra_txt].iloc[0]), _text(rows[dec_txt].iloc[0])
            if ra_s and dec_s:
                try:
                    coord = SkyCoord(ra_s, dec_s, unit=(u.hourangle, u.deg))
                    star.ra_deg, star.dec_deg = float(coord.ra.deg), float(coord.dec.deg)
                except ValueError:
                    notes.append(f"Could not read coordinates '{ra_s}', '{dec_s}'.")
        if mag_col:
            star.magnitude = _most_common([_number(v) for v in rows[mag_col]], "Magnitude", "", notes)
            star.magnitude_band = mag_band if star.magnitude is not None else None
        if sp_col:
            star.spectral_type = _most_common([_text(v) for v in rows[sp_col]], "Spectral type", "", notes)
        if teff_col:
            star.teff_k = _most_common([_number(v) for v in rows[teff_col]], "Teff", " K", notes)

        if pl_col:
            planets = [p for p in (_text(v) for v in rows[pl_col]) if p]
            star.planets = sorted(dict.fromkeys(planets))
            # A planet name like "Kepler-90 i" names the host "Kepler-90".
            for planet in planets:
                host = planet.rsplit(" ", 1)[0]
                if host != star.object_id and host not in star.aliases:
                    star.aliases.append(host)
        if koi_col:
            for alias in {_koi_alias(_text(v)) for v in rows[koi_col]} - {None}:
                if alias not in star.aliases:
                    star.aliases.append(alias)
        _use_preferred_name(star)
        stars.append(validate(star))
    return stars


# Catalogue-number style names; a common name such as "Kepler-186" is preferred.
_NUMBER_NAME = re.compile(r"^(KIC|KOI-|TIC|EPIC|Gaia|2MASS|Row |Unnamed)", re.IGNORECASE)


def _preferred_name(names: list[str]) -> str:
    return next((n for n in names if not _NUMBER_NAME.match(n)), names[0])


def _use_preferred_name(star: Star) -> None:
    names = [star.object_id, *[a for a in star.aliases if a != star.object_id]]
    star.object_id = _preferred_name(names)
    star.aliases = [n for n in names if n != star.object_id]


def extract_from_fits_header(ds: ParsedDataset, source: str) -> list[Star]:
    meta = ds.metadata
    object_id = _text(meta.get("Object"))
    if not object_id and meta.get("Kepler ID") is not None:
        object_id = f"KIC {meta['Kepler ID']}"
    if not object_id and meta.get("TIC ID") is not None:
        object_id = f"TIC {meta['TIC ID']}"
    ra, dec = _number(meta.get("RA (deg)")), _number(meta.get("Dec (deg)"))
    if not object_id and (ra is None or dec is None):
        raise ExtractionError("No stellar parameters found in the FITS header "
                              "(no OBJECT name or RA/Dec keywords).")
    star = Star(object_id=object_id or "Unnamed object", ra_deg=ra, dec_deg=dec, sources=[source])
    if meta.get("Kepler ID") is not None and f"KIC {meta['Kepler ID']}" != star.object_id:
        star.aliases.append(f"KIC {meta['Kepler ID']}")
    for label, band in (("Kepler magnitude", "Kepler"), ("TESS magnitude", "TESS")):
        if _number(meta.get(label)) is not None:
            star.magnitude, star.magnitude_band = _number(meta[label]), band
            break
    star.teff_k = _number(meta.get("Effective temperature (K)"))
    return [validate(star)]


def extract_stars(ds: ParsedDataset, source: str) -> list[Star]:
    if ds.data_type == "table" and ds.table is not None:
        return extract_from_table(ds.table, source)
    return extract_from_fits_header(ds, source)


# ---------------------------------------------------------------- planets

# field -> (column aliases, unit label)
PLANET_FIELDS: dict[str, tuple[list[str], str]] = {
    "period_days": (["pl_orbper", "koi_period", "period"], "days"),
    "radius_earth": (["pl_rade", "koi_prad"], "Earth radii"),
    "semi_major_axis_au": (["pl_orbsmax", "koi_sma"], "AU"),
    "insolation_earth": (["pl_insol", "koi_insol"], "× Earth's insolation"),
    "equilibrium_temp_k": (["pl_eqt", "koi_teq"], "K"),
    "transit_depth": (["pl_trandep"], "%"),
    "transit_duration_hours": (["pl_trandur", "koi_duration"], "hours"),
    "discovery_year": (["disc_year"], ""),
}


def extract_planets(df: pd.DataFrame, source: str) -> list[dict[str, Any]]:
    """Planet rows (name, host, orbit, size, insolation …) from a planet/KOI table."""
    name_col = _find_column(df, ["pl_name", "kepler_name"])
    if not name_col:
        return []
    host_col = _find_column(df, ["hostname", "host_name"])
    disp_col = _find_column(df, ["koi_disposition", "disposition"])
    cols = {f: _find_column(df, aliases) for f, (aliases, _) in PLANET_FIELDS.items()}
    planets = []
    for _, row in df.iterrows():
        name = _text(row[name_col])
        if not name:
            continue
        planet: dict[str, Any] = {
            "name": name,
            "host": _text(row[host_col]) if host_col else name.rsplit(" ", 1)[0],
            "source": source,
        }
        if disp_col:
            planet["disposition"] = _text(row[disp_col])
        for field_name, col in cols.items():
            if col:
                planet[field_name] = _number(row[col])
        planets.append(planet)
    return planets


# ---------------------------------------------------------------- merging


def _same_star(a: Star, b: Star) -> bool:
    names_a = {a.object_id, *a.aliases}
    names_b = {b.object_id, *b.aliases}
    if names_a & names_b:
        return True
    if None in (a.ra_deg, a.dec_deg, b.ra_deg, b.dec_deg):
        return False
    sep = SkyCoord(a.ra_deg * u.deg, a.dec_deg * u.deg).separation(
        SkyCoord(b.ra_deg * u.deg, b.dec_deg * u.deg))
    return sep.arcsec <= MATCH_RADIUS_ARCSEC


def _completeness(star: Star) -> int:
    values = [star.ra_deg, star.magnitude, star.spectral_type, star.teff_k]
    return sum(v is not None for v in values)


def _format(value: Any, unit: str) -> str:
    return f"{value:g}{unit}" if isinstance(value, float) else f"{value}{unit}"


def _pick(group: list[Star], attr: str, label: str, unit: str, tol: float | None,
          notes: list[str]) -> Any:
    """Value from the first (most complete) source; note if other sources disagree."""
    found = [(getattr(s, attr), s.sources) for s in group if getattr(s, attr) is not None]
    if not found:
        return None
    chosen = found[0][0]
    differs = any(
        (abs(v - chosen) > tol) if tol is not None else v != chosen for v, _ in found[1:]
    )
    if differs:
        listed = "; ".join(f"{_format(v, unit)} ({', '.join(src)})" for v, src in found)
        notes.append(f"{label} differs between sources: {listed}. Showing {_format(chosen, unit)}.")
    return chosen


def _dedupe_planets(planets: list[str], names: set[str], preferred: str) -> list[str]:
    """'KOI-351 b' and 'Kepler-90 b' are the same planet when both hosts are this star."""
    best: dict[str, str] = {}
    for planet in planets:
        host, _, letter = planet.rpartition(" ")
        key = letter if host in names and letter else planet
        if key not in best or host == preferred:
            best[key] = planet
    return sorted(best.values())


def _combine(group: list[Star]) -> Star:
    names: list[str] = []
    for s in group:
        for n in [s.object_id, *s.aliases]:
            if n not in names:
                names.append(n)
    notes: list[str] = []
    for s in group:
        notes += [n for n in s.notes if not n.startswith("Not in the data") and n not in notes]

    star = Star(object_id=_preferred_name(names), notes=notes)
    star.aliases = [n for n in names if n != star.object_id]
    with_coords = next((s for s in group if s.ra_deg is not None and s.dec_deg is not None), None)
    if with_coords:
        star.ra_deg, star.dec_deg = with_coords.ra_deg, with_coords.dec_deg
    star.teff_k = _pick(group, "teff_k", "Teff", " K", 1.0, notes)
    star.spectral_type = _pick(group, "spectral_type", "Spectral type", "", None, notes)

    mags = [s for s in group if s.magnitude is not None]
    if mags:
        star.magnitude, star.magnitude_band = mags[0].magnitude, mags[0].magnitude_band
        same_band = [s for s in mags if s.magnitude_band == star.magnitude_band]
        _pick(same_band, "magnitude", f"{star.magnitude_band} magnitude", "", 0.01, notes)
        seen = {star.magnitude_band}
        for s in mags:
            if s.magnitude_band not in seen:
                seen.add(s.magnitude_band)
                star.other_magnitudes.append({"band": s.magnitude_band, "value": s.magnitude,
                                              "source": ", ".join(s.sources)})

    star.planets = _dedupe_planets([p for s in group for p in s.planets], set(names), star.object_id)
    star.sources = list(dict.fromkeys(src for s in group for src in s.sources))
    return validate(star)


def merge_catalogues(stars: list[Star]) -> list[Star]:
    """Combine entries that describe the same star (same name or within 3″).

    The most complete entry is used first, so its values win; differences between
    sources are reported in the notes instead of being hidden.
    """
    # Most complete first; on a tie prefer a source with a standard V-band magnitude.
    ordered = sorted(stars, key=lambda s: (_completeness(s), s.magnitude_band == "V"), reverse=True)
    groups: list[list[Star]] = []
    for star in ordered:
        group = next((g for g in groups if any(_same_star(m, star) for m in g)), None)
        if group is None:
            groups.append([star])
        else:
            group.append(star)
    return [_combine(g) for g in groups]
