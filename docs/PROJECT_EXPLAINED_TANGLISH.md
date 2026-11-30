# ASTROMIND – LLM: Full Explanation (Tanglish) 🔭

Indha document unga project-a **simple Tanglish**-la explain pannudhu: enna project, edhuku use,
LLM-na enna, RAG-na enna, eppadi work aagudhu, viva-la enna solla.

---

## 1. Project enna? (One line)

**AstroMind** oru **AI astronomy assistant**. Neenga star / planet data kudutha, adha purinjikittu,
research papers-la thedi, AI moolama **simple-aa explain pannum**. Ovvoru point-kum **source**
kaatum, **edhuvum poi solladhu**.

> English-la: *"An LLM-powered intelligent astronomy data analysis and knowledge assistant."*

---

## 2. Yen indha project? (Problem enna?)

Astronomy data purinjikradhu romba kashtam:

| Problem | Example |
|---|---|
| 📁 Files technical-aa irukum | FITS file double-click panna kooda open aagaadhu |
| 🔢 Data-la noise / thappaana values irukum | Kepler telescope sila measurements-a "bad" nu flag pannum |
| 📚 Information pala papers-la sidharikidakum | Kepler-186f pathi 10+ papers irukum, ellaam padikka time aagum |
| 🤖 Normal chatbot (ChatGPT maadhiri) poi solla chance irukku | Theriyaadha number-a confident-aa sollidum ("hallucination") |
| 📊 Graph poda coding theriyanum | Light curve, spectrum plot panna Python venum |

**AstroMind indha ellaa problem-aiyum oru website-la solve pannudhu.**

---

## 3. Idhoda USE enna? (Yaarukku, edhuku)

### Yaar use pannalaam?
- 🎓 **Students**: astronomy padikkum podhu real data-va easy-aa purinjikka
- 👩‍🏫 **Teachers**: class-la real NASA data vechu explain panna
- 🔭 **Amateur astronomers**: hobby-aa stars, planets explore panna
- 🧑‍🔬 **Researchers**: quick-aa oru preliminary analysis panna (final answer illa, starting point)

### Enna enna panna mudiyum?
1. **Data upload & check**: FITS / CSV file upload panna, correct file-aa nu check pannum
2. **Data clean panradhu**: bad values, empty rows remove pannum, enna maathuchu nu list-aa kaatum
3. **Star details edukradhu**: star peru, position (RA/Dec), brightness, type, temperature, ellaam table-aa
4. **Research papers thedradhu**: 13 real papers-la unga question-ku correct paragraph-a edukum
5. **AI kitta kelvi ketkalaam**: "Kepler-186f-la water irukka chance irukka?" maadhiri ketta, sources-oda answer
6. **Graphs**: planet transit (star dim aagradhu), spectrum (star light colours)
7. **Report**: ellaathaiyum oru **PDF / CSV report**-aa download pannalaam

### Real life example
Oru student-ku **"Kepler-186f habitable-aa?"** nu therinjukanum.
- **AstroMind illama:** papers search panni, PDF padichu, data download panni, Python-la graph pottu… **pala naal** aagum.
- **AstroMind-la:** oru question type pannunga → **3 second**-la answer + source paper + page number + graph + PDF report ✅

---

## 4. LLM-na enna? 🤖

**LLM = Large Language Model.** Oru periya AI, lakshakkanakkaana books, websites padichu
**language-a purinjikka, ezhudha** kathukittadhu. Example: ChatGPT, Google Gemini, Claude.

**LLM-ala mudiyum:** question purinjikka, summary panna, simple-aa explain panna, report ezhudha.

**LLM-oda periya problem: "Hallucination" 😵**
LLM-ku theriyaadha vishayatha kooda **confident-aa poi solli** vidum. Example:
> Ketta question: "Kepler-452b mass enna?"
> Normal chatbot: "5.2 Earth masses" ← idhu **made-up number** aaga irukalaam!

Science-la idhu romba dangerous. Adhanaala unga project-la **LLM-a direct-aa nambala**. **RAG** use panrom.

Unga project-la use panra LLM: **Google Gemini (`gemini-3.5-flash-lite`)**. Free, fast (~2–3 seconds).

---

## 5. RAG-na enna? (Unga project-oda heart ❤️)

**RAG = Retrieval-Augmented Generation**

Simple-aa:
- **Retrieval** = theditu edukradhu (papers-la correct paragraph)
- **Augmented** = adha AI-ku kooda kudukradhu
- **Generation** = AI answer ezhudhradhu

