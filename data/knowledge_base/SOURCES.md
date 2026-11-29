# Knowledge base sources (RAG documents)

The assistant's citations come from this list. The machine-readable version (used by
the app) is [`documents.json`](documents.json). arXiv IDs and DOIs were checked against
the arXiv API on **2026-11-29**; each downloaded PDF is verified by a phrase on its first
pages (`backend/scripts/download_knowledge_base.py`).

**The PDFs are not stored in git** (`data/knowledge_base/papers/` is git-ignored): author
versions on arXiv are for personal use, and e.g. the Quintana et al. 2014 preprint states
"posted here by permission of the AAAS for personal use, not for redistribution". Run the
download script to fetch them from the original sources.

## A. Astronomy references from the project report

| Citation | Title | Venue | DOI / ID | Copy used |
|---|---|---|---|---|
| Quintana et al. 2014 | An Earth-sized Planet in the Habitable Zone of a Cool Star | Science | 10.1126/science.1249403 | arXiv:1404.5667 (author version) |
| Koch et al. 2010 | Kepler Mission Design, Realized Photometric Performance, and Early Science | ApJ Letters | 10.1088/2041-8205/713/2/L79 | arXiv:1001.0268 |
| IAU FITS Working Group 2010 | Definition of the Flexible Image Transport System (FITS), Version 3.0 | IAU (same standard as Pence et al. 2010, A&A 524, A42) | – | fits.gsfc.nasa.gov |
| Kopparapu et al. 2013 | Habitable Zones Around Main-Sequence Stars: New Estimates | ApJ | 10.1088/0004-637X/765/2/131 | arXiv:1301.6674 |

**Not included:** Borucki et al. 2010 (Science 327, 977). No free copy exists (not on arXiv;
science.org blocks automated access), so Koch et al. 2010 (the companion Kepler mission paper)
is used instead. Pence et al. 2010 is represented by the official IAU FITS 3.0 standard document.

## B. Discovery / validation papers for the demo systems

| Citation | Title | Venue | DOI | arXiv |
|---|---|---|---|---|
| Jenkins et al. 2015 | Discovery and Validation of Kepler-452b | AJ | 10.1088/0004-6256/150/2/56 | 1507.06723 |
| Borucki et al. 2012 | Kepler-22b: A 2.4 Earth-radius Planet in the Habitable Zone of a Sun-like Star | ApJ | 10.1088/0004-637X/745/2/120 | 1112.1640 |
| Borucki et al. 2013 | Kepler-62: A Five-Planet System with Planets of 1.4 and 1.6 Earth Radii in the Habitable Zone | Science | 10.1126/science.1234702 | 1304.7387 |
| Torres et al. 2015 | Validation of Twelve Small Kepler Transiting Planets in the Habitable Zone (incl. Kepler-442b) | ApJ | 10.1088/0004-637X/800/2/99 | 1501.01101 |
| Batalha et al. 2011 | Kepler's First Rocky Planet: Kepler-10b | ApJ | 10.1088/0004-637X/729/1/27 | 1102.0605 |
| Vanderburg et al. 2020 | A Habitable-Zone Earth-Sized Planet Rescued from False Positive Status (Kepler-1649c) | ApJ Letters | 10.3847/2041-8213/ab84e5 | 2004.06725 |
| Shallue & Vanderburg 2018 | Identifying Exoplanets with Deep Learning … an Eighth Planet around Kepler-90 | AJ | 10.3847/1538-3881/aa9e09 | 1712.05044 |

## C. NASA Kepler documentation

| Citation | Document | Publisher | Source |
|---|---|---|---|
| Thompson et al. 2016 | Kepler Archive Manual (KDMC-10008-006) | STScI | archive.stsci.edu/kepler/manuals/archive_manual.pdf |
| Kepler DAWG 2016 | Kepler Data Characteristics Handbook (KSCI-19040-005) | NASA Ames | archive.stsci.edu/kepler/manuals/Data_Characteristics.pdf |

## Deliberately left out

Vaswani et al. 2017, Brown et al. 2020 and Lewis et al. 2020 (in the report's reference
list) are about language models, not astronomy; they stay in the report but are not part
of the astronomy knowledge base (user decision, 2026-11-29).
