# Requirements taken from the project report

Source: the ASTROMIND – LLM project report (November 2026), Chapters 3, 4 and 7.
The app should match what the report describes, **but every number shown in
the app must come from real data or real computation, never be copied
from the report screenshots** (see "Data accuracy notes" below).

## UI layout (report Chapter 7)

> **User decision 2026-11-29:** do not copy these layouts. The list below is only a
> checklist of *features* each step should offer; the actual screens are our own
> minimal, easy-to-use design.

- Dark theme. Left **sidebar** with "AstroMind" logo and 7 modules:
  Data Ingestion · Parsing & Preprocessing · Parameter Extraction ·
  Knowledge Retrieval · LLM Reasoning · Visualize Data · Generate Report.
  User name and date at the bottom of the sidebar.
- Page titles in the form "Step N: …".

### Step 1: Data Ingestion & Stellar Extraction (Fig 7.1)
- Upload area: drag & drop or "browse files", **Upload File** button,
  file name + size + upload percentage.
- **System Logs & Parsing Status** panel: timestamped `[HH:MM:SS] INFO|SUCCESS: …` lines
  (uploaded → parsing header/metadata → FITS headers parsed → preprocessing/cleaning →
  extracting stellar parameters → "Identified N candidate stellar objects").
- **Extracted Stellar Parameter Catalog** table: Object ID · RA (J2000) · Dec (J2000) ·
  Apparent Mag · Spectral Type · Effective Temp (K) · Status.

### Steps 4 & 5: Knowledge Retrieval & LLM Reasoning (Fig 7.2)
- **Vector Search Citations**: source label (journal + year), title, excerpt, **Match %**.
- **LLM Reasoning Trace**: expandable steps with a status (In progress / Success), e.g.
  1) parse query for targets, 2) retrieve catalogue data for object,
  3) query vector DB for literature, 4) analyse metrics (flux, temperature).
- **Chat / Q&A** panel: user query, AI response with inline citations like `[ApJ 2021]`,
  input box "Ask AstroMind about this dataset or celestial object…".

### Step 6: Data Visualization & Analysis (Fig 7.3)
- **Exoplanet Light Curve**: relative flux vs time (days), data points + fitted transit
  curve, annotations: orbit period and transit depth; zoom / pan / reset.
- **Stellar Absorption Spectrum**: relative intensity vs wavelength 4000–7000 Å, dashed
  markers at H-beta 4861 Å, Mg I 5183 Å, Na I 5896 Å.
- Controls: Target Object selector, Plot Type checkboxes (Transit Light Curve, Spectrum),
  Smoothing Filter slider, buttons **Export Plots**, **Run Transit Fit**, **Apply Filters**.

### Step 7: Automated Astronomical Insight Report (Fig 7.4)
- **Summary Metrics**: Objects Analyzed · Primary Target · Confidence Score · Data Quality (SNR).
- **AI-Generated Narrative Analysis**: Executive Summary + Key Findings
  (habitability assessment, spectral validation, signal anomalies), using
  "candidate / preliminary / needs follow-up" wording.
- **Supporting Knowledge & References** list.
- Buttons: **Export PDF**, **Export CSV**, **Share Report**.

## Technology named in the report (Table 3.1 / 3.3)

| Report says | Our plan |
|---|---|
| React.js, Tailwind CSS | Same (React + Vite + Tailwind) |
| Python, FastAPI, Uvicorn | Same |
| Astropy, **Astroquery**, NumPy, Pandas | Same; Astroquery added for NASA Exoplanet Archive / MAST downloads |
| **Matplotlib** | Used for static plots in the PDF report and "Export Plots". Interactive charts in the browser use Recharts (zoom/pan). |
| ChromaDB, LangChain | Same |
| **OpenAI API / Google Gemini API** | Provider stays configurable; support Gemini and/or OpenAI to match the report |
| PostgreSQL | SQLite via SQLAlchemy during development; switching to PostgreSQL is a `DATABASE_URL` change |
| Git, GitHub, VS Code, Postman | Same (FastAPI `/docs` page also works for API testing) |