### Exam example 📝
| | Closed-book exam | Open-book exam |
|---|---|---|
| Eppadi | Memory-la irundhu ezhudhanum | Book paarthu ezhudhalaam |
| Problem | Maranthu ponaa guess pannuvom (poi) | Book-la irukradhu mattum dhaan correct-aa ezhudhuvom |
| AI-la | **Normal chatbot** | **RAG (unga project)** ✅ |

Unga project-la AI-ku **"open book"** kudukurom: **13 research papers + NASA data**.
- Book-la (papers / data) irundha → adha vechu answer, **source-oda**: **[1]**, **[Data]**
- Book-la illana (example: "black hole-na enna?") → Gemini **thannoda general knowledge**-la
  answer sollum, aana **[General]** nu label podum. Adhanaala edhu source-la irundhu, edhu
  AI-oda general knowledge nu **clear-aa theriyum**.
- **Edha ketaalum answer varum**; Kepler mattum illa, ellaa astronomy topics-um.

### Embeddings-na enna? 🔢
Computer-ku words puriyaadhu, **numbers** mattum dhaan puriyum.
Adhanaala ovvoru paragraph-aiyum oru **list of numbers**-aa maathurom. Idhu dhaan **embedding**.

Magic enna na: **same meaning irukura sentences-ku numbers close-aa irukum.**
- "Is the planet habitable?" 🔢 ≈ "Liquid water could exist on the surface" 🔢 → **close** ✅
- "Is the planet habitable?" 🔢 vs "FITS header has 80 characters" 🔢 → **far** ❌

Words same-aa illanaalum, **meaning** vechu kandupidikum. Idhu **semantic search**.
Model: **Sentence Transformers (all-MiniLM-L6-v2)**, unga computer-laye run aagudhu, internet / API key theva illa.

### Vector Database (ChromaDB)-na enna? 🗄️
Ellaa paragraph-oda numbers-aiyum save panra **special database**. Question vandha, adhoda
numbers-ku **closest** paragraphs-a milliseconds-la kandupidikum.
Unga project-la: **13 papers → 1,575 paragraphs (chunks) → ChromaDB**-la save.

### Match % enna?
Question-um paragraph-um **meaning-la evlo close** nu. Example: *Quintana 2014, page 4 → 81% match*.

---

## 6. Project eppadi work aagudhu? (7 Steps)

```
1 Upload → 2 Clean → 3 Stars → 4 Papers thedu → 5 AI kelu → 6 Graphs → 7 Report
```

| Step | Page | Enna nadakudhu (simple-aa) |
|---|---|---|
| **1** | Data Ingestion | File upload. Type, size, ulla real FITS/CSV-aa nu check. Photo / .exe reject. |
| **2** | Parsing & Preprocessing | **Astropy** FITS padikum, **Pandas** CSV padikum. Bad data remove, ellaa changes-um list. |
| **3** | Parameter Extraction | Star peru, RA, Dec, brightness, type, temperature edukum. Same star-a (Kepler-186 = KOI-571 = KIC 8120608) onna serkum. Values check pannum. |
| **4** | Knowledge Retrieval | Unga question-ku 13 papers-la best paragraphs + match % |
| **5** | LLM Reasoning | Data + paragraphs → Gemini → sources-oda answer + "How this answer was made" |
| **6** | Visualize Data | Light curve (transit dip measure pannum), spectrum (absorption lines) |
| **7** | Generate Report | Ellaam serthu PDF / CSV report |

### Status meaning (Step 3)
- 🟢 **Extracted**: 6 values-um irukku, ellaam correct
- 🟡 **Partial**: sila values data-la illa (app **guess pannadhu**, empty-aa kaatum)
- 🔴 **Check**: edho value thappa irukku (example: temperature romba adhigam)

---

## 7. Oru question-oda full journey 🚀

Neenga ketkureenga: **"Is Kepler-186f in the habitable zone?"**

**① Understand:** "Kepler-186f" → idhu Kepler-186 star-oda planet f nu purinjikum.

**② Catalogue lookup:** Unga data-la irundhu:
Kepler-186 = M1 star, 3788 K; planet f = 129.9 days orbit, Earth-oda 0.3× velicham → **[Data]**

**③ Literature search:** question → numbers → ChromaDB → best 5 paragraphs
(best: Quintana et al. 2014, page 4, 81%) → **[1] [2] [3]…**

