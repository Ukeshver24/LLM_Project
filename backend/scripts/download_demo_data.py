"""Download the real demonstration datasets from NASA archives.

Run from the project root:
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\download_demo_data.py

1. Main demo: Kepler-186 (data/astronomy/kepler186/)
   - kepler186_planets_pscomppars.csv: NASA Exoplanet Archive, Planetary Systems
     Composite Parameters, hostname = 'Kepler-186'
   - kepler186_koi_cumulative.csv: Kepler Objects of Interest (cumulative table)
   - lightcurves/: ALL Kepler long-cadence light curves (Q1-Q17) from MAST

2. Comparison systems (data/astronomy/kepler_systems/)
   - kepler_systems_planets_pscomppars.csv: the same table for every system in SYSTEMS
   - kepler_systems_koi_cumulative.csv: every KOI on those stars (incl. false positives)
   - lightcurves/<system>/: ONE long-cadence quarter per system, chosen because it
     contains a transit of the system's longest-period confirmed planet

Files are saved exactly as the archives return them. A manifest
(download_manifest.json) in each folder records URLs, dates and sizes.
"""

from __future__ import annotations

import io
import json
import math
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import httpx
import numpy as np
from astropy.io import fits

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ASTRO_DIR = PROJECT_ROOT / "data" / "astronomy"
MAIN_DIR = ASTRO_DIR / "kepler186"
SYSTEMS_DIR = ASTRO_DIR / "kepler_systems"

MAIN_SYSTEM = "Kepler-186"
MAIN_KIC = 8120608  # Kepler-186 = KOI-571 = KIC 8120608
SYSTEMS = [
    "Kepler-186",
    "Kepler-452",
    "Kepler-22",
    "Kepler-62",
    "Kepler-442",
    "Kepler-90",
    "Kepler-10",
    "Kepler-1649",
]

# Some systems are filed under another host name in the Planetary Systems tables.
HOST_ALIASES = {"Kepler-90": "KOI-351"}

LONG_CADENCE_HOURS = 29.4 / 60  # Kepler long-cadence sampling interval

TAP_URL = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"
MAST_LC_ROOT = "https://archive.stsci.edu/missions/kepler/lightcurves"


class Manifest:
    def __init__(self, folder: Path):
        self.folder = folder
        self.data = {
            "downloaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "files": [],
        }

    def add(self, path: Path, url: str, source: str, **extra) -> None:
        self.data["files"].append({
            "file": path.relative_to(PROJECT_ROOT).as_posix(),
            "source": source,
            "url": url,
            "bytes": path.stat().st_size,
            **extra,
        })
        print(f"  saved {path.relative_to(PROJECT_ROOT)} ({path.stat().st_size:,} bytes)")

    def save(self) -> None:
        (self.folder / "download_manifest.json").write_text(json.dumps(self.data, indent=2))


def tap_csv(client: httpx.Client, query: str) -> tuple[str, bytes]:
    response = client.get(TAP_URL, params={"query": query, "format": "csv"})
    if response.status_code != 200 or response.content.lstrip().startswith(b"<"):
        # The archive explains query errors (e.g. unknown column) in the response body.
        raise RuntimeError(f"Archive query failed:\n{response.text[:800]}")
    return str(response.url), response.content


def lc_directory_url(kic: int) -> str:
    k = f"{kic:09d}"
    return f"{MAST_LC_ROOT}/{k[:4]}/{k}/"


def list_lightcurves(client: httpx.Client, kic: int) -> list[str]:
    listing = client.get(lc_directory_url(kic))
    listing.raise_for_status()
    return sorted(set(re.findall(r'href="(kplr\d{9}-\d+_llc\.fits)"', listing.text)))


def fetch_fits(client: httpx.Client, url: str) -> bytes:
    r = client.get(url)
    r.raise_for_status()
    if not r.content.startswith(b"SIMPLE  ="):
        raise RuntimeError(f"{url} is not a FITS file")
    return r.content


def transit_in_file(content: bytes, period: float, t0: float, duration_h: float) -> float | None:
    """Return the mid-time of a transit covered by good data in this file, if any."""
    with fits.open(io.BytesIO(content)) as hdul:
        data = hdul["LIGHTCURVE"].data
        time = np.asarray(data["TIME"], dtype=float)
        flux = np.asarray(data["PDCSAP_FLUX"], dtype=float)
    good = np.isfinite(time) & np.isfinite(flux)
    time = time[good]
    if time.size == 0:
        return None
    half = duration_h / 24 / 2
    # Ask for 4 good measurements inside the transit, or fewer for very short transits
    # (a 1-hour transit can only hold about 2 long-cadence points).
    needed = max(2, min(4, int(duration_h / LONG_CADENCE_HOURS)))
    n_first = math.ceil((time.min() - t0) / period)
    n_last = math.floor((time.max() - t0) / period)
    for n in range(n_first, n_last + 1):
        mid = t0 + n * period
        if np.sum(np.abs(time - mid) <= half) >= needed:
            return float(mid)
    return None


