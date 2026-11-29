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
| 2 | Backend setup (FastAPI) | ☐ |
| 3 | Frontend setup (React, Vite, Tailwind) | ☐ |
| 4 | Dataset upload & validation | ☐ |
| 5 | FITS parsing (Astropy) & CSV processing (Pandas) | ☐ |
| 6 | Stellar parameter extraction & catalogue table | ☐ |
| 7 | RAG pipeline (extract, chunk, embed, ChromaDB, retrieve) | ☐ |
| 8 | LLM connection & grounded Q&A with citations | ☐ |
| 9 | Data visualization (light curves, spectra, filters) | ☐ |
| 10 | PDF & CSV report generation | ☐ |
| 11 | Integration, testing & final demo | ☐ |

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

## 9. Decisions

- [x] Architecture in section 5: approved.
- [x] Database: SQLite first (via SQLAlchemy), PostgreSQL optional later.
- [x] Git: repository initialized on branch `main`.
- [x] GitHub remote: `origin` = https://github.com/Ukeshver24/LLM_Project (public).
  User allows Claude to commit and push to it without asking. Never commit `.env` or secrets.
- [ ] LLM provider (decide by Phase 8).

## 10. Next task

**Phase 2: Backend setup.** Create a Python virtual environment in `backend/.venv`,
write `requirements.txt` (FastAPI, Uvicorn, python-dotenv/pydantic-settings, pytest, httpx),
create `app/main.py` + `app/config.py` with a `/api/health` endpoint, add a pytest test,
and run it. Give the user terminal commands one at a time.
