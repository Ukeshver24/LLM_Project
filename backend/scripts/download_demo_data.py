"""Download the real Kepler-186 demonstration dataset from NASA archives.

Run from the project root:
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\download_demo_data.py

Downloads into data/astronomy/kepler186/:
  1. kepler186_planets_pscomppars.csv: NASA Exoplanet Archive, Planetary Systems
     Composite Parameters table, all planets with hostname = 'Kepler-186'.
  2. kepler186_koi_cumulative.csv: NASA Exoplanet Archive, Kepler Objects of
     Interest (cumulative table) for the star's KIC id.
  3. lightcurves/kplr008120608-*_llc.fits: Kepler long-cadence light curves
     from MAST (Mikulski Archive for Space Telescopes).

Nothing is modified: files are saved exactly as the archives return them.
A manifest (download_manifest.json) records URLs, dates and file sizes.
"""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import httpx

PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = PROJECT_ROOT / "data" / "astronomy" / "kepler186"
LC_DIR = OUT_DIR / "lightcurves"

KIC_ID = 8120608  # Kepler Input Catalog id of Kepler-186 (= KOI-571)
TAP_URL = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"

# All columns are downloaded (select *) so the files are complete, unmodified
# archive records; the app picks the columns it needs when parsing.


def lc_directory_url() -> str:
    kic = f"{KIC_ID:09d}"
    return f"https://archive.stsci.edu/missions/kepler/lightcurves/{kic[:4]}/{kic}/"


def tap_csv(client: httpx.Client, query: str) -> tuple[str, bytes]:
    response = client.get(TAP_URL, params={"query": query, "format": "csv"})
    if response.status_code != 200 or response.content.lstrip().startswith(b"<"):
        # The archive explains query errors (e.g. unknown column) in the response body.
        raise RuntimeError(f"Archive query failed:\n{response.text[:800]}")
    return str(response.url), response.content


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    LC_DIR.mkdir(parents=True, exist_ok=True)
    manifest = {
        "downloaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "files": [],
    }

    def record(path: Path, url: str, source: str) -> None:
        manifest["files"].append({
            "file": path.relative_to(PROJECT_ROOT).as_posix(),
            "source": source,
            "url": url,
            "bytes": path.stat().st_size,
        })
        print(f"  saved {path.relative_to(PROJECT_ROOT)} ({path.stat().st_size:,} bytes)")

    with httpx.Client(timeout=120, follow_redirects=True) as client:
        print("1) NASA Exoplanet Archive: Kepler-186 planets (pscomppars)")
        q = "select * from pscomppars where hostname = 'Kepler-186'"
        url, data = tap_csv(client, q)
        path = OUT_DIR / "kepler186_planets_pscomppars.csv"
        path.write_bytes(data)
        record(path, url, "NASA Exoplanet Archive: Planetary Systems Composite Parameters")

        print("2) NASA Exoplanet Archive: Kepler Objects of Interest (cumulative)")
        q = f"select * from cumulative where kepid = {KIC_ID}"
        url, data = tap_csv(client, q)
        path = OUT_DIR / "kepler186_koi_cumulative.csv"
        path.write_bytes(data)
        record(path, url, "NASA Exoplanet Archive: KOI Cumulative table")

        print("3) MAST: Kepler long-cadence light curves")
        listing_url = lc_directory_url()
        listing = client.get(listing_url)
        listing.raise_for_status()
        names = sorted(set(re.findall(r'href="(kplr\d{9}-\d+_llc\.fits)"', listing.text)))
        if not names:
            raise RuntimeError(f"No light-curve files found at {listing_url}")
        print(f"  {len(names)} long-cadence files listed")
        for name in names:
            file_url = listing_url + name
            path = LC_DIR / name
            if not path.exists():
                r = client.get(file_url)
                r.raise_for_status()
                if not r.content.startswith(b"SIMPLE  ="):
                    raise RuntimeError(f"{name} is not a FITS file")
                path.write_bytes(r.content)
            record(path, file_url, "MAST: Kepler mission long-cadence light curve")

    (OUT_DIR / "download_manifest.json").write_text(json.dumps(manifest, indent=2))
    print(f"Done. Manifest: {(OUT_DIR / 'download_manifest.json').relative_to(PROJECT_ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
