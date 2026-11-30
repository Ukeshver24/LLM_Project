# ASTROMIND – LLM: demo guide (about 10 minutes)

A step-by-step script for presenting the project. Every number below was produced by the app
on 2026-11-29 from real data, so expect the same values when you repeat it.

## Before the demo (5 minutes)

1. Start the backend: `cd backend` → `.venv\Scripts\python.exe -m uvicorn app.main:app --reload`
2. Start the frontend in a second terminal: `cd frontend` → `npm run dev`
3. Open http://localhost:5173. The home page should say **Backend is running** and
   **AI service: Configured**.
4. Wait about 20 seconds after starting the backend (the embedding model loads in the background).
5. Check the internet connection (needed for Gemini answers).

## The walkthrough

### Step 1: Data Ingestion
- Click **Load demo data (Kepler, NASA)**. Three real files are added: the NASA planets table,
  the Kepler Objects of Interest table and a Kepler-186 light curve (quarter 3).
- *Say:* "Every upload is checked for type, size and real content. A file renamed to `.fits` that
  is not FITS is rejected." (Optional: upload any `.exe` to show the rejection message.)

### Step 2: Parsing & Preprocessing
- Choose the light-curve file. Show **File details** (Object KIC 8120608, Teff 3755 K, Quarter 3)
  and **Cleaning steps** (rows without time/flux and quality-flagged rows removed, flux normalised).
- Open **FITS structure and header** to show the real header keywords.

### Step 3: Parameter Extraction
- 8 stars. Kepler-186: RA 19h 54m 36.66s, Dec +43° 57′ 18.0″, V = 15.138, M1, 3788 K, **Extracted**.
- Click the Kepler-186 row: also known as KIC 8120608 / KOI-571; 5 planets; the note shows that
  sources disagree slightly on Teff (3788 / 3755 / 3751 K) and which value is shown.
- *Say:* "Partial means a value is not in the archive, e.g. no spectral type for Kepler-10. The app
  never invents missing values."
- Click **Download CSV**.

### Step 4: Knowledge Retrieval
- Click the example **"Is Kepler-186f in the habitable zone?"**. Top result: **Quintana et al. 2014,
  page 4, ~81 % match**, with a link to the paper.
- *Say:* "13 real documents, 1,575 passages, embedded locally and stored in ChromaDB; passages that
  name the object asked about are ranked first."

### Step 5: LLM Reasoning
- Ask: **"Is Kepler-186f in the habitable zone?"** (answer in ~3 s, citations [1], [2], [Data]).
- Click a citation chip → it highlights the source. Open **"How this answer was made"** (5 steps).
- Follow-up: **"What is its effective temperature?"** → understands "its" = Kepler-186.
- Honesty check: **"What is the mass of Kepler-452b measured by radial velocity?"** → it says no such
  measurement exists (star too faint) and gives only the paper's ~5 Earth-mass estimate [1].
- General question: **"What is a black hole?"** → answered from general knowledge, marked **General**.

### Step 6: Visualize Data
- Kepler-186, planet **Kepler-186 f**: the transit dip appears after folding all 17 quarters.
  Measured depth **483 ± 48 ppm from 10 transits vs. 500 ppm in the NASA catalogue (0.3σ)**.
- Move the **Smoothing** slider. Switch the planet to Kepler-186 b (SNR ≈ 33, 342 transits).
- Choose star **Kepler-62**: real LAMOST spectrum, class K3, strong Mg I b (≈52 %) and Na I D lines.
  Then **Kepler-90** (G2): stronger hydrogen lines. *Say:* "Cooler stars show stronger metal lines."
- *Say:* "Kepler-186 has no public spectrum; the app says so instead of showing a fake one."

### Step 7: Generate Report
- Star Kepler-186, planet Kepler-186 f, AI summary on → **Generate report** (~10–30 s).
- Show the metrics (SNR 10.0 → Data quality **High**, agreement 0.3σ, citation coverage) and point
  out that each metric explains how it is computed.
- **Download PDF** and open it (3 pages: metrics, narrative, figure, tables, references with DOIs,
  data acknowledgements). **Download CSV**.

## Likely questions

| Question | Short answer |
|---|---|
| How do you stop the AI from making things up? | It first receives retrieved passages + catalogue rows and must cite them; every citation is checked to exist; anything not in the sources is labelled [General] (the model's general knowledge), and it must never invent measurements. |
| Can it answer general questions? | Yes, e.g. "What is a black hole?" is answered from general knowledge and marked [General]. |
| Why not an "AI confidence score"? | Language models have no calibrated confidence; the report uses measurable indicators (SNR, agreement with catalogue, citation coverage), each with its formula. |
| Where does the data come from? | NASA Exoplanet Archive, MAST (Kepler), LAMOST DR6; see `data/astronomy/SOURCES.md`. |
| Why is the measured depth a bit smaller than the catalogue? | Simple box measurement vs. NASA's full limb-darkened model, plus 30-minute exposures smoothing the dip. |
| What are embeddings? | Lists of numbers that capture meaning; similar meanings → nearby vectors; ChromaDB finds the nearest ones. |
| Is it tested? | 82 automated tests, plus an end-to-end run of all 7 steps and screenshots of every page. |

## If something goes wrong

| Problem | Fix |
|---|---|
| "Backend is not reachable" | Start the backend (terminal 1). |
| AI answer: rate limit | Gemini free tier: wait one minute and retry. |
| "Knowledge base has not been built" | Run `build_knowledge_index.py` or click **Build index** on Step 4. |
| Catalogue empty | Step 1 → **Load demo data**. |
| No internet | Steps 1–4 and 6 still work offline; Steps 5 and 7 (AI) need internet. Use "Include AI summary" off for the report. |