**④ Generate:** Gemini-ku rules:
- **First** indha data + paragraphs use pannu, ovvoru fact-kum **[1] / [Data]** podu
- Sources-la illaadha vishayatha general knowledge-la sollu, **[General]** label-oda
- **Fake citation podakoodadhu**, numbers invent panna koodadhu
- Habitability-a **"preliminary"** nu sollu

**⑤ Check citations:** AI potta [7] maadhiri illaadha source irundha → **remove + warning**

**Result (~3 seconds):** answer + clickable [1] chips + reasoning trace ✅

### Chat screen-la enna theriyum?
**Answer mattum**: short-aa, ketta kelvi-ku mattum (1–3 sentences). Sources list, chips edhuvum
chat-la kaatadhu (user choice). Backend-la sources innum use aagudhu; paper references venum na
**Step 4 (Knowledge Retrieval)** page-layum **PDF report**-layum irukum.

### Basic questions-um work aagum
| Question | Answer |
|---|---|
| What is a black hole? | Gravity romba strong, light kooda escape aagaadhu… **[General]** |
| What is the temperature of the Sun? | 5772 K **[General]** |
| How many planets does Kepler-62 have? | 5 planets **[1] [Data]** |

### Honesty test (viva-la kaatunga!) 🧪
Ketta: *"What is the mass of Kepler-452b measured by radial velocity?"*
Andha measurement **nijamaave nadakala**. AstroMind solradhu: **"The mass of Kepler-452b has not been
measured by radial velocity… estimated ~5 Earth masses [1]"**, source paper-oda.
→ Poi number sollala! Idhu dhaan RAG-oda power 💪

---

## 8. Technology: ovvonnum enna velai?

| Technology | Velai (simple-aa) |
|---|---|
| **React + Vite + Tailwind CSS** | Website (neenga paakura screens) |
| **Recharts** | Website-la interactive graphs |
| **Python + FastAPI** | Backend, ellaa velaiyum panra "manager" |
| **Astropy** | FITS files padikradhu |
| **Pandas, NumPy** | Tables, numbers calculate panradhu |
| **pypdf** | PDF papers-la irundhu text edukradhu |
| **LangChain text splitter** | Periya text-a chinna paragraphs (chunks)-aa cut panradhu |
| **Sentence Transformers** | Text → numbers (embeddings), unga PC-laye |
| **ChromaDB** | Embeddings save panni, close-aa irukradha thedradhu |
| **Google Gemini** | Answer ezhudhradhu (LLM) |
| **Matplotlib + ReportLab** | Report-ku graphs + PDF |
| **pytest** | 84 automated tests, ellaam correct-aa work aagudha nu check |
| **Git + GitHub** | Code save + history |

### Security 🔒
Gemini **API key** `.env` file-la mattum dhaan, website-ku pogaadhu, GitHub-la illa.
Gemini-ku pogradhu: question + konjam star data + paragraphs mattum. **Unga full files pogaadhu.**

---

## 9. Data enga irundhu? (Ellaam REAL ✅)

| Data | Source |
|---|---|
| Star & planet tables (8 stars, 26 planets) | **NASA Exoplanet Archive** |
| Light curves (24 files) | **NASA Kepler telescope** (MAST archive) |
| Spectra (5 stars) | **LAMOST telescope** (China), DR6 |
| 13 research papers & manuals | arXiv, NASA |

Main demo star: **Kepler-186**, adhoda **Kepler-186f** = Earth size planet, habitable zone-la.

### Unga project kandupidicha result 🎯
Kepler-186f transit depth, unga app measure pannadhu: **483 ± 48 ppm** (10 transits-la irundhu).
NASA catalogue value: **500 ppm**. Difference **0.3σ**, adhavadhu **almost same!**
→ Unga app real data-la irundhu NASA result-a **independent-aa confirm** pannudhu 👏

---

## 10. Strengths & Limitations

### ✅ Strengths
- **Edha ketaalum answer**: Kepler, black holes, Sun, galaxies, ellaam
- Ovvoru answer-kum **source** (paper + page), illana **[General]** label: edhu enga irundhu nu theriyum
- **Real data** mattum, edhuvum fake illa
- Ovvoru number-kum **eppadi calculate pannom** nu kaatum
- 84 tests pass

