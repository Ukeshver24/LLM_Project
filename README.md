# ASTROMIND – LLM

An LLM-powered intelligent astronomy data analysis and knowledge assistant.

Upload astronomy data (FITS, CSV, catalogues), extract stellar parameters, explore
light curves and spectra, ask questions answered from real research papers (RAG),
and export PDF/CSV reports. Demonstration dataset: **the Kepler-186 stellar system**.

> 🚧 **Status:** Phase 8 done: upload and validate files (Step 1), read and clean FITS light
> curves and catalogue tables (Step 2), extract a validated star catalogue with CSV export
> (Step 3), search 13 astronomy papers/manuals with cited passages (Step 4), and ask a
> Gemini-powered assistant that answers only from your data and the literature, with
> citations and a reasoning trace (Step 5), and explore real Kepler light curves (folded transits
> with measured depths) and LAMOST spectra with marked absorption lines (Step 6).
> Report generation comes next.

## AI assistant (Gemini)

Set in `.env` (see `.env.example`): `LLM_PROVIDER=gemini`, `LLM_MODEL=gemini-3.5-flash-lite`,
`LLM_API_KEY=<your key from aistudio.google.com>`. The key stays in the backend; the browser
never sees it. Only the question, the few catalogue rows for the stars you ask about and the
retrieved literature passages are sent to Gemini, not your uploaded files.
>
> Quick demo: open **Data Ingestion** → **Load demo data**, then **Parameter Extraction**.

## Demo data

Real NASA data for Kepler-186 (main demo) and 7 comparison systems is in `data/astronomy/`
(sources: `data/astronomy/SOURCES.md`). Upload any of those files on the **Data Ingestion** page.
To re-download: `backend\.venv\Scripts\python.exe backend\scripts\download_demo_data.py`
(light curves and tables) and `backend\.venv\Scripts\python.exe backend\scripts\download_spectra.py`
(LAMOST DR6 spectra of Kepler-10, -22, -452, -62 and -90; Kepler-186 has no public spectrum).
> See [CLAUDE.md](CLAUDE.md) for detailed progress.

## Features (planned)

1. Data ingestion: upload and validate FITS / CSV / catalogue files
2. Parsing and preprocessing with Astropy and Pandas
3. Stellar parameter extraction (ID, RA, Dec, magnitude, spectral type, Teff)
4. Knowledge retrieval (RAG) with ChromaDB and source citations
5. Grounded LLM chat assistant
6. Visualizations: transit light curves and absorption spectra
7. PDF and CSV report generation

## Tech stack

- **Backend:** Python 3.11, FastAPI, Pandas, NumPy, Astropy
- **RAG:** ChromaDB, Sentence Transformers, LangChain (text splitting)
- **LLM:** configurable provider (set in `.env`)
- **Frontend:** React, Vite, Tailwind CSS, Recharts
- **Databases:** SQLite (structured records), ChromaDB (vectors)

## Project structure

```
backend/app/        FastAPI app (routes, services, astronomy, rag, llm, utils)
backend/tests/      Backend tests (pytest)
frontend/           React + Vite web app
data/astronomy/     Real astronomy datasets (see SOURCES.md)
data/knowledge_base/ Research papers for RAG (see SOURCES.md)
data/uploads/       User uploads (not committed)
data/reports/       Generated reports (not committed)
chroma_db/          Vector database (not committed)
docs/               Documentation
```

## Requirements

- Python 3.11
- Node.js 18+ and npm
- Git

## Setup

1. Copy the environment template and fill in your values:
   ```powershell
   Copy-Item .env.example .env
   ```
2. **Backend setup** (run from the project root, one time):
   ```powershell
   python -m venv backend\.venv
   backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
   ```
3. **Frontend setup** (one time):
   ```powershell
   cd frontend
   npm install
   ```

## Running the backend