## Report recommendations (Chapter 6) we will build in

- 6.1 Record exact model names and library versions (requirements.txt + README).
- 6.2 Knowledge base from peer-reviewed / official sources with provenance (SOURCES.md).
- 6.3 Validate extracted parameters (range checks; show validation status per row).
- 6.4 Plot annotations, tables and narrative must use the same computed numbers.
- 6.6 Document how the confidence score and SNR are computed.
- 6.7 "Candidate / preliminary" wording; expert review disclaimer.
- 6.8 Do not send uploaded data to external services without the user knowing.

## Report references (Chapter 9): initial knowledge-base candidates

1. Quintana et al. 2014, Science 344, 277, doi:10.1126/science.1249403
2. Borucki et al. 2010, Science 327, 977, doi:10.1126/science.1185402
3. Pence et al. 2010, A&A 524, A42, doi:10.1051/0004-6361/201015362
4. Kopparapu et al. 2013, ApJ 765, 131, doi:10.1088/0004-637X/765/2/131
5. Vaswani et al. 2017, arXiv:1706.03762
6. Brown et al. 2020, arXiv:2005.14165
7. Lewis et al. 2020, arXiv:2005.11401

Use open-access versions (e.g. arXiv preprints) and log each in
`data/knowledge_base/SOURCES.md`.

## Data accuracy notes (check against real data in Phases 5–6, 9)

Values in the report screenshots must **not** be hard-coded. Points to verify:

- **KOI-571 is the Kepler Objects of Interest number for Kepler-186 itself**, so the
  screenshot shows the same star twice with different values. The real catalogue will
  list it once (or show the alias).
- "Star-C302" does not look like a real catalogue identifier; real neighbouring objects
  will come from the archive query instead.
- Kepler-186: M1V and Teff ≈ 3788 K match Quintana et al. 2014. The apparent magnitude
  (12.47 in the screenshot) must be taken from the archive.
- Kepler-186f orbital period ≈ 129.9 d is consistent with the literature. Transit depth
  and duration must be measured from the real light curve. A real transit lasts hours, not
  the ~20-day-wide dip drawn in the screenshot, and a 0.05 % depth is far shallower
  than the plotted dip.
- Report reference "Quintaro et al. (2018)" in Fig 7.4 looks like a typo/unknown source;
  only cite papers that are actually in the knowledge base.
- Confidence score (94.2 %) and SNR (18.4) must be computed, with the method documented.

After the app is finished, the report's screenshots and quoted numbers should be
replaced with real screenshots and real values from this app.

### Real values from the downloaded archive data (2026-11-29)

| Quantity | Report screenshot | Real archive value | Source file |
|---|---|---|---|
| RA / Dec (J2000) | 19h 54m 36.6s / +43° 57′ 18.0″ | 19h54m36.66s / +43d57m17.96s ✅ | pscomppars |
| Spectral type | M1V | M1 ✅ | pscomppars `st_spectype` |
| Teff | 3788 K | 3788 K (composite); 3755 K (FITS header `TEFF`, f row); 3751 K (KOI) | several |
| Apparent magnitude | 12.47 | **Kepler mag 14.625**, V = 15.138 ❌ | pscomppars / FITS `KEPMAG` |
| Kepler-186f period | 129.9 d | 129.9441 d ✅ | pscomppars `pl_orbper` |
| Kepler-186f transit depth | 0.05 % | 0.0467 % (pscomppars) / 500 ppm = 0.050 % (KOI) ✅ | `pl_trandep`, `koi_depth` |
| Kepler-186f transit duration | (plot shows ~20 days) | **5.6 hours** ❌ | `pl_trandur`, `koi_duration` |
| Kepler-186f SNR | 18.4 | KOI model SNR 13.1 | `koi_model_snr` |
| "5 candidate objects" | KOI-571, Star-C302, … | 5 = the five **planets** b, c, d, e, f (KOI-571.01–.05), all CONFIRMED | KOI cumulative |
