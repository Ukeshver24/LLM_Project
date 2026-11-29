"""Static report figures (Matplotlib, print-friendly light theme).

Colours are the validated light-mode slots of the app's chart palette.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # draw to files only; no window
import matplotlib.pyplot as plt  # noqa: E402

BLUE, ORANGE, GREY, INK, INK2 = "#257de0", "#f47230", "#9a9a9a", "#191919", "#666666"


def _style(ax, xlabel: str, ylabel: str) -> None:
    ax.set_xlabel(xlabel, color=INK2, fontsize=9)
    ax.set_ylabel(ylabel, color=INK2, fontsize=9)
    ax.tick_params(colors=INK2, labelsize=8)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#c2c2c2")
    ax.grid(axis="y", color="#e7e7e7", linewidth=0.6)
    ax.set_axisbelow(True)


def folded_light_curve(lc: dict, planet: str, path: Path) -> Path:
    fig, ax = plt.subplots(figsize=(7.2, 3.0), dpi=160)
    pts = lc["folded"]
    ax.scatter([p["x"] for p in pts], [p["y"] for p in pts], s=2, color=GREY, alpha=0.45,
               linewidths=0, label="Measurements")
    dur = lc["ephemeris"]["duration_hours"]
    ax.axvspan(-dur / 2, dur / 2, color=BLUE, alpha=0.06, linewidth=0)
    if lc.get("binned"):
        ax.plot([b["x"] for b in lc["binned"]], [b["y"] for b in lc["binned"]], color=BLUE,
                linewidth=1.6, label="Binned median")
    if lc.get("model"):
        ax.plot([m["x"] for m in lc["model"]], [m["y"] for m in lc["model"]], color=ORANGE,
                linewidth=1.4, linestyle="--", label="Box model (measured depth)")
    ys = sorted(p["y"] for p in pts)
    if ys:
        lo, hi = ys[int(len(ys) * 0.01)], ys[int(len(ys) * 0.99) - 1]
        pad = (hi - lo) * 0.15 or 1e-4
        ax.set_ylim(lo - pad, hi + pad)
    _style(ax, f"Hours from mid-transit of {planet}", "Relative flux")
    ax.legend(fontsize=7, frameon=False, loc="lower right", ncols=3)
    ax.ticklabel_format(axis="y", useOffset=False)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return path


def spectrum(sp: dict, star: str, path: Path) -> Path:
    fig, ax = plt.subplots(figsize=(7.2, 3.0), dpi=160)
    ax.plot([p["x"] for p in sp["points"]], [p["y"] for p in sp["points"]], color=BLUE, linewidth=0.6)
    ys = sorted(p["y"] for p in sp["points"])
    top = ys[int(len(ys) * 0.995) - 1] * 1.12
    shown = [line for line in sp["lines"] if line["depth_percent"] is not None]
    for i, line in enumerate(shown):
        ax.axvline(line["wavelength"], color=INK2, linestyle=":", linewidth=0.8)
        # alternate label heights so close lines (H-beta, Mg I b) do not overlap
        ax.text(line["wavelength"], top * (1.0 if i % 2 == 0 else 1.07), line["name"],
                ha="center", va="bottom", fontsize=7, color=INK,
                bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.0})
    ax.set_ylim(0, top * 1.16)
    _style(ax, f"Wavelength (Å, {sp['wavelength_frame']})", "Relative intensity")
    ax.set_title(f"{star}: {sp['label']}", fontsize=8, color=INK2, loc="left")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return path
