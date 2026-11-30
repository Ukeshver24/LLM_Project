"""Grounded question answering: catalogue data + retrieved literature -> Gemini -> checked answer.

Every answer comes with a reasoning trace (what the assistant did, step by step) and the
list of sources it was given, so the user can verify each claim.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from app.astronomy.extraction import PLANET_FIELDS, Star
from app.llm.client import LLMClient, Message, get_llm_client
from app.llm.prompts import NO_SOURCES_NOTE, SYSTEM_PROMPT
from app.rag import service as rag
from app.rag.embeddings import Embedder
from app.rag.ranking import name_pattern, normalise
from app.services import catalogue as catalogue_service

MAX_HISTORY_TURNS = 3
_CITATION = re.compile(r"\[(\d+|Data|General)\]", re.IGNORECASE)
# [1, 2] or [Data, 1] -> [1][2] / [Data][1]
_CITATION_GROUP = re.compile(r"\[((?:\d+|Data|General)(?:\s*[,;]\s*(?:\d+|Data|General))+)\]", re.IGNORECASE)
GENERAL = "General"  # marks a statement from the model's general knowledge (not from the sources)
_NOT_FOUND_PHRASES = ("not in the available sources", "not in the sources", "do not contain",
                      "does not contain", "not covered", "no information")


@dataclass
class Turn:
    question: str
    answer: str


@dataclass
class TraceStep:
    step: str
    detail: str
    status: str = "ok"  # ok | warning | error


@dataclass
class Answer:
    question: str
    answer: str
    model: str | None = None
    targets: list[str] = field(default_factory=list)
    catalogue: list[dict[str, Any]] = field(default_factory=list)
    planets: list[dict[str, Any]] = field(default_factory=list)
    sources: list[dict[str, Any]] = field(default_factory=list)
    cited: list[str] = field(default_factory=list)
    trace: list[TraceStep] = field(default_factory=list)


# ---------------------------------------------------------------- targets & context


def find_targets(text: str, stars: list[Star]) -> list[Star]:
    """Stars from the catalogue whose name or alias appears in the text."""
    norm = normalise(text)
    return [s for s in stars
            if any(name_pattern(n).search(norm) for n in [s.object_id, *s.aliases])]


def _fmt(value: Any, unit: str = "") -> str:
    if value is None:
        return "not available"
    if isinstance(value, float):
        value = f"{value:.4g}"
    return f"{value} {unit}".strip()


def catalogue_block(stars: list[Star], planets: list[dict]) -> str:
    lines = []
    for s in stars:
        d = s.to_dict()
        aka = f" (also known as {', '.join(s.aliases)})" if s.aliases else ""
        mag = f"{_fmt(s.magnitude)} ({s.magnitude_band} band)" if s.magnitude is not None else "not available"
        lines.append(
            f"Star {s.object_id}{aka}: RA {d['ra_hms'] or 'not available'}, "
            f"Dec {d['dec_dms'] or 'not available'} (J2000); apparent magnitude {mag}; "
            f"spectral type {s.spectral_type or 'not available'}; "
            f"effective temperature {_fmt(s.teff_k, 'K')}."
        )
        for p in [p for p in planets if p["host"] == s.object_id]:
            values = "; ".join(
                f"{name.replace('_', ' ')} {_fmt(p.get(name), unit)}"
                for name, (_, unit) in PLANET_FIELDS.items() if p.get(name) is not None
            )
            status = f" [{p['disposition']}]" if p.get("disposition") else ""
            lines.append(f"  Planet {p['name']}{status}: {values}.")
    return "\n".join(lines)


def passages_block(hits: list[dict]) -> str:
    return "\n\n".join(
        f"[{i}] {h['citation']}, \"{h['title']}\", page {h['page']}:\n{h['text']}"
        for i, h in enumerate(hits, start=1)
    )


def build_prompt(question: str, catalogue_text: str, passages_text: str) -> str:
    parts = []
    if catalogue_text:
        parts.append("CATALOGUE DATA (from the user's uploaded files; cite as [Data]):\n" + catalogue_text)
    if passages_text:
        parts.append("LITERATURE PASSAGES (cite as [n]):\n" + passages_text)
    if not parts:
        parts.append(NO_SOURCES_NOTE)
    parts.append(f"QUESTION: {question}")
    return "\n\n".join(parts)


# ---------------------------------------------------------------- citation check


def check_citations(text: str, n_passages: int, has_data: bool) -> tuple[str, list[str], list[str]]:
    """Remove citations that point to nothing; return (text, cited, problems)."""
    text = _CITATION_GROUP.sub(lambda m: "".join(f"[{n.strip()}]" for n in re.split(r"[,;]", m.group(1))), text)
    cited, problems = [], []

    def keep(match: re.Match) -> str:
        label = match.group(1)
        valid = (label.lower() == "general" or (label.lower() == "data" and has_data)
                 or (label.isdigit() and 1 <= int(label) <= n_passages))
        if not valid:
            problems.append(f"Removed citation [{label}]: no such source was provided.")
            return ""
        label = {"data": "Data", "general": GENERAL}.get(label.lower(), label)
        if label not in cited:
            cited.append(label)
        return f"[{label}]"

    text = _CITATION.sub(keep, text)
    return re.sub(r"[ \t]+([.,;])", r"\1", text).strip(), cited, problems


# ---------------------------------------------------------------- pipeline


def answer_question(question: str, history: list[Turn] | None = None,
                    llm: LLMClient | None = None, embedder: Embedder | None = None,
                    extra_data: str | None = None, retrieval_query: str | None = None) -> Answer:
    """Answer a question from catalogue data + retrieved literature.

    extra_data: additional measured values (e.g. this app's transit measurement) that
    are added to the catalogue data block and can be cited as [Data].
    retrieval_query: search text for the literature (defaults to the question).
    """
    question = question.strip()
    history = (history or [])[-MAX_HISTORY_TURNS:]
    result = Answer(question=question, answer="")
    trace = result.trace

    # 1. Understand the question (follow-ups like "what about its temperature?" use the
    #    previous question to know which object is meant).
    stars, planets, _, _ = catalogue_service.collect()
    context_text = " ".join([t.question for t in history[-1:]] + [question])
    targets = find_targets(question, stars) or (find_targets(context_text, stars) if history else [])
    result.targets = [s.object_id for s in targets]
    trace.append(TraceStep("Understand the question",
                           f"Objects mentioned: {', '.join(result.targets)}" if targets
                           else "No star from your uploaded data is named; answering from the literature."))

    # 2. Catalogue lookup.
    target_planets = [p for p in planets if p["host"] in result.targets]
    catalogue_text = catalogue_block(targets, target_planets)
    if extra_data:
        catalogue_text = f"{catalogue_text}\n{extra_data}".strip()
    result.catalogue = [s.to_dict() for s in targets]
    result.planets = target_planets
    if targets:
        trace.append(TraceStep("Look up catalogue data",
                               f"{len(targets)} star(s) and {len(target_planets)} planet(s) from your "
                               "uploaded files."))
    elif not stars:
        trace.append(TraceStep("Look up catalogue data",
                               "No data uploaded yet (load the demo data on Step 1 to use it).", "warning"))
    else:
        trace.append(TraceStep("Look up catalogue data", "Not needed for this question."))

    # 3. Literature retrieval.
    if retrieval_query is None:
        retrieval_query = context_text if history and not targets else question
        if history and targets and not find_targets(question, stars):
            retrieval_query = f"{' '.join(result.targets)} {question}"
    try:
        hits = rag.search(retrieval_query, None, embedder)
    except rag.KnowledgeError as err:
        hits = []
        trace.append(TraceStep("Search the literature", err.message, "warning"))
    else:
        best = f"; best match {hits[0]['citation']} p.{hits[0]['page']} ({hits[0]['match_percent']}%)" if hits else ""
        trace.append(TraceStep("Search the literature", f"{len(hits)} passages retrieved{best}."))
    result.sources = [{"number": i, **h} for i, h in enumerate(hits, start=1)]

    # 4. Ask the language model.
    llm = llm or get_llm_client()
    messages = []
    for turn in history:
        messages += [Message("user", turn.question), Message("model", turn.answer)]
    messages.append(Message("user", build_prompt(question, catalogue_text, passages_block(hits))))
    reply = llm.generate(SYSTEM_PROMPT, messages)
    result.model = reply.model
    tokens = reply.usage.get("totalTokenCount")
    trace.append(TraceStep("Generate the answer",
                           f"{reply.model}, {reply.seconds:.1f} s" + (f", {tokens} tokens" if tokens else "")))

    # 5. Check the citations.
    text, cited, problems = check_citations(reply.text, len(hits), bool(catalogue_text))
    if reply.finish_reason == "MAX_TOKENS":
        text += "\n\n(The answer was cut off because it reached the length limit.)"
        problems.append("Answer reached the length limit.")
    says_not_found = any(p in text.lower() for p in _NOT_FOUND_PHRASES)
    if not cited and not says_not_found:
        problems.append("The answer has no citations; treat it with caution.")
    result.answer, result.cited = text, cited
    sourced = [c for c in cited if c != GENERAL]
    general_note = (" Some statements come from the AI's general knowledge [General], "
                    "not from your data or the papers." if GENERAL in cited else "")
    if problems:
        trace.append(TraceStep("Check citations", " ".join(problems) + general_note, "warning"))
    elif sourced:
        shown = ", ".join(f"[{c}]" for c in sourced)
        trace.append(TraceStep("Check citations", f"All citations point to provided sources ({shown})."
                               + general_note))
    else:
        trace.append(TraceStep("Check citations", "Answered from the AI's general knowledge [General]; "
                               "your data and the papers did not cover this question."
                               if GENERAL in cited else "No citations needed."))
    return result
