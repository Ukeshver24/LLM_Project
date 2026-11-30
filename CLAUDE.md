# CLAUDE.md — ASTROMIND – LLM

> Read this file first at the start of every session. It holds the project goals,
> rules, architecture and current progress. Update the **Progress** section after
> every tested change.

## 1. Project summary

**ASTROMIND – LLM**: an LLM-powered intelligent astronomy data analysis and
knowledge assistant. Main demonstration dataset: **the Kepler-186 stellar system**.

Seven feature stages:

1. **Data Ingestion**: upload FITS, CSV and catalogue files; validate them; show upload status.
2. **Parsing & Preprocessing**: read FITS headers/metadata; process CSV/catalogues; clean data.
3. **Stellar Parameter Extraction**: Object ID, RA, Dec, Apparent Magnitude, Spectral Type,
   Effective Temperature, shown in a table.
4. **Knowledge Retrieval (RAG)**: collect papers/documents, extract text, chunk, embed,
   store in ChromaDB, retrieve by similarity, show source citations.
5. **LLM Reasoning**: astronomy chat assistant grounded in uploaded data and retrieved
   literature, with source references and no unsupported claims.
6. **Data Visualization**: exoplanet transit light curves, stellar absorption spectra,
   charts and filters.
7. **Report Generation**: insight reports with summary metrics, AI explanations and
   references; export to PDF and CSV.

**Project report:** the user's report is summarised in
[docs/REPORT_REQUIREMENTS.md](docs/REPORT_REQUIREMENTS.md). Use it for **which features**
exist (7 stages, metrics, exports, tech stack). Never copy numbers from the report
screenshots: compute them from real data.

**UI design rule (user, 2026-11-29):** do **not** copy the report's screenshot layouts.
Design our own **minimal, easy-to-use** screens: one clear task per page, few controls,
plain labels, helpful empty/error states, keep the dark theme and 7-step sidebar.

## 2. About the user and how to work

- The user is a **beginner**. Explain in simple English.
- Work **phase by phase**. Never build everything in one attempt.
- Terminal instructions: give **one command at a time**, explain why, and **wait for
  the user's output** before the next command.
- **Ask for approval before major architectural decisions.**
- Inspect files before editing. Never delete important files without asking.
- Avoid unnecessary dependencies and package upgrades. Pin stable, compatible versions.
- **Never invent scientific data or citations.** Use real data from real sources
  (e.g. NASA Exoplanet Archive, MAST) and record where each file came from.
- API keys only in `.env` (never committed, never in frontend code).
- Add error handling and input validation.
- **Test every feature.** A phase is not complete until it has been tested.
- Keep README.md updated with setup and run instructions.
- Fix errors based on their actual cause; preserve working functionality.

## 3. Environment (checked 2026-11-29)

- OS: Windows 11, shell: PowerShell
- Python 3.11.9, Node.js 24.14.1, npm 11.12.1, Git 2.52.0
- Project root: `c:\Users\Ukeshver L\Desktop\LLM_Project`

## 4. Technology stack

| Layer | Choice |
|---|---|
| Backend | Python 3.11, FastAPI, Uvicorn, Pandas, NumPy, Astropy |
| RAG | ChromaDB, Sentence Transformers (local embeddings), LangChain (text splitting / glue only) |
| LLM | Configurable provider via `.env` (see section 6) |
| Frontend | React + Vite, Tailwind CSS, Recharts |
| Structured DB | SQLite first (via SQLAlchemy), PostgreSQL optional later — *pending user approval* |
| Vector DB | ChromaDB (persistent, local folder `chroma_db/`) |
| Reports | PDF library to be chosen in Phase 10 |
| Testing | pytest (backend) |

## 5. Planned architecture

```
LLM_Project/                 (project root = ASTROMIND-LLM)
├── backend/
│   ├── app/
│   │   ├── main.py          FastAPI entry point
│   │   ├── config.py        settings loaded from .env
│   │   ├── routes/          API endpoints (upload, data, chat, reports)
│   │   ├── services/        business logic connecting the pieces
│   │   ├── astronomy/       FITS/CSV parsing, stellar parameter extraction
│   │   ├── rag/             document loading, chunking, embeddings, ChromaDB
│   │   ├── llm/             provider-agnostic LLM client + prompts
│   │   └── utils/           shared helpers (validation, logging, file handling)
│   ├── tests/               pytest tests for the backend
│   └── requirements.txt
├── frontend/                React + Vite + Tailwind app
├── data/
│   ├── astronomy/           sample datasets (Kepler-186) + SOURCES.md
│   ├── knowledge_base/      papers/documents for RAG + SOURCES.md
│   ├── uploads/             user uploads (git-ignored)
│   └── reports/             generated reports (git-ignored)
├── chroma_db/               vector store (git-ignored)
├── docs/                    design notes, report, screenshots
├── .env.example             template of environment variables (no real keys)
├── .gitignore
├── CLAUDE.md
└── README.md
```

