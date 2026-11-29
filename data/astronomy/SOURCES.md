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
