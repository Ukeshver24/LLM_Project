"""Generate, store, list and export reports (data/reports/<id>/)."""

from __future__ import annotations

import csv
import io
import json
import re
import shutil
from pathlib import Path

from app.config import get_settings
from app.reports import figures
from app.reports.builder import ReportError, build_report
from app.reports.pdf import render_pdf

_ID = re.compile(r"[0-9a-f]{32}")


def reports_dir() -> Path:
    s = get_settings()
    path = s.resolve(Path(s.reports_dir))
    path.mkdir(parents=True, exist_ok=True)
    return path


def _folder(report_id: str) -> Path:
    if not _ID.fullmatch(report_id):
        raise ReportError("Report not found.", 404)
    folder = reports_dir() / report_id
    if not (folder / "report.json").exists():
        raise ReportError("Report not found.", 404)
    return folder


def generate(target: str, planet: str | None, include_ai: bool, llm=None, embedder=None) -> dict:
    report = build_report(target, planet, include_ai, llm=llm, embedder=embedder)
    plots = report.pop("_plots")
    folder = reports_dir() / report["id"]
    folder.mkdir()
    figs: dict[str, Path] = {}
    if plots["light_curve"]:
        figs["light_curve"] = figures.folded_light_curve(plots["light_curve"], planet, folder / "light_curve.png")
    if plots["spectrum"]:
        figs["spectrum"] = figures.spectrum(plots["spectrum"], target, folder / "spectrum.png")
    report["figures"] = sorted(figs)
    render_pdf(report, figs, folder / "report.pdf")
    (folder / "report.csv").write_text(to_csv(report), encoding="utf-8")
    (folder / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def to_csv(report: dict) -> str:
    """Long format: section, item, value, unit, notes."""
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["section", "item", "value", "unit", "notes"])
    w.writerow(["report", "target", report["target"], "", report["created_at"]])
    if report["planet"]:
        w.writerow(["report", "planet", report["planet"], "", ""])
    for m in report["metrics"]:
        w.writerow(["metric", m["label"], m["value"], m["unit"], m["method"]])
    if report["star"]:
        s = report["star"]
        for key in ("object_id", "ra_deg", "dec_deg", "magnitude", "magnitude_band", "spectral_type", "teff_k", "status"):
            w.writerow(["star", key, s[key], "K" if key == "teff_k" else ("deg" if key.endswith("_deg") else ""), ""])
    for p in report["planets"]:
        for key, unit in (("period_days", "d"), ("radius_earth", "Earth radii"), ("semi_major_axis_au", "AU"),
                          ("insolation_earth", "Earth insolation"), ("equilibrium_temp_k", "K"), ("disposition", "")):
            w.writerow(["planet", f"{p['name']} {key}", p.get(key), unit, p.get("source", "")])
    lc = report.get("light_curve")
    if lc and lc.get("measurement"):
        for key, value in lc["measurement"].items():
            w.writerow(["transit", key, value, "ppm" if "ppm" in key else "", ""])
    sp = report.get("spectrum")
    if sp:
        for line in sp["lines"]:
            w.writerow(["spectrum line", line["name"], line["depth_percent"], "% depth",
                        f"observed at {line['wavelength']} Å"])
    for ref in report["references"]:
        w.writerow(["reference", f"[{ref['number']}]", ref["citation"], "", ref["title"]])
    return out.getvalue()


def list_reports() -> list[dict]:
    items = []
    for meta in reports_dir().glob("*/report.json"):
        try:
            r = json.loads(meta.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        items.append({"id": r["id"], "target": r["target"], "planet": r["planet"],
                      "created_at": r["created_at"], "has_narrative": r["narrative"] is not None})
    return sorted(items, key=lambda r: r["created_at"], reverse=True)


def get(report_id: str) -> dict:
    return json.loads((_folder(report_id) / "report.json").read_text(encoding="utf-8"))


def file_path(report_id: str, name: str) -> Path:
    allowed = {"report.pdf", "report.csv", "light_curve.png", "spectrum.png"}
    if name not in allowed:
        raise ReportError("File not found.", 404)
    path = _folder(report_id) / name
    if not path.exists():
        raise ReportError("File not found.", 404)
    return path


def delete(report_id: str) -> None:
    shutil.rmtree(_folder(report_id))