### ⚠️ Limitations (honest-aa sollunga, examiner-ku pidikum)
- Habitability statements **preliminary**, expert check venum
- Kepler-186-ku **public spectrum illa**
- Transit depth simple method-la measure panrom, adhanaala catalogue-a vida konjam kammi-aa varum
- AI answers accuracy-ku **formal benchmark** innum pannala (future work)
- Internet illana Gemini work aagaadhu (Steps 1–4, 6 offline-laye work aagum)

---

## 11. Viva questions: Tanglish-la purinjikonga, English-la sollunga 🎤

**Q1. What is your project?**
> "AstroMind is an LLM-powered astronomy assistant. It reads real astronomical data like Kepler
> light curves and NASA catalogues, extracts star parameters, and answers questions using
> retrieved research papers, with a citation for every claim."

**Q2. What is RAG and why did you use it?**
> "RAG means Retrieval-Augmented Generation. Instead of answering from memory, the system first
> retrieves relevant passages from research papers and gives them to the LLM. This reduces
> hallucination and makes every answer traceable to a source."

**Q3. How do you prevent hallucination?**
> "Four ways: the LLM first receives retrieved passages and catalogue data and must cite them;
> the backend checks that every citation points to a real source; anything not covered by the
> sources is clearly labelled [General] so the user knows it comes from the model's general
> knowledge; and it must never invent measurements."

**Q4. What are embeddings?**
> "Embeddings are numerical vectors that represent the meaning of text. Similar meanings give
> nearby vectors, so we can search by meaning instead of exact words. We use Sentence
> Transformers locally and store them in ChromaDB."

**Q5. Why Gemini?**
> "It has a free tier, and gemini-3.5-flash-lite answered in about 2 seconds and followed the
> citation rules well. The provider is configurable, so it can be changed in the .env file."

**Q6. What is a FITS file?**
> "Flexible Image Transport System, the standard astronomy file format. It has a header with
> metadata and a data part with tables, images or spectra. We read it with Astropy."

**Q7. How did you test it?**
> "84 automated tests, an end-to-end run of all seven steps, and screenshots of every page.
> Our measured Kepler-186f transit depth agrees with NASA's catalogue within 0.3 sigma."

**Q8. Why no AI confidence score?**
> "A language model does not give a reliable confidence number, so instead we show measurable
> indicators: transit signal-to-noise, agreement with the catalogue and citation coverage,
> each with its formula."

---

## 12. Astronomy words: simple meaning 📖

| Word | Simple meaning |
|---|---|
| **Exoplanet** | Namma solar system-ku veliya, vera star-a suthura planet |
| **Transit** | Planet star-ku munnadi pogum podhu, star konjam dim aagum |
| **Light curve** | Star brightness time-oda eppadi maarudhu nu graph |
| **Transit depth (ppm)** | Star evlo dim aachu. 500 ppm = 0.05% |
| **Spectrum** | Star light-a colours (wavelengths)-aa pirichadhu |
| **Absorption lines** | Spectrum-la dark lines, star-la enna elements irukku nu kaatum |
| **Habitable zone** | Star-la irundhu "correct distance", planet-la water liquid-aa irukka mudiyum |
| **RA / Dec** | Sky-la star position (Earth-la longitude / latitude maadhiri) |
| **Apparent magnitude** | Star evlo bright-aa theriyudhu. **Periya number = dim** |
| **Spectral type** (M1, G2, K2) | Star type: O,B,A (hot) → F,G,K → M (cool). Sun = G2 |
| **Teff** (effective temperature) | Star surface temperature, Kelvin-la (Sun ≈ 5772 K) |
| **SNR** (signal-to-noise) | Signal evlo clear-aa theriyudhu. Periya number = better |
| **σ (sigma)** | Measurement uncertainty unit. 3σ-ku kammi = agree aagudhu |
| **KOI / KIC** | Kepler catalogue numbers (Kepler-186 = KOI-571 = KIC 8120608) |
| **Radial velocity** | Star namma pakkam varudha / pogudha nu speed (km/s) |

---

## 13. Last-aa: oru paragraph-la (Memorize pannunga! 🧠)

> **"AstroMind takes real astronomy data, cleans it, and extracts star parameters. When you ask
> a question, it searches 13 research papers by meaning using embeddings in ChromaDB, gives the
> best passages and your data to Gemini. Gemini answers any astronomy question, citing the
> papers and data where they cover it and labelling everything else as general knowledge. It
> also measures planet transits from real Kepler light curves, shows stellar spectra, and
> exports everything as a PDF report. The key idea is RAG: the AI explains, and you can always
> see which facts come from a real, checkable source."**

All the best for your viva! 🚀
