# ASTROMIND – LLM

**An LLM-powered intelligent astronomy data analysis and knowledge assistant.**

Upload astronomy data (FITS light curves, CSV/TSV/TXT catalogues), clean it, extract a validated
star catalogue, search real research papers with cited passages (RAG), ask a Gemini-powered
assistant that answers any astronomy question (citing your data and the literature where they
cover it, and labelling other facts as general knowledge), explore transit light curves and
stellar spectra, and export an insight report as PDF or CSV.

Demonstration dataset: **the Kepler-186 system** (5 planets, incl. the habitable-zone planet
Kepler-186 f) plus 7 comparison Kepler systems, all real NASA / LAMOST data.

> **Status:** all 11 development phases complete. 82 automated backend tests pass; the full
> 7-step demo was run end to end. Progress log and design notes: [CLAUDE.md](CLAUDE.md).
> Viva walkthrough: [docs/DEMO_GUIDE.md](docs/DEMO_GUIDE.md).

## The seven steps

| Step | Page | What it does |
|---|---|---|
| 1 | Data Ingestion | Upload and validate files (type, size, real FITS/text content); **Load demo data** in one click |
| 2 | Parsing & Preprocessing | Read FITS headers/HDUs and tables; clean data; every cleaning step is listed |
| 3 | Parameter Extraction | Star catalogue: Object ID, RA, Dec, magnitude, spectral type, Teff, validation status; CSV export |
| 4 | Knowledge Retrieval | Semantic search over 13 papers/manuals with citation, page and match % |
| 5 | LLM Reasoning | Chat that answers any astronomy question with a short, direct answer (sources are used in the backend; shown on Step 4 and in reports) |
| 6 | Visualize Data | Folded transit light curves with a measured depth; LAMOST spectra with absorption lines |
| 7 | Generate Report | Report with documented metrics, AI narrative, figures, tables, references → PDF / CSV |

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | React 19, Vite 8, Tailwind CSS 4, React Router, Recharts, lucide-react |
| Backend | Python 3.11, FastAPI, Uvicorn, Pydantic |
| Astronomy | Astropy (FITS), Pandas, NumPy |
| RAG | pypdf, LangChain text splitters, Sentence Transformers (`all-MiniLM-L6-v2`, runs locally), ChromaDB |
| LLM | Google Gemini API (`gemini-3.5-flash-lite`), provider configurable in `.env` |
| Reports | Matplotlib (figures), ReportLab (PDF) |
| Storage | Uploads and reports as files with JSON metadata (`data/`); vectors in ChromaDB (`chroma_db/`) |
| Testing | pytest (82 tests), oxlint, headless-browser screenshots |

Exact versions are pinned in `backend/requirements.txt` and `frontend/package-lock.json`.

## Setup from scratch (Windows, PowerShell)

Requirements: **Python 3.11**, **Node.js 18+**, **Git**, about 3 GB free disk space (PyTorch).

```powershell
git clone https://github.com/Ukeshver24/LLM_Project.git
cd LLM_Project

# 1. Settings: copy the template, then put your Gemini key in .env (LLM_API_KEY=...)
Copy-Item .env.example .env

# 2. Backend packages (one time, several minutes)
python -m venv backend\.venv
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt

# 3. Frontend packages (one time)
cd frontend; npm install; cd ..

# 4. Knowledge base: download the 13 documents and build the search index (one time, ~5 min)
backend\.venv\Scripts\python.exe backend\scripts\download_knowledge_base.py
backend\.venv\Scripts\python.exe backend\scripts\build_knowledge_index.py
```

The demo light curves, tables and spectra are already in the repository (`data/astronomy/`).
A free Gemini API key comes from https://aistudio.google.com ("Get API key").

## Running the app

Two terminals:

```powershell
# Terminal 1: backend (http://127.0.0.1:8000, API docs at /docs)
cd backend
.venv\Scripts\python.exe -m uvicorn app.main:app --reload

# Terminal 2: frontend
cd frontend
npm run dev
```

Open **http://localhost:5173**, then **Data Ingestion → Load demo data** and follow the steps in
the sidebar. Stop a server with `Ctrl + C`.

## Configuration (`.env`)

