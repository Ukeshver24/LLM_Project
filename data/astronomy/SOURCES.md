# Astronomy dataset sources

Every data file in this folder must be listed here with its real origin.
Do not add made-up or hand-typed "sample" values.

All files below were downloaded on **2026-11-29** by
`backend/scripts/download_demo_data.py` and saved unmodified. Exact URLs and byte
sizes are in `kepler186/download_manifest.json`. Re-run the script to reproduce them.

| File | Description | Source | Notes |
|---|---|---|---|
| `kepler186/kepler186_planets_pscomppars.csv` | 5 rows (Kepler-186 b, c, d, e, f), all 703 columns | NASA Exoplanet Archive, *Planetary Systems Composite Parameters* (`pscomppars`) via TAP: `select * from pscomppars where hostname = 'Kepler-186'` | Composite table: values may come from different papers; the per-value reference columns are in the file |
| `kepler186/kepler186_koi_cumulative.csv` | 5 rows (KOI K00571.01–.05), 153 columns | NASA Exoplanet Archive, *Kepler Objects of Interest, cumulative table* via TAP: `select * from cumulative where kepid = 8120608` | All five dispositions: CONFIRMED |
| `kepler186/lightcurves/kplr008120608-*_llc.fits` (17 files) | Kepler long-cadence (≈29.4 min) light curves, quarters Q1–Q17 | MAST, Kepler mission archive: `https://archive.stsci.edu/missions/kepler/lightcurves/0081/008120608/` | HDUs: PRIMARY, LIGHTCURVE (TIME, SAP_FLUX, PDCSAP_FLUX, …), APERTURE |

## Comparison systems (`kepler_systems/`)

Downloaded 2026-11-29 by the same script; details in `kepler_systems/download_manifest.json`.
Systems: Kepler-186, Kepler-452, Kepler-22, Kepler-62, Kepler-442, Kepler-90, Kepler-10,
Kepler-1649 (8 stars, 26 planets in `pscomppars`, 24 KOIs).

| File | Description | Source |
|---|---|---|
| `kepler_systems/kepler_systems_planets_pscomppars.csv` | 26 planets × 703 columns | NASA Exoplanet Archive `pscomppars`, `hostname in (...)` |
| `kepler_systems/kepler_systems_koi_cumulative.csv` | 24 KOIs × 153 columns | NASA Exoplanet Archive `cumulative`, `kepid in (...)` |
| `kepler_systems/lightcurves/<system>/kplr*_llc.fits` | one long-cadence quarter per system (not Kepler-186, which has all 17 in `kepler186/`) | MAST Kepler archive |

Each comparison light curve was chosen automatically because it contains a transit of the
system's longest-period confirmed planet (transit mid-time recorded in the manifest).

Notes:
- **Kepler-90 is listed as `KOI-351`** in the Planetary Systems tables (`hostname`), and most
  of its planets as `KOI-351 b…h` (plus `Kepler-90 i`). The KOI table uses `Kepler-90 x` names.
- **Kepler-1649 c** transits last ≈1 hour, so a long-cadence (29.4 min) light curve holds only
  about 2 in-transit points; its dip looks shallower than the catalogue depth. This is a real
  limitation of the data, not an error.
- `st_spectype` is empty in the archive for several hosts (Kepler-10, Kepler-1649, Kepler-442,
  KOI-351). The app must show it as missing, not invent a value.

## Stellar spectra (`spectra/`)

Kepler does not record spectra, so real spectra come from the **LAMOST DR6 low-resolution
survey** (wavelength 3700–9100 Å, R ≈ 1800, **vacuum** wavelengths), downloaded 2026-11-29 by
`backend/scripts/download_spectra.py` from the GAVO Data Center (TAP table `lamost6.ssa_lrs`,
original FITS files via its Datalink service). Details in `spectra/download_manifest.json`.

| File | Star | LAMOST class | SNR | Identity check |
|---|---|---|---|---|
| `Kepler-10_lamost_dr6_249215152.fits` | Kepler-10 | G3 | 366 | position 0.70″ (header: offset target, mag 10.96 = Kepler Kp 10.961) |
| `Kepler-22_lamost_dr6_249206005.fits` | Kepler-22 | F9 | 134 | header TCOMMENT = kplr010593626 |
| `Kepler-452_lamost_dr6_247708059.fits` | Kepler-452 | F9 | 82 | header TCOMMENT = kplr008311864 |
| `Kepler-62_lamost_dr6_572012020.fits` | Kepler-62 | K3 | 92 | position 0.61″ |
| `Kepler-90_lamost_dr6_249214075.fits` | Kepler-90 | G2 | 82 | header TCOMMENT = kplr011442793 |

**No LAMOST DR6 spectrum exists** for Kepler-186, Kepler-442 or Kepler-1649 (none within 1.5″).
The LAMOST pipeline's spectral class (from template fitting) can differ from the archive's
spectral type (e.g. Kepler-452: LAMOST F9 vs. archive G2); the app shows both.
File layout: primary HDU 5 × 3909 array: rows = flux, inverse variance, wavelength, and-mask, or-mask.

Acknowledgement (check the LAMOST website for the current wording):
> Guoshoujing Telescope (the Large Sky Area Multi-Object Fiber Spectroscopic Telescope LAMOST)
> is a National Major Scientific Project built by the Chinese Academy of Sciences. Funding for
> the project has been provided by the National Development and Reform Commission. LAMOST is
> operated and managed by the National Astronomical Observatories, Chinese Academy of Sciences.

## Identifiers for the same star

Kepler-186 = KOI-571 = KIC 8120608 (FITS `OBJECT = 'KIC 8120608'`).

## Acknowledgement text (for the report)

> This research has made use of the NASA Exoplanet Archive, which is operated by the
> California Institute of Technology, under contract with the National Aeronautics and
> Space Administration under the Exoplanet Exploration Program.
>
> This paper includes data collected by the Kepler mission and obtained from the MAST
> data archive at the Space Telescope Science Institute (STScI). Funding for the Kepler
> mission is provided by the NASA Science Mission Directorate.

(Standard acknowledgements requested by the NASA Exoplanet Archive and MAST.
Check each archive's website for the current wording before submitting.)
