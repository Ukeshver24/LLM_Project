"""Assemble an astronomical insight report from the app's real results.

Every number in the report is computed by the app (catalogue extraction, light-curve
measurement, spectrum analysis) or taken from the cited archives; each summary metric
carries a one-line explanation of how it is computed. The AI narrative is produced by
the grounded assistant and keeps its citations.
"""

from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from typing import Any

from app.llm.assistant import answer_question
from app.llm.client import LLMClient, LLMError
from app.rag.embeddings import Embedder
from app.services import catalogue as catalogue_service
from app.services import visualize as vis

KEPLER_DETECTION_SNR = 7.1  # Kepler pipeline's transit detection threshold

DATA_SOURCES = [
    "NASA Exoplanet Archive: Planetary Systems Composite Parameters and Kepler Objects of Interest "
    "(cumulative) tables. This research has made use of the NASA Exoplanet Archive, which is operated "
    "by the California Institute of Technology, under contract with NASA under the Exoplanet "
    "Exploration Program.",
    "Kepler long-cadence light curves from the Mikulski Archive for Space Telescopes (MAST) at STScI. "
    "Funding for the Kepler mission is provided by the NASA Science Mission Directorate.",
    "LAMOST DR6 low-resolution spectra (via the GAVO Data Center). Guoshoujing Telescope (LAMOST) is "
    "a National Major Scientific Project built by the Chinese Academy of Sciences, operated and "
    "managed by the National Astronomical Observatories, Chinese Academy of Sciences.",
]


class ReportError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _metric(key: str, label: str, value: Any, method: str, unit: str = "") -> dict:
    return {"key": key, "label": label, "value": value, "unit": unit, "method": method}


def data_quality(snr: float | None) -> str:
    if snr is None:
        return "Not measurable"
    if snr >= 10:
        return "High"
    if snr >= KEPLER_DETECTION_SNR:
        return "Moderate"
    return "Low"


def citation_coverage(text: str) -> tuple[int, int]:
    """(statements with a citation, total statements) in the narrative."""
    parts = [p.strip() for p in re.split(r"(?<=[.!?])\s+|\n+", text) if len(p.strip()) > 15]
    cited = [p for p in parts if re.search(r"\[(\d+|Data)\]", p)]
    return len(cited), len(parts)


def _narrative_prompt(star: str, planet: str | None, measured: dict | None) -> tuple[str, str | None]:
    focus = f"its planet {planet}" if planet else "its planets"
    question = (
        f"Write a short scientific summary of the star {star} and {focus} for an analysis report. "
        "Cover: (1) the host star's properties; (2) the planet's orbit, size and insolation; "
        "(3) what the literature says about its habitable-zone status; (4) the transit measured in "
        "this analysis and how it compares with the catalogue; (5) limitations and follow-up needed. "
        "Use one short paragraph followed by 3-5 bullet points of key findings."
    )
    extra = None
    if planet and measured and measured.get("depth_ppm") is not None:
        extra = (f"Measurement from this analysis (Kepler light curve): {planet} transit depth "
                 f"{measured['depth_ppm']} ± {measured['depth_err_ppm']} ppm, signal-to-noise "
                 f"{measured['snr']}, from {measured['transits_covered']} transit(s); catalogue depth "
                 f"{measured.get('catalogue_depth_ppm', 'not available')} ppm.")
    return question, extra


