"""Knowledge-base documents: the catalogue (documents.json) and PDF text extraction."""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader

from app.config import get_settings

logging.getLogger("pypdf").setLevel(logging.ERROR)  # hide harmless PDF-structure warnings

# A line that starts the reference list of a research paper.
_REFERENCES_HEADING = re.compile(r"^\s*(references( and notes)?|bibliography|literature cited)\s*:?\s*$",
                                 re.IGNORECASE)


@dataclass
class DocumentInfo:
    id: str
    group: str
    citation: str
    title: str
    authors: str
    year: int
    venue: str
    doi: str | None
    arxiv: str | None
    url: str
    topic: str

    @property
    def is_paper(self) -> bool:
        return self.group in ("A", "B")


@dataclass
class Page:
    doc_id: str
    page: int  # 1-based page number in the PDF
    text: str


def knowledge_base_dir() -> Path:
    settings = get_settings()
    return settings.resolve(Path(settings.knowledge_base_dir))


def pdf_path(doc_id: str) -> Path:
    return knowledge_base_dir() / "papers" / f"{doc_id}.pdf"


def load_catalogue() -> list[DocumentInfo]:
    data = json.loads((knowledge_base_dir() / "documents.json").read_text(encoding="utf-8"))
    fields = DocumentInfo.__dataclass_fields__
    return [DocumentInfo(**{k: v for k, v in d.items() if k in fields}) for d in data["documents"]]


def clean_text(text: str) -> str:
    """Repair common PDF-extraction artefacts without changing the content."""
    text = text.replace("­", "")  # invisible soft hyphens
    text = re.sub("[​‌‍﻿]", "", text)  # zero-width characters ("Kepler-​186")
    text = text.replace("ﬁ", "fi").replace("ﬂ", "fl").replace("ﬀ", "ff").replace("ﬃ", "ffi")
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)  # words split across lines: "habit-\nable"
    text = re.sub(r"[ \t]+", " ", text)  # repeated spaces (e.g. "An  Earth  sized")
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_pages(path: Path, doc: DocumentInfo) -> tuple[list[Page], list[int]]:
    """Text of each page of a PDF (see pages_from_raw) and the page numbers that
    could not be read (e.g. a very dense figure exceeding pypdf's safety limits)."""
    reader = PdfReader(path)
    raw_pages, skipped = [], []
    for number, page in enumerate(reader.pages, start=1):
        try:
            raw_pages.append(page.extract_text() or "")
        except Exception:  # noqa: BLE001 - one unreadable page must not stop the build
            raw_pages.append("")
            skipped.append(number)
    return pages_from_raw(raw_pages, doc), skipped


def pages_from_raw(raw_pages: list[str], doc: DocumentInfo) -> list[Page]:
    """Clean page texts. For research papers, stop at the reference list."""
    pages: list[Page] = []
    for number, raw in enumerate(raw_pages, start=1):
        if doc.is_paper:
            lines = raw.splitlines()
            cut = next((i for i, line in enumerate(lines) if _REFERENCES_HEADING.match(line)), None)
            if cut is not None:
                before = clean_text("\n".join(lines[:cut]))
                if before:
                    pages.append(Page(doc.id, number, before))
                break  # everything after "References" is citations, not content
        text = clean_text(raw)
        if text:
            pages.append(Page(doc.id, number, text))
    return pages