| Setting | Default | Meaning |
|---|---|---|
| `LLM_PROVIDER` / `LLM_MODEL` / `LLM_API_KEY` | gemini / gemini-3.5-flash-lite / – | AI service (key stays in the backend) |
| `LLM_TIMEOUT_S` | 60 | Max seconds to wait for Gemini |
| `MAX_UPLOAD_MB` | 50 | Upload size limit |
| `EMBEDDING_MODEL` | sentence-transformers/all-MiniLM-L6-v2 | Local embedding model |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` / `RETRIEVAL_TOP_K` | 1000 / 150 / 5 | RAG settings |
| `PRELOAD_MODELS` | true | Load the embedding model at startup (fast first search) |

## Data and citations

Every dataset and document is real and documented:

- `data/astronomy/SOURCES.md`: NASA Exoplanet Archive tables, Kepler light curves (MAST),
  LAMOST DR6 spectra, with download scripts, identity checks and acknowledgement texts.
- `data/knowledge_base/SOURCES.md`: the 13 knowledge-base documents with DOIs / arXiv IDs.
  The PDFs are **not** stored in git (author versions are for personal use); the script downloads them.

Re-download everything: `download_demo_data.py`, `download_spectra.py`, `download_knowledge_base.py`
in `backend/scripts/`.

## How the important numbers are computed

- **Catalogue status:** Extracted = all six parameters present and valid · Partial = some are not in the
  data (never estimated) · Check = a value failed a range/consistency check.
- **Transit depth:** median flux in the central 80% of the transit vs. the flux just outside it, after a
  1-day running-median detrend; uncertainty = 1.25 × out-of-transit scatter / √n; SNR = depth / uncertainty.
- **Data quality:** High if transit SNR ≥ 10, Moderate if ≥ 7.1 (Kepler's detection threshold), else Low.
- **Match %** (literature search): cosine similarity between question and passage × 100.
- **AI citation coverage:** statements in an AI answer that carry a citation to a provided source.
- The app shows **no "AI confidence score"**, since a language model has no calibrated confidence.

## API

Interactive documentation: http://127.0.0.1:8000/docs (all endpoints are under `/api`).

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | Backend status |
| GET / POST / DELETE | `/api/uploads`, `/api/uploads/{id}` | List, upload (form field `file`), delete files |
| GET | `/api/uploads/{id}/parsed` | Metadata, header, columns, preview, cleaning steps |
| GET | `/api/uploads/{id}/stars` | Stellar parameters from one file |
| GET | `/api/catalogue`, `/api/catalogue.csv` | Merged star catalogue (JSON / CSV) |
| POST | `/api/demo/load` | Add the bundled real Kepler demo files to the uploads |
| GET / POST | `/api/knowledge/status`, `/api/knowledge/index`, `/api/knowledge/search` | RAG index status, rebuild, search |
| GET / POST | `/api/assistant/status`, `/api/assistant/ask` | AI status; cited answer with reasoning trace |
| GET | `/api/visualize/targets`, `/lightcurve`, `/spectrum` | Light-curve and spectrum analysis |
| GET / POST / DELETE | `/api/reports`, `/api/reports/{id}`, `/api/reports/{id}/files/{name}` | Reports and PDF/CSV/PNG files |

## Tests

```powershell
cd backend; .venv\Scripts\python.exe -m pytest       # 82 tests (uses real demo data, fake Gemini)
cd frontend; npm run lint; npm run build             # code check + production build
```

## Project structure

```
backend/app/
  routes/      API endpoints            services/   uploads, catalogue, demo, visualize, reports
  astronomy/   parsing, extraction, light curves, spectra
  rag/         documents, chunking, embeddings, ChromaDB store, ranking, service
  llm/         Gemini client, prompts, grounded assistant
  reports/     report builder, figures, PDF
backend/scripts/   data / knowledge-base download and index scripts
backend/tests/     pytest suite
frontend/src/      pages (one per step), components, api client
data/              astronomy data, knowledge base, uploads (local), reports (local)
docs/              requirements from the project report, demo guide, report update notes
```

## Security and privacy

- The API key lives only in `.env` (git-ignored) and is never sent to the browser or logged.
- Uploads are validated and stored under random names inside `data/uploads/`.
- Only the question, the catalogue rows of the stars asked about and the retrieved passages are sent
  to Gemini, never whole uploaded files.

## Limitations

- Answers and habitability statements are **preliminary**; verify them in the cited sources.
- No public spectrum exists for Kepler-186, Kepler-442 or Kepler-1649.
- Transit depths are measured with a simple model (no limb darkening), so they are usually a little
  smaller than catalogue values; single-transit planets give low signal-to-noise.
- No formal accuracy benchmark of the AI answers has been carried out.