def download_main(client: httpx.Client) -> None:
    print(f"== Main demo: {MAIN_SYSTEM} ==")
    lc_dir = MAIN_DIR / "lightcurves"
    lc_dir.mkdir(parents=True, exist_ok=True)
    manifest = Manifest(MAIN_DIR)

    url, data = tap_csv(client, f"select * from pscomppars where hostname = '{MAIN_SYSTEM}'")
    path = MAIN_DIR / "kepler186_planets_pscomppars.csv"
    path.write_bytes(data)
    manifest.add(path, url, "NASA Exoplanet Archive: Planetary Systems Composite Parameters")

    url, data = tap_csv(client, f"select * from cumulative where kepid = {MAIN_KIC}")
    path = MAIN_DIR / "kepler186_koi_cumulative.csv"
    path.write_bytes(data)
    manifest.add(path, url, "NASA Exoplanet Archive: KOI Cumulative table")

    names = list_lightcurves(client, MAIN_KIC)
    print(f"  {len(names)} long-cadence files listed")
    for name in names:
        file_url = lc_directory_url(MAIN_KIC) + name
        path = lc_dir / name
        if not path.exists():
            path.write_bytes(fetch_fits(client, file_url))
        manifest.add(path, file_url, "MAST: Kepler mission long-cadence light curve")
    manifest.save()


def download_systems(client: httpx.Client) -> None:
    print("== Comparison systems ==")
    SYSTEMS_DIR.mkdir(parents=True, exist_ok=True)
    manifest = Manifest(SYSTEMS_DIR)
    hosts = ", ".join(f"'{HOST_ALIASES.get(s, s)}'" for s in SYSTEMS)

    url, data = tap_csv(client, f"select * from pscomppars where hostname in ({hosts})")
    path = SYSTEMS_DIR / "kepler_systems_planets_pscomppars.csv"
    path.write_bytes(data)
    manifest.add(path, url, "NASA Exoplanet Archive: Planetary Systems Composite Parameters")

    # Find each system's KIC id through its confirmed KOIs, then fetch every KOI on that star.
    like = " or ".join(f"kepler_name like '{s} %'" for s in SYSTEMS)
    _, data = tap_csv(client, f"select kepid, kepler_name from cumulative where {like}")
    kic_by_system: dict[str, int] = {}
    for line in data.decode().splitlines()[1:]:
        kepid, name = line.split(",", 1)
        system = name.strip().strip('"').rsplit(" ", 1)[0]
        kic_by_system[system] = int(kepid)
    missing = [s for s in SYSTEMS if s not in kic_by_system]
    if missing:
        print(f"  note: no KOI entry found for {missing}")

    kic_list = ", ".join(str(k) for k in sorted(set(kic_by_system.values())))
    url, data = tap_csv(client, f"select * from cumulative where kepid in ({kic_list})")
    path = SYSTEMS_DIR / "kepler_systems_koi_cumulative.csv"
    path.write_bytes(data)
    manifest.add(path, url, "NASA Exoplanet Archive: KOI Cumulative table")

    # Longest-period confirmed planet per star (period, epoch, duration) from the KOI table.
    _, data = tap_csv(
        client,
        "select kepid, kepler_name, koi_period, koi_time0bk, koi_duration from cumulative "
        f"where kepid in ({kic_list}) and koi_disposition = 'CONFIRMED'",
    )
    target: dict[int, tuple[str, float, float, float]] = {}
    for line in data.decode().splitlines()[1:]:
        kepid, name, period, t0, dur = [v.strip().strip('"') for v in line.split(",")]
        if not (period and t0 and dur):
            continue
        current = target.get(int(kepid))
        if current is None or float(period) > current[1]:
            target[int(kepid)] = (name, float(period), float(t0), float(dur))

    for system, kic in kic_by_system.items():
        if system == MAIN_SYSTEM:
            continue  # all quarters already in kepler186/
        planet, period, t0, dur = target[kic]
        out_dir = SYSTEMS_DIR / "lightcurves" / system
        out_dir.mkdir(parents=True, exist_ok=True)
        existing = sorted(out_dir.glob("*_llc.fits"))
        if existing:
            path = existing[0]
            mid = transit_in_file(path.read_bytes(), period, t0, dur)
            manifest.add(path, lc_directory_url(kic) + path.name,
                         "MAST: Kepler mission long-cadence light curve", kic=kic,
                         transit_planet=planet,
                         transit_mid_bkjd=round(mid, 4) if mid is not None else None)
            continue
        print(f"  {system} (KIC {kic}): looking for a quarter with a transit of {planet} "
              f"(P = {period:.2f} d)")
        for name in list_lightcurves(client, kic):
            file_url = lc_directory_url(kic) + name
            content = fetch_fits(client, file_url)
            mid = transit_in_file(content, period, t0, dur)
            if mid is not None:
                path = out_dir / name
                path.write_bytes(content)
                manifest.add(path, file_url, "MAST: Kepler mission long-cadence light curve",
                             kic=kic, transit_planet=planet, transit_mid_bkjd=round(mid, 4))
                break
        else:
            print(f"  WARNING: no quarter with a full transit of {planet} found")
    manifest.save()


def main() -> int:
    with httpx.Client(timeout=180, follow_redirects=True) as client:
        download_main(client)
        download_systems(client)
    print("Done.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
