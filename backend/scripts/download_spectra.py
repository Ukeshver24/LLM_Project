"""Download real LAMOST DR6 low-resolution spectra of the demo stars (where they exist).

Run from the project root:
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\download_spectra.py

Source: LAMOST DR6 low-resolution survey, served by the GAVO Data Center
(TAP table lamost6.ssa_lrs; original FITS via its Datalink service).

For each star: find spectra within MATCH_ARCSEC of the NASA Exoplanet Archive position,
keep the one with the best signal-to-noise, download the ORIGINAL LAMOST FITS file and
check that its header names the same Kepler star (TCOMMENT = 'kplr<KIC id>').
Kepler-186, Kepler-442 and Kepler-1649 have no LAMOST DR6 spectrum (checked 2026-11-29).
"""

from __future__ import annotations

import io
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import httpx
import pandas as pd
from astropy.io import fits

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ASTRO = PROJECT_ROOT / "data" / "astronomy"
OUT_DIR = ASTRO / "spectra"
TAP = "https://dc.g-vo.org/tap/sync"
DATALINK = "https://dc.g-vo.org/lamost6/q/sdl_lrs/dlmeta"
MATCH_ARCSEC = 1.5
# Accept a spectrum without a KIC id in its header only if it is this close to the star.
POSITION_ONLY_ARCSEC = 1.0


def tap(client: httpx.Client, adql: str) -> pd.DataFrame:
    r = client.post(TAP, data={"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": adql})
    r.raise_for_status()
    df = pd.read_csv(io.StringIO(r.text))
    df.columns = [c.lower() for c in df.columns]  # the service returns e.g. "ssa_pubDID"
    return df


def original_fits_url(client: httpx.Client, pub_did: str) -> str:
    r = client.get(DATALINK, params={"ID": pub_did})
    r.raise_for_status()
    for row in re.findall(r"<TR>(.*?)</TR>", r.text, re.S):
        cells = [re.sub(r"<.*?>", "", c).strip() for c in re.findall(r"<TD>(.*?)</TD>", row, re.S)]
        if "#progenitor" in cells and "application/fits" in cells:
            return cells[1]
    raise RuntimeError(f"No original FITS link for {pub_did}")


def main() -> int:
    planets = pd.read_csv(ASTRO / "kepler_systems" / "kepler_systems_planets_pscomppars.csv")
    kois = pd.read_csv(ASTRO / "kepler_systems" / "kepler_systems_koi_cumulative.csv", comment="#")
    # host name -> KIC id (via the KOI table's kepler_name, e.g. "Kepler-452 b")
    kic = {name.rsplit(" ", 1)[0]: int(k) for name, k in zip(kois.kepler_name.dropna(),
                                                             kois.kepid[kois.kepler_name.notna()])}
    kic["KOI-351"] = kic.get("Kepler-90")  # Kepler-90 is filed as KOI-351 in pscomppars
    stars = planets.groupby("hostname")[["ra", "dec"]].first()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    manifest = {"downloaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "source": "LAMOST DR6 LRS via GAVO Data Center (dc.g-vo.org)", "files": [], "none_found": []}
    with httpx.Client(timeout=180, follow_redirects=True) as client:
        for host, row in stars.iterrows():
            name = "Kepler-90" if host == "KOI-351" else host
            found = tap(client,
                        "SELECT ssa_pubdid, ssa_snr, ssa_dateobs, "
                        f"DISTANCE(ssa_location, POINT({row.ra}, {row.dec})) * 3600 AS sep "
                        f"FROM lamost6.ssa_lrs WHERE 1 = CONTAINS(ssa_location, "
                        f"CIRCLE({row.ra}, {row.dec}, {MATCH_ARCSEC / 3600}))")
            if found.empty:
                print(f"  {name}: no LAMOST DR6 spectrum within {MATCH_ARCSEC}\"")
                manifest["none_found"].append(name)
                continue
            best = found.sort_values("ssa_snr", ascending=False).iloc[0]
            url = original_fits_url(client, best.ssa_pubdid)
            content = client.get(url).content
            with fits.open(io.BytesIO(content)) as hdul:
                h = hdul[0].header
                obsid, tcomment, subclass = h["OBSID"], h.get("TCOMMENT", ""), h.get("SUBCLASS")
            expected = f"kplr{kic[host]:09d}"
            if tcomment == expected:
                verified = f"header names KIC {kic[host]} (TCOMMENT={tcomment})"
            elif "kplr" in tcomment:
                print(f"  {name}: SKIPPED, header names a different Kepler star ({tcomment})")
                continue
            elif best.sep <= POSITION_ONLY_ARCSEC:
                verified = f"position match only ({best.sep:.2f}\"); header TCOMMENT={tcomment.strip()!r}"
            else:
                print(f"  {name}: SKIPPED, no KIC id in header and {best.sep:.2f}\" away")
                continue
            path = OUT_DIR / f"{name}_lamost_dr6_{obsid}.fits"
            path.write_bytes(content)
            manifest["files"].append({
                "file": path.relative_to(PROJECT_ROOT).as_posix(), "star": name, "kic": kic[host],
                "obsid": int(obsid), "url": url, "snr": round(float(best.ssa_snr), 1),
                "separation_arcsec": round(float(best.sep), 2), "lamost_subclass": subclass,
                "identity_check": verified, "bytes": len(content),
            })
            print(f"  {name}: saved {path.name} (SNR {best.ssa_snr:.0f}, LAMOST class {subclass}; {verified})")
    (OUT_DIR / "download_manifest.json").write_text(json.dumps(manifest, indent=2))
    print("Done.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