def build_report(target: str, planet: str | None = None, include_ai: bool = True,
                 llm: LLMClient | None = None, embedder: Embedder | None = None) -> dict:
    targets = vis.targets()
    if target not in targets:
        raise ReportError(f"Unknown target '{target}'.", 404)
    t = targets[target]
    if planet and planet not in [e.planet for e in t.ephemerides]:
        raise ReportError(f"Unknown planet '{planet}' for {target}.", 404)

    stars, planets, files_used, _ = catalogue_service.collect()
    star = next((s for s in stars if s.object_id == target or target in s.aliases), None)
    star_planets = [p for p in planets if star and p["host"] == star.object_id]
    warnings: list[str] = []
    if star is None:
        warnings.append(f"{target} is not in the uploaded catalogue; load the demo data (Step 1) "
                        "to include its stellar parameters.")

    # Light curve + transit measurement
    lc = None
    measured = None
    if t.light_curves:
        try:
            lc = vis.light_curve(target, planet, 60.0)
            measured = lc.get("measurement")
        except vis.VisualizeError as err:
            warnings.append(f"Light curve: {err.message}")

    # Spectrum (first available)
    spec = None
    if t.spectra:
        try:
            spec = vis.spectrum(t.spectra[0]["ref"], 3)
        except vis.VisualizeError as err:
            warnings.append(f"Spectrum: {err.message}")

    # AI narrative (grounded, cited). A failure does not stop the report.
    narrative = None
    if include_ai:
        question, extra = _narrative_prompt(target, planet, measured)
        try:
            answer = answer_question(question, llm=llm, embedder=embedder, extra_data=extra,
                                     retrieval_query=f"{planet or target} habitable zone planet host star")
            narrative = {
                "text": answer.answer, "model": answer.model, "cited": answer.cited,
                "sources": [{k: s[k] for k in ("number", "citation", "title", "page", "url", "doi", "venue", "year")
                             if k in s} for s in answer.sources],
                "trace": [vars(step) for step in answer.trace],
            }
        except LLMError as err:
            warnings.append(f"AI narrative not generated: {err.message}")

    snr = measured.get("snr") if measured else None
    metrics = [
        _metric("objects", "Objects analysed", f"{len(stars)} stars, {len(planets)} planets",
                f"Distinct stars and planets extracted from the {len(files_used)} uploaded file(s), "
                "after merging duplicates by name and sky position."),
        _metric("target", "Primary target", f"{target}" + (f" / {planet}" if planet else ""),
                "Chosen by the user."),
    ]
    if planet:
        metrics += [
            _metric("transit_snr", "Transit signal-to-noise", snr,
                    "Measured transit depth divided by its uncertainty (1.25 × scatter of the "
                    "out-of-transit flux / √ number of in-transit points)."),
            _metric("data_quality", "Data quality", data_quality(snr),
                    f"From the transit SNR: High ≥ 10, Moderate ≥ {KEPLER_DETECTION_SNR} (Kepler's "
                    "detection threshold), Low below that."),
            _metric("depth", "Measured transit depth",
                    f"{measured['depth_ppm']} ± {measured['depth_err_ppm']}" if measured and measured.get("depth_ppm") is not None else None,
                    "Median flux in the central 80% of the transit compared with the flux just outside "
                    "it, after a 1-day running-median detrend.", "ppm"),
            _metric("agreement", "Agreement with catalogue",
                    measured.get("difference_sigma") if measured else None,
                    "|measured − KOI catalogue depth| / measurement uncertainty. Below 3 means the "
                    "two agree within normal measurement scatter.", "σ"),
        ]
    if spec:
        snr_r = spec["meta"].get("SNR (r band)")
        metrics.append(_metric("spectrum", "Spectrum", f"LAMOST DR6, class {spec['meta'].get('Pipeline class', '?')}"
                               + (f", SNR(r) {snr_r}" if snr_r is not None else ""),
                               "Signal-to-noise per pixel in the r band, from the LAMOST file header."))
    else:
        metrics.append(_metric("spectrum", "Spectrum", "No public spectrum",
                               "No LAMOST DR6 spectrum exists within 1.5″ of this star."))
    if narrative:
        cited_n, total = citation_coverage(narrative["text"])
        metrics.append(_metric("citations", "AI citation coverage", f"{cited_n} of {total} statements",
                               "Statements in the AI narrative that carry at least one citation to a "
                               "provided source; all citations were checked to exist."))
    if star:
        metrics.append(_metric("catalogue_status", "Catalogue status", star.status,
                               "Extracted = all six parameters present and valid; Partial = some not "
                               "in the data; Check = a value failed validation."))

    cited_numbers = {c for c in (narrative or {}).get("cited", []) if c != "Data"}
    references = [s for s in (narrative or {}).get("sources", []) if str(s["number"]) in cited_numbers]

    return {
        "id": uuid.uuid4().hex,
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "target": target,
        "planet": planet,
        "metrics": metrics,
        "narrative": narrative,
        "star": star.to_dict() if star else None,
        "planets": star_planets,
        "catalogue": [s.to_dict() for s in stars],
        "light_curve": {k: lc[k] for k in ("files", "segments", "points", "ephemeris", "measurement")
                        if k in lc} if lc else None,
        "spectrum": {k: spec[k] for k in ("label", "lines", "meta", "radial_velocity_kms",
                                          "wavelength_frame", "wavelength_range")} if spec else None,
        "references": references,
        "data_sources": DATA_SOURCES,
        "warnings": warnings,
        "_plots": {"light_curve": lc if planet and lc and lc.get("folded") else None, "spectrum": spec},
    }
