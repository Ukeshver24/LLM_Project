"""Hybrid ranking: semantic similarity plus a boost for exact names in the question.

Small embedding models capture meaning well but pay little attention to exact
identifiers ("Kepler-452b", "PDCSAP_FLUX"). We therefore fetch extra candidates by
meaning and rank passages that mention an identifier from the question first.
The reported match % stays the pure semantic similarity.
"""

from __future__ import annotations

import re

MENTION_BOOST = 0.15

# Star/planet designations: Kepler-452b, Kepler-452 b, KOI-571, KIC 8120608, TOI-700 d …
_OBJECT = re.compile(r"\b(Kepler|KOI|K2|TOI|KIC|TIC|HD|GJ|TRAPPIST)[- ]?(\d+)(?:[ .]?([a-z])\b)?", re.I)
# Technical keywords: PDCSAP_FLUX, SAP_QUALITY, SIMPLE, NAXIS, BITPIX …
_KEYWORD = re.compile(r"\b[A-Z][A-Z0-9]*_[A-Z0-9_]+\b|\b[A-Z]{4,}\b")


def find_identifiers(query: str) -> list[str]:
    """Names to look for in passages (host star form, so 'Kepler-452b' -> 'Kepler-452')."""
    found: list[str] = []
    for m in _OBJECT.finditer(query):
        name = f"{m.group(1)}-{m.group(2)}" if m.group(1).upper() not in ("KIC", "TIC", "HD", "GJ") \
            else f"{m.group(1)} {m.group(2)}"
        if name not in found:
            found.append(name)
    for m in _KEYWORD.finditer(query):
        if m.group(0) not in found:
            found.append(m.group(0))
    return found


def _normalise(text: str) -> str:
    return re.sub(r"[\s\-]+", " ", text.lower())


def name_pattern(name: str) -> re.Pattern:
    """Match a name as a whole word, optionally followed by a planet letter
    ('kepler 186' matches 'Kepler-186f' and 'Kepler-186 f', but not 'Kepler-1860')."""
    return re.compile(rf"\b{re.escape(_normalise(name))}(?: ?[a-z])?\b")


def mentions(text: str, identifiers: list[str]) -> list[str]:
    norm = _normalise(text)
    return [i for i in identifiers if name_pattern(i).search(norm)]


def normalise(text: str) -> str:
    return _normalise(text)


def rerank(hits: list[dict], query: str, top_k: int) -> list[dict]:
    identifiers = find_identifiers(query)
    for hit in hits:
        hit["mentions"] = mentions(hit["text"], identifiers)
        hit["_score"] = hit["similarity"] + (MENTION_BOOST if hit["mentions"] else 0.0)
    ranked = sorted(hits, key=lambda h: h["_score"], reverse=True)[:top_k]
    for hit in ranked:
        del hit["_score"]
    return ranked