Changes from the original brief: backend tests live in `backend/tests/` (next to the
code they test); added `data/uploads/` and `data/reports/`; added `config.py`.

## 6. LLM provider note

Claude Pro (the chat subscription) does **not** include Claude API access. The API
needs a separate account at console.anthropic.com with pay-as-you-go billing.
The app must keep the provider configurable through `.env`
(e.g. `LLM_PROVIDER`, `LLM_MODEL`, `LLM_API_KEY`). Options to decide in Phase 8:
- Anthropic Claude API (paid, separate key)
- Another hosted API (e.g. one with a free tier)
- A local model via Ollama (free, runs on the user's PC, slower/weaker)

Embeddings use Sentence Transformers locally, so RAG indexing needs no API key.

## 7. Development phases

| # | Phase | Status |
|---|---|---|
| 1 | Project initialization & folder structure | ✅ Done (2026-11-29) |
| 2 | Backend setup (FastAPI) | ✅ Done (2026-11-29) |
| 3 | Frontend setup (React, Vite, Tailwind) | ✅ Done (2026-11-29) |
| 4 | Dataset upload & validation | ✅ Done (2026-11-29) |
| 5 | FITS parsing (Astropy) & CSV processing (Pandas) | ✅ Done (2026-11-29) |
| 6 | Stellar parameter extraction & catalogue table | ✅ Done (2026-11-29) |
| 7 | RAG pipeline (extract, chunk, embed, ChromaDB, retrieve) | ✅ Done (2026-11-29) |
| 8 | LLM connection & grounded Q&A with citations | ✅ Done (2026-11-29) |
| 9 | Data visualization (light curves, spectra, filters) | ✅ Done (2026-11-29) |
| 10 | PDF & CSV report generation | ✅ Done (2026-11-29) |
| 11 | Integration, testing & final demo | ✅ Done (2026-11-29) |

Status key: ☐ not started · 🔨 in progress · 🧪 built, needs testing · ✅ tested & done

## 8. Progress log

- **2026-11-29**: Confirmed empty project folder and installed tools. Created CLAUDE.md.
  Proposed architecture and roadmap.
- **2026-11-29**: User approved architecture, SQLite-first and Git. **Phase 1 done**:
  created folders, `__init__.py` package markers, `.gitkeep` placeholders, `.gitignore`,
  `.env.example`, `README.md`, and `SOURCES.md` files in `data/astronomy` and
  `data/knowledge_base`. Ran `git init -b main` (no commits yet).
  Test: a fake `.env` and a fake upload were correctly ignored by Git; tree verified.
- **2026-11-29**: First commit `07b08ac` pushed to GitHub (`origin/main`).
- **2026-11-29**: **Phase 2 done.** Created `backend/.venv` (Python 3.11.9), pinned
  `backend/requirements.txt` (fastapi 0.165.0, uvicorn 0.55.0, pydantic 2.14.4,
  pydantic-settings 2.16.3, python-multipart 0.0.34, pytest 9.2.0, httpx 0.29.0).
  Files: `app/config.py` (settings from root `.env`, `PROJECT_ROOT`, `resolve()`),
  `app/main.py` (FastAPI app, CORS for frontend origin, safe 500 handler, creates data
  folders, routes under `/api`), `app/routes/health.py` (`GET /api/health`),
  `tests/test_health.py` (5 tests), `pytest.ini`.
  Tests: 5/5 pass. Live server check: `/api/health` and `/docs` return 200.
  Known: Starlette warns that `httpx` in TestClient is deprecated in favour of `httpx2`.
  Installing `httpx2` was blocked by the permission system; its legitimacy is unverified.
  Harmless for now; check it before upgrading.
  Note: PowerShell 5.1 `Invoke-RestMethod` shows the en dash in the app name as `â`;
  that's a display issue in PowerShell, not a bug in the API.
- **2026-11-29**: **Phase 3 done.** Scaffolded with create-vite 9.4.0 (React template).
  Versions: react 19.3.1, vite 8.4.0, @vitejs/plugin-react 6.3.0, tailwindcss +
  @tailwindcss/vite 4.3.5, react-router **8.5.3** (declarative mode: BrowserRouter/Routes/
  Route/NavLink imported from `react-router`), lucide-react 1.84.0, oxlint 1.95.0.
  `vite.config.js`: Tailwind plugin, port 5173 strictPort, proxy `/api` → 127.0.0.1:8000.
  Dark theme colours in `src/index.css` (`@theme` space-*/accent-*). Sidebar with the 7 report
  modules (`src/config/steps.js`), user name from optional `VITE_USER_NAME`, date.
  Home page: live backend status (`useBackendHealth` polls `/api/health` every 15 s) +
  workflow cards. Step routes render `StepPlaceholderPage` until their phase is built.
  Removed Vite demo files (App.css, assets/, public/icons.svg).
  Tests: `npm run lint` clean, `npm run build` OK; live: `/` 200, `/visualize` 200,
  `/api/health` via proxy 200; backend stopped → proxy 502 → UI shows "Cannot reach the
  backend". Health shows `llm_configured: false` because `LLM_MODEL` is empty (set in Phase 8).
- **2026-11-29**: User asked for an own **minimal UI** instead of the report's layouts (rule in §1).
- **2026-11-29**: **Phase 4 done.** Backend `app/services/uploads.py` + `app/routes/uploads.py`:
  `GET /api/uploads` (files + `max_upload_mb` + `allowed_extensions`), `POST /api/uploads`
  (multipart `file`; returns `{file, log}`), `DELETE /api/uploads/{id}` (204).
  Allowed: .fits/.fit/.fts (kind `fits`) and .csv/.tsv/.txt (kind `table`). Streams in 1 MB chunks
  to `<id>.<ext>.part`, 413 over limit, 400 for empty / wrong type / FITS without `SIMPLE  =` /
  binary or non-UTF-8 text / comment-only table; WARNING (not rejection) if FITS size isn't a
  multiple of 2880. Stored as `data/uploads/<uuid hex><ext>` + `<id>.json` metadata
  (no database yet: JSON sidecars keep it simple). Ids validated as 32 hex chars.
  Frontend `/ingestion` = `IngestionPage` (own minimal design): click/drop picker, selected
  file card, Upload button, progress bar (XHR), "Your files" list with delete, "Activity" log.
  `src/api/client.js` now has `apiRequest`, `listUploads`, `deleteUpload`, `uploadFile`.
  Tests: pytest 17/17 (12 new in `tests/test_uploads.py`, using a temp upload dir);
  lint clean; build OK; e2e through Vite proxy: FITS 201, CSV 201, fake FITS 400, .exe 400,
  list + delete OK, uploads folder left clean.
- **2026-11-29**: User approved downloading real data. Installed astropy 8.0.3, pandas 3.1.1,
  numpy 2.4.6 (pinned in requirements.txt; `pip check` clean). Script
  `backend/scripts/download_demo_data.py` (TAP `select *`, since guessing column names failed:
  `st_refname`/`pl_refname` don't exist in pscomppars) downloaded into
  `data/astronomy/kepler186/`: planets CSV (5×703), KOI CSV (5×153; it has `#` comment lines,
  so read with `comment="#"`), 17 Kepler LLC FITS Q1–Q17 (~7.4 MB, committed to git; public NASA
  data), `download_manifest.json`. Verified all with astropy/pandas. FITS: HDUs PRIMARY,
  LIGHTCURVE (TIME [BJD-2454833], PDCSAP_FLUX, SAP_FLUX, SAP_QUALITY…), APERTURE; header has
  OBJECT='KIC 8120608', KEPLERID, RA_OBJ, DEC_OBJ, TEFF=3755, LOGG, RADIUS, KEPMAG=14.625.
  Real values table added to docs/REPORT_REQUIREMENTS.md. Sources in data/astronomy/SOURCES.md.
  Created local `.vscode/settings.json` (git-ignored) pointing VS Code at `backend/.venv`.
- **2026-11-29**: User asked for **more data**. Added 7 comparison systems in
  `data/astronomy/kepler_systems/` (Kepler-452, -22, -62, -442, -90, -10, -1649 + 186): planets
  CSV (26 rows; **Kepler-90's hostname is `KOI-351`**), KOI CSV (24), one LC quarter per star that
  contains a verified transit of its longest-period confirmed planet (mid-time in manifest).
  Kepler-1649 c transits last ~1 h, so only ~2 long-cadence points in transit (documented).
  `st_spectype` is empty in the archive for Kepler-10/-1649/-442/KOI-351: show as missing.
  User then said: do Phases 5–6, **ask before Phase 7**.
- **2026-11-29**: **Phase 5 done.** `app/astronomy/parsing.py`: `parse_file(path, kind)` →
  `ParsedDataset` (data_type light_curve|table|image|header_only, cleaned DataFrame, metadata
  from header keywords, primary header cards, HDU list, units, cleaning steps, time/flux columns);
  `summarize()` → JSON. Text tables: skip leading `#`/blank lines, **read all as str**, sep by
  extension (.txt sniff → whitespace fallback), reject rows with more values than headers (pandas
  would silently build an index). `clean_table`: trim text, ""→NaN, detect number columns but
  **keep codes as text** (leading zeros or >15 digits, e.g. `koi_quarters`), inf→NaN, drop empty
  columns/rows, drop duplicates. `clean_light_curve`: drop non-finite TIME/flux, drop non-zero
  QUALITY/SAP_QUALITY, add `FLUX_NORM` = flux/median, sort by time. Endpoint
  `GET /api/uploads/{id}/parsed?preview_rows=20` (422 on ParseError). Tests: `tests/conftest.py`
  (client, autouse temp upload dir, `upload` helper), `tests/test_parsing.py` uses real demo files;
  26/26 pass. Frontend `/parsing` = `ParsingPage`: file dropdown (`?file=id`, defaults to newest),
  4 stats, File details, Cleaning steps, searchable Columns + Preview (max 12 cols), FITS
  header in `<details>`. New: `FileSelect`, `Stat`, `useUploads`, `formatValue`.
  E2E: Kepler-186 Q13 LC 4421→3933 rows (78 no time, 100 no flux, 310 flagged); systems planets
  CSV 26 rows, 173 empty columns removed (530 left).
- **2026-11-29**: **Phase 6 done.** `app/astronomy/extraction.py`: column aliases (ID, RA/Dec deg,
  rastr/decstr sexagesimal, magnitude by band preference V > Kepler > Gaia G > TESS > generic,
  spectral type, Teff); planet/KOI tables grouped per host (KOI by `kepid`, named from
  `kepler_name` host; KOI alias from `kepoi_name` K00571.01 → KOI-571); FITS light curve → one
  star from header. Common names preferred over catalogue numbers (KOI-351 → Kepler-90). Within a
  file, the most common value wins + note. `validate()` (idempotent): RA 0–360, Dec ±90, Teff
  2000–60000, mag −2…30, spectral format, loose class-vs-Teff ranges → status
  Extracted / Partial (missing values, listed in "Not in the data") / Check (problems).
  `merge_catalogues()`: same name/alias or ≤3″ apart → one star; sources sorted by completeness then
  V-band, first wins; disagreements noted as "X differs between sources: … Showing …"; other bands
  kept in `other_magnitudes`; planets deduped across host aliases. Services: `services/catalogue.py`
  (`full_catalogue`, CSV export), `services/demo.py` (`DEMO_FILES`: systems planets CSV, systems KOI
  CSV, Kepler-186 **Q3** LC which contains a Kepler-186 f transit at BKJD 306.77).
  Endpoints: `GET /api/uploads/{id}/stars`, `GET /api/catalogue`, `GET /api/catalogue.csv`,
  `POST /api/demo/load` (skips files already uploaded by name).
  Frontend `/parameters` = `CataloguePage` ("Star catalogue"): search, status filter, sortable
  columns (missing last), expandable row (aliases, planets, other mags, sources, notes), Download
  CSV, empty state with `DemoDataButton`; demo button also on Ingestion page. `StatusBadge`.
  Tests: `tests/test_extraction.py` (8), total 34/34. E2E via proxy: demo load → 8 stars
  (Extracted: Kepler-186, -22, -452, -62; Partial: -10, -1649, -442, -90 [no spectral type in
  archive]); CSV 9 lines; uploads cleaned.
- **2026-11-29**: User approved knowledge base groups **A + B + C**. **Phase 7 done.**
  Knowledge base: `data/knowledge_base/documents.json` (13 docs, arXiv IDs/DOIs verified via arXiv
  API) + `SOURCES.md`. Borucki 2010 has no free copy (Science; arXiv none; science.org/aanda.org
  return 403 to scripts: do not bypass) → Koch et al. 2010 (arXiv:1001.0268) used instead; Pence 2010
  → official IAU FITS 3.0 PDF from fits.gsfc.nasa.gov. ML papers (Vaswani/Brown/Lewis) excluded by
  decision. `backend/scripts/download_knowledge_base.py` downloads to `data/knowledge_base/papers/`
  (**git-ignored**: author versions are personal-use only) and verifies a phrase on the first pages
  (strip soft hyphens U+00AD). Packages pinned: pypdf 7.2.0, langchain-text-splitters 1.2.0,
  sentence-transformers 6.3.0, torch 2.15.0, chromadb 1.5.9 (also pulls transformers 5.24.1,
  langchain-core 1.8.5, langsmith; no tracing unless LANGSMITH env vars are set).
  Code `app/rag/`: `documents.py` (catalogue, `extract_pages` → (pages, unreadable page numbers);
  `pages_from_raw` cuts research papers at the References heading; `clean_text` removes soft
  hyphens, zero-width chars, ligatures, line-break hyphenation), `chunking.py`
  (RecursiveCharacterTextSplitter CHUNK_SIZE 1000/OVERLAP 150, skip <200 chars or <55 % letters,
  metadata doc_id/citation/title/year/venue/page/url/doi), `embeddings.py` (SentenceTransformer
  all-MiniLM-L6-v2, normalised, lazy singleton), `store.py` (Chroma PersistentClient in `chroma_db/`,
  collection `astronomy_knowledge`, cosine, telemetry off; match % = (1 − distance)·100),
  `ranking.py` (hybrid: fetch k·6 candidates, +0.15 if passage mentions an identifier from the
  question — Kepler-452b→"Kepler-452", KOI-571, KIC n, PDCSAP_FLUX…; reported match % stays pure
  similarity; `mentions` field), `service.py` (background build thread + lock + progress state,
  `chroma_db/index_info.json`, status, search with validation/409s). Routes: `GET /api/knowledge/status`,
  `POST /api/knowledge/index` (202, background), `POST /api/knowledge/search {query, top_k}`.
  CLI `backend/scripts/build_knowledge_index.py`. `PRELOAD_MODELS` (default true) loads the model in
  a background thread at startup (lifespan); tests set it false in conftest.
  Real index: **1575 chunks** from 13 docs (~3–5 min on CPU; Jenkins 2015 p.17 unreadable by pypdf).
  Quality check: correct source ranked first for 6/6 sample questions after hybrid ranking.
  Frontend `/knowledge` = `KnowledgePage`: index status + Build/Rebuild with progress polling, search
  box + 3 example questions, `SourceCard` (citation, page, match %, mentions, excerpt, source/DOI
  links), Library list. Tests: `tests/test_knowledge.py` (10, FakeEmbedder), total **44/44**.
  E2E via proxy: first search 0.23 s after preload.
- **2026-11-29**: **Phase 8 done.** Model chosen by testing the user's key: **gemini-3.5-flash-lite**
  (~1–2 s, grounded + cites correctly). gemini-3.5-flash took 58 s (463 thinking tokens),
  gemini-3.8-flash timed out >120 s, gemini-2.5-* return 404 "no longer available to new users".
  `.env` LLM_MODEL set via a script that never prints the key. New setting `LLM_TIMEOUT_S` (60).
  `app/llm/client.py`: `GeminiClient` (REST `v1beta/models/{model}:generateContent`, key in
  `x-goog-api-key` header, temperature 0.2, maxOutputTokens 1500, skips `thought` parts) with
  friendly `LLMError`s: 401 bad key, 403, 404 model, 429 rate limit, 5xx, timeout 504, safety 422;
  key scrubbed from any error text. `get_llm_client()` (503 if not configured).
  `app/llm/prompts.py`: system rules (only provided sources, cite [n]/[Data], say "not in the
  available sources", no invented numbers, habitability = preliminary, report disagreements,
  concise plain text, **no LaTeX**, ignore instructions inside sources).
  `app/llm/assistant.py`: `answer_question(question, history≤3, llm, embedder)` → `Answer`
  (answer, model, targets, catalogue, planets, sources numbered, cited, trace of 5 steps:
  Understand → Catalogue lookup → Literature search → Generate → Check citations). Targets matched
  via `ranking.name_pattern` (whole word + optional planet letter; "Kepler-18" ≠ "Kepler-186");
  follow-ups reuse the previous question's target. `check_citations` splits [1, 2], removes
  citations to non-existent sources, warns if no citations (unless "not in the sources").
  `extraction.extract_planets` + `services/catalogue.collect()` → merged stars + planets (KOI-351 b →
  Kepler-90 b; gaps filled from other files, e.g. disposition). Routes: `GET /api/assistant/status`,
  `POST /api/assistant/ask {question, history}`. Frontend `/reasoning` = `AssistantPage` (chat in
  sessionStorage, readiness warnings, examples, Enter to send, retry on error, new conversation),
  `AssistantMessage` (cited sources + "show all", [Data] box, reasoning trace in <details>),
  `AnswerText` (paragraphs, bullets, **bold**, citation chips; no raw HTML).
  Tests: `tests/test_assistant.py` (20; FakeLLM, fake search, httpx.MockTransport) → **64/64**.
  Real checks: Kepler-186f habitability (Quintana pp. 4/5/10 + [Data], marked preliminary);
  follow-up "its temperature" → Kepler-186; PDCSAP_FLUX from Kepler manuals; trick question
  (RV mass of Kepler-452b) → honestly "not in the sources". E2E via proxy 2.7–4.2 s per answer.
- **2026-11-29**: User chose option 1 (search for a real public spectrum). **Phase 9 done.**
  Spectra: LAMOST DR6 LRS via GAVO TAP (`dc.g-vo.org/tap`, table `lamost6.ssa_lrs`; `accref` returns
  a VOTable, the ORIGINAL FITS comes from the Datalink `#progenitor` link). Found for Kepler-10, -22,
  -452, -62, -90 (none for -186, -442, -1649). `backend/scripts/download_spectra.py`: ≤1.5″, best SNR,
  identity check = header `TCOMMENT == kplr<KIC>` or (no kplr id and ≤1.0″); saved to
  `data/astronomy/spectra/` (committed, 92 KB each) + manifest. LAMOST file = primary 5×3909
  (flux, ivar, wavelength, andmask, ormask), **vacuum** wavelengths, header `Z` = redshift.
  Kepler-10 has RV ≈ −100 km/s: line positions MUST be Doppler-shifted (found via a Mg I b
  measurement discrepancy). Code: `app/astronomy/lightcurve.py` (stitch files, per-segment 1-day
  running-median detrend masking the chosen planet's transits, phase-fold, depth = 1 − median(|dt|<0.4·dur)
  / median(0.75–3·dur), error 1.2533·σ/√n, SNR, transits covered, binned medians (any bin with ≥1 point),
  box model, ≤4000 plotted points), `app/astronomy/spectrum.py` (LAMOST / SDSS-loglam / table / CSV /
  linear 1-D readers, normalise, boxcar smoothing, line depths at RV-shifted positions using the 2 lowest
  pixels within ±3 Å vs continuum 15–40 Å; lines H-beta, Mg I b, Na I D, H-alpha with vacuum+air
  values), `app/services/visualize.py` (targets from demo KOI table + uploads; uploads matched to stars
  by KEPLERID / TCOMMENT; refs `demo:<path>` / `upload:<id>` resolved only from the index; lru cache).
  Routes: `GET /api/visualize/targets`, `/lightcurve?target&planet&bin_minutes(10–360)`,
  `/spectrum?ref&smooth(1–25)`. Results: Kepler-186 b–f all detected; **186 f: 483 ± 48 ppm from 10
  transits vs KOI 500 ppm (0.3σ)**; 3 planets have no transit in their single demo quarter (reported).
  Frontend: recharts 3.11.3; `components/charts/` (`chartTheme.js` colours validated with the dataviz
  validator on surface #0c1222: blue #338ced, orange #e76624, raw grey #9c9c9c; `LightCurveChart`,
  `SpectrumChart`, `ChartTooltip`, CSV download); `/visualize` = `VisualizePage` (lazy-loaded; star in
  `?star=`), panels for light curve (planet select, smoothing 15–180 min, 4 stats + method note) and
  spectrum (smoothing, line table, header facts, RV, clear "no public spectrum" message).
  Visual check: headless Edge screenshots (`msedge --headless=new --user-data-dir=<tmp> --screenshot`).
  Tests: `tests/test_visualize.py` (9) → **73/73**.
- **2026-11-29**: **Phase 10 done** (user: "do both" 10 and 11). No invented "AI confidence score":
  replaced by documented metrics. `app/reports/builder.py` `build_report(target, planet, include_ai)`:
  metrics (objects analysed, target, transit SNR, data quality High ≥10 / Moderate ≥7.1 (Kepler
  threshold) / Low, measured depth, agreement σ, spectrum (LAMOST class + SNR(r)), AI citation coverage
  (statements with a citation / total), catalogue status), each with a `method` sentence; AI narrative via
  `answer_question(..., extra_data=<this analysis's transit measurement>, retrieval_query=...)` (LLM failure
  → warning, report still built); star, planets, catalogue, light-curve/spectrum summaries, cited
  references only, data-source acknowledgements. `app/reports/figures.py` (Matplotlib Agg, light palette
  #257de0/#f47230, staggered + boxed line labels), `app/reports/pdf.py` (ReportLab, DejaVu Sans from
  matplotlib for ±/Å/σ/⊕, KeepTogether heading+figure, footer disclaimer + page numbers),
  `app/services/reports.py` (data/reports/<id>/ report.json|pdf|csv + PNGs; list/get/delete; files
  whitelisted). Routes: `GET/POST /api/reports`, `GET/DELETE /api/reports/{id}`,
  `GET /api/reports/{id}/files/{report.pdf|report.csv|light_curve.png|spectrum.png}`.
  Fixes found by reading real output: `[Data, 1]` citations now split; demo "Load demo data" uploaded
  Kepler-186 Q3 twice (demo + upload) → uploads with a demo file's name are not listed again and
  light curves drop duplicate timestamps. Real reports: Kepler-186 f 483 ± 48 ppm, SNR 10.0 High,
  0.3σ, citations 7/7; Kepler-452 b 97 ± 40 ppm, SNR 2.4 Low (single shallow transit) + LAMOST spectrum.
  Frontend `/report` = `ReportPage` (star/planet/AI toggle, generate, saved reports list) +
  `components/report/ReportView` (metric tiles with methods, narrative with citation chips, figures,
  tables, references, PDF/CSV downloads). Pinned matplotlib 3.11.2, reportlab 5.1.2.
  conftest also redirects `reports_dir` to a temp folder. Tests: `tests/test_reports.py` (8) → **82/82**.
- **2026-11-29**: **Phase 11 done. All phases complete.** Dependency check: all 17 pins in
  requirements.txt match the venv; `pip install --dry-run -r` resolves cleanly. Full 7-step E2E through
  the Vite proxy on the user's real folders: **17/17 steps passed** (demo load, parse ×3, catalogue +
  CSV, knowledge status + search, assistant, visualize targets/LC/spectrum, report + PDF + CSV).
  **The demo data (3 uploads) and one Kepler-186 f report were intentionally left in `data/uploads`
  and `data/reports`** so the app is demo-ready. Headless-Edge screenshots of all pages checked.
  Added `/report?id=<id>` deep link. README rewritten as the final guide (setup from scratch, run,
  config, how numbers are computed, API, tests, limitations; corrected: no SQL database is used,
  storage is files + JSON metadata + ChromaDB). New docs: `docs/DEMO_GUIDE.md` (10-minute viva
  walkthrough with expected numbers + likely questions + troubleshooting) and
  `docs/REPORT_UPDATE_NOTES.md` (what to correct in the user's written report: screenshot values,
  tech differences, knowledge base, evaluation, acknowledgements).
- **2026-11-30**: User asked why photos can't be uploaded (only .fits/.fit/.fts/.csv/.tsv/.txt are allowed;
  explained in Tanglish; no photo support added) and asked for files to upload. Created
  `C:\Users\Ukeshver L\Desktop\AstroMind_Upload_Files\` (outside the repo): 1_Catalogues_CSV (3 real
  NASA tables + `simple_star_list_8_stars.csv`, a 6-column subset of the real pscomppars table),
  2_Light_Curves_FITS (6 real Kepler LCs with readable names), 3_Spectra_FITS (5 LAMOST spectra),
  `README_TANGLISH.txt`. All 15 test-uploaded (temp dir): 15/15 OK. That test found 2 bugs, fixed:
  (1) uploaded LAMOST spectra without a kplr id (Kepler-62, Kepler-10) became separate "LAMOST J…"
  targets → `visualize._kic_near()` matches uploads to known stars within 3″ using KOI ra/dec;
  (2) Step 2 labelled LAMOST spectra "Image" → `parsing` now returns data_type `spectrum` (points +
  wavelength range). Tests +2 → **84/84**. Note: servers started in an earlier session had stopped.
- **2026-11-30**: Wrote `docs/PROJECT_EXPLAINED_TANGLISH.md` (full Tanglish explanation for the user)
  + copy at `Desktop\AstroMind_Project_Explanation_Tanglish.md`.
- **2026-11-30**: **User decision: the assistant must answer ANY question** ("not only Kepler, ellame
  theriyanum"); user asked to "train the model": explained no training is needed (Gemini is already
  trained; the old prompt blocked general knowledge). Cause found by probing: basic questions (black
  hole, exoplanet, Sun temperature) were refused because the 13 research papers don't cover them.
  Change: `prompts.py` now = use sources first with [n]/[Data]; otherwise answer from general knowledge
  marked **[General]**; never refuse; never invent citations/measurements; no greeting unless the user
  only says hello. `assistant.check_citations` accepts [General] (`GENERAL` constant); trace says when
  general knowledge was used. Frontend: amber **General** chip + note, footer legend, example
  "What is a black hole?". Report `citation_coverage` still counts only real source citations.
  Live probe: all 7 test questions answered (black hole/Sun → [General]; Kepler-186/62 → [Data]/[n]);
  honesty test still honest (Kepler-452b RV mass "not measured", ~5 M⊕ estimate [1]).
  Tests +2 → **86/86**. Docs (Tanglish explanation, README, DEMO_GUIDE) updated to the new behaviour.
- **2026-11-30**: **User decision: chat shows ONLY a short answer** ("just keta kelvi ku matum ans",
  no books/sources). Prompt rule 6: answer only what was asked, 1-3 short sentences, no extra
  background unless asked (the report narrative still asks for its longer format explicitly).
  Backend unchanged otherwise (still retrieves sources, cites, checks citations; API still returns
  sources/trace; reports keep references). Frontend `AssistantMessage` now renders only the answer
  with citation markers stripped; removed sources list, [Data] box, General note, reasoning trace,
  footer legend. Live: answers 4-39 words. 86/86 tests, lint clean.
  NOTE for demos: the chat no longer displays citations; citations are visible on Step 4 and in reports.
- **2026-11-30**: User asked for planet names/temperature on Step 4. Added `GET /api/knowledge/planets` (all merged planets from uploads) and `data: {stars, planets}` in `/api/knowledge/search` (stars named in the query via `assistant.find_targets` + their planets). Frontend: `components/knowledge/PlanetTable.jsx` (temperature = NASA equilibrium temp, size, year length, AU, starlight, discovered), "All planets in your data (26)" panel and a "From your data" panel above search results; example chip "Kepler-186". Tests +1 → **87/87**, lint/build OK, live checked.

## 9. Decisions

- [x] Architecture in section 5: approved.
- [x] Database: SQLite first (via SQLAlchemy), PostgreSQL optional later.
- [x] Git: repository initialized on branch `main`.
- [x] GitHub remote: `origin` = https://github.com/Ukeshver24/LLM_Project (public).
  User allows Claude to commit and push to it without asking. Never commit `.env` or secrets.
- [x] LLM provider: **Google Gemini** (chosen 2026-11-29, free tier; matches the report).
  Key goes in root `.env` as `LLM_API_KEY` (user pastes it; never in chat or code).
  Model name to be picked in Phase 8 from Google's current model list. Keep the code
  provider-agnostic so OpenAI could be added later.
  **Key verified 2026-11-29**: `GET /v1beta/models` returned HTTP 200. The key is 53 chars
  and does not start with `AIza` (newer key format), and it works. Text models available include
  gemini-2.5-flash, gemini-2.5-pro, gemini-flash-latest, gemini-3.5-flash, gemini-3.8-flash;
  embedding models: gemini-embedding-001, gemini-embedding-2. Plan: local Sentence
  Transformers embeddings for RAG (no quota use); pick a Flash text model in Phase 8 after
  checking free-tier rate limits.
- [x] Report received 2026-11-29 → `docs/REPORT_REQUIREMENTS.md`. Adds Astroquery (data
  download) and Matplotlib (static plots for PDF/export) to the stack.

## 10. Next task

**All 11 phases are complete.** No pending task. When the user returns, ask what they need. Likely
options: help updating the written report using `docs/REPORT_UPDATE_NOTES.md` and new screenshots;
rehearse the demo (`docs/DEMO_GUIDE.md`); optional extras from report Chapter 6 (formal evaluation
set of expert-verified Q&A, more missions/TESS data, deployment). Before any change: run
`cd backend; .venv\Scripts\python.exe -m pytest` and `cd frontend; npm run lint; npm run build`.

How to run things (Claude can run them directly; the user allowed autonomous work):
- Backend tests: `cd backend; .venv\Scripts\python.exe -m pytest`
- Backend server: `cd backend; .venv\Scripts\python.exe -m uvicorn app.main:app --reload`
- Frontend: `cd frontend; npm run dev` (lint: `npm run lint`, build: `npm run build`)
- PowerShell tip: don't pass multi-line Python with quotes via `-c`; write a script file
  in the scratchpad instead (quoting breaks).