```powershell
cd backend
.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

- API health check: http://127.0.0.1:8000/api/health
- Interactive API docs: http://127.0.0.1:8000/docs
- Stop the server with `Ctrl + C`.

## Running the frontend

Open a **second** terminal (keep the backend running in the first):

```powershell
cd frontend
npm run dev
```

Open http://localhost:5173. The home page shows whether the backend is reachable.

## Knowledge base (RAG) setup

The knowledge base is 13 real documents listed in `data/knowledge_base/SOURCES.md`. The PDFs
are not stored in git; download and index them once (run from the project root):

```powershell
backend\.venv\Scripts\python.exe backend\scripts\download_knowledge_base.py
backend\.venv\Scripts\python.exe backend\scripts\build_knowledge_index.py
```

The second command can also be started with **Build index** on the Knowledge Retrieval page.
It downloads the embedding model (~90 MB, once) and takes a few minutes on a normal CPU.
Embeddings are computed locally, so no API key is needed for this step.

## API endpoints (so far)

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | Is the backend running? |
| GET | `/api/uploads` | List uploaded files, size limit and allowed types |
| POST | `/api/uploads` | Upload one file (form field `file`) |
| DELETE | `/api/uploads/{id}` | Delete an uploaded file |
| GET | `/api/uploads/{id}/parsed` | Read + clean a file: metadata, header, columns, preview, cleaning steps |
| GET | `/api/uploads/{id}/stars` | Stellar parameters extracted from one file |
| GET | `/api/catalogue` | Star catalogue merged from all uploaded files |
| GET | `/api/catalogue.csv` | The same catalogue as a CSV download |
| POST | `/api/demo/load` | Add the bundled real NASA Kepler demo files to the uploads |
| GET | `/api/knowledge/status` | Knowledge-base documents, index info and build progress |
| POST | `/api/knowledge/index` | (Re)build the vector index in the background |
| POST | `/api/knowledge/search` | `{query, top_k}` → passages with citation, page and match % |
| GET | `/api/assistant/status` | Is the AI service configured? (provider, model) |
| POST | `/api/assistant/ask` | `{question, history}` → cited answer, sources, catalogue data, reasoning trace |
| GET | `/api/visualize/targets` | Stars with available light curves, spectra and planet orbits |
| GET | `/api/visualize/lightcurve` | `?target&planet&bin_minutes` → full / folded light curve + measured transit depth |
| GET | `/api/visualize/spectrum` | `?ref&smooth` → normalised spectrum, absorption-line depths, radial velocity |
| GET | `/api/reports` | List saved reports |
| POST | `/api/reports` | `{target, planet, include_ai}` → generate report (JSON + PDF + CSV + figures) |
| GET | `/api/reports/{id}` | A saved report (JSON) |
| GET | `/api/reports/{id}/files/{name}` | `report.pdf`, `report.csv`, `light_curve.png`, `spectrum.png` |
| DELETE | `/api/reports/{id}` | Delete a report |

### How the catalogue is built
- Columns are recognised by common names (e.g. `st_teff`, `teff`, `koi_steff` → effective temperature).
- Planet tables are grouped so each **star** appears once; files describing the same star (same name or
  within 3″ on the sky) are merged, and disagreements between sources are listed in the notes.
- Status: **Extracted** = all values present and valid · **Partial** = some values are not in the data
  (never estimated) · **Check** = a value is out of range or inconsistent.

Uploads are checked for type (`.fits .fit .fts .csv .tsv .txt`), size (`MAX_UPLOAD_MB`, default 50)
and content (FITS signature / readable text), then saved in `data/uploads/`.

## Running tests

```powershell
cd backend
.venv\Scripts\python.exe -m pytest
```

Frontend checks:

```powershell
cd frontend
npm run lint
npm run build
```

## Security

- API keys go only in `.env`, which is git-ignored.
- The frontend never contains API keys; all LLM calls go through the backend.

## Data and citations

All datasets and documents are real and recorded in
`data/astronomy/SOURCES.md` and `data/knowledge_base/SOURCES.md`.
