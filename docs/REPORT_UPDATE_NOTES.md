# Notes for updating the written project report

The written report (November 2026) was prepared before the application existed. These notes list
where the report and the finished application differ, so the report can be made consistent with
what the app really does. **Replace the Chapter 7 screenshots with screenshots of this app.**

## 1. Values in the screenshots (Chapters 3.2, 4.3, 5, 7)

| Report says | The application shows (real data) | Suggested change |
|---|---|---|
| Uploaded `Kepler-186f_data.fits (14.2 MB)` | Real Kepler light curves are ~0.47 MB per quarter; the demo uploads 3 real files | Describe the real demo files |
| "5 candidate stellar objects": Kepler-186, KOI-571, Star-C302… | KOI-571 **is** Kepler-186; "Star-C302" is not a real object. The demo catalogue has **8 real stars** (Kepler-186, -452, -22, -62, -442, -90, -10, -1649) with **26 planets** | Use the 8-star catalogue |
| Kepler-186 apparent magnitude 12.47 | **V = 15.138** (Kepler magnitude 14.625) | Correct the value |
| KOI-571 M2V 3500 K, Star-C302 K5V 4250 K | Not real entries | Remove |
| Light-curve plot: ~20-day-wide dip, 6 % deep | Real transit lasts **5.8 h**, depth **≈ 500 ppm (0.05 %)** | Use the app's folded light curve |
| Transit depth 0.05 % | Measured **483 ± 48 ppm** from 10 transits; catalogue 500 ppm | Quote both |
| Confidence score 94.2 % | Not produced: no defined method. Replaced by documented metrics (transit SNR 10.0, data quality High, agreement 0.3σ, citation coverage) | Replace and explain (Sections 5.8, 6.6) |
| Signal-to-noise 18.4 | Measured transit SNR **10.0** (KOI model SNR 13.1) | Correct the value |
| Spectrum of Kepler-186 (H-beta, Mg I, Na I) | **No public spectrum of Kepler-186 exists.** The app shows real LAMOST DR6 spectra of Kepler-10, -22, -452, -62 and -90 | Show e.g. Kepler-62 or Kepler-452 and state that Kepler-186 has none |
| Line markers at 4861, 5183, 5896 Å | LAMOST uses vacuum wavelengths and lines are Doppler-shifted (e.g. Kepler-10 RV ≈ −100 km/s); markers are shifted accordingly | Mention vacuum wavelengths + radial velocity |
| Citations "ApJ 2021", "A&A 2018" with 94 %/93 % match | Real citations, e.g. Quintana et al. 2014 p. 4 (≈81 % match) | Use real citations |
| Reference "Quintaro et al. (2018)" (Fig. 7.4) | Not a real paper (likely a typo of Quintana et al. 2014) | Remove / correct |

## 2. Technology (Table 3.1, Table 3.3, Section 3.9)

| Report says | Application uses |
|---|---|
| OpenAI API / Google Gemini API | Google Gemini API, model `gemini-3.5-flash-lite` (tested: fastest suitable model on the free tier) |
| Matplotlib for visualisation | Recharts for interactive charts in the browser; Matplotlib for the report figures |
| PostgreSQL + ChromaDB | ChromaDB for vectors; uploads/reports stored as files with JSON metadata (no SQL database was needed) |
| Astroquery | Not used: data downloaded directly from the NASA Exoplanet Archive TAP service, MAST and GAVO with scripts |
| LangChain (integration and reasoning) | LangChain text splitters for chunking; retrieval, prompting and the reasoning trace are implemented directly in Python |
| Embeddings (unspecified) | Sentence Transformers `all-MiniLM-L6-v2`, run locally |
| Postman for API testing | FastAPI's built-in `/docs` page + 82 automated pytest tests |
| Cloud deployment | Runs locally (not deployed) |

## 3. Knowledge base (Sections 4.4, 6.2)

13 real documents (`data/knowledge_base/SOURCES.md`): Quintana et al. 2014, Koch et al. 2010,
the IAU FITS 3.0 standard, Kopparapu et al. 2013, Jenkins et al. 2015, Borucki et al. 2012,
Borucki et al. 2013, Torres et al. 2015, Batalha et al. 2011, Vanderburg et al. 2020,
Shallue & Vanderburg 2018, the Kepler Archive Manual and the Kepler Data Characteristics Handbook.
Borucki et al. 2010 (Science) has no free copy, so Koch et al. 2010 is used instead in the app;
Borucki 2010 can stay in the report's reference list.

## 4. Evaluation (Sections 3.7, 7.6)

You can now state what was actually tested:

- 82 automated tests (upload validation, parsing, extraction, RAG, assistant grounding and
  citation checks, visualisation, reports).
- Retrieval check: the correct source ranked first for 6/6 test questions.
- Measured Kepler-186 b–f transit depths agree with the NASA catalogue (e.g. 186 f: 0.3σ).
- The assistant refused to invent a non-existent measurement (Kepler-452b radial-velocity mass).
- No quantitative benchmark of answer accuracy (still future work, as the report says).

## 5. Acknowledgements to add

Copy the NASA Exoplanet Archive, MAST/Kepler and LAMOST acknowledgement texts from
`data/astronomy/SOURCES.md` into the report.
