"""Split page text into overlapping chunks that keep their citation details."""

from __future__ import annotations

from dataclasses import dataclass

from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.rag.documents import DocumentInfo, Page

MIN_CHUNK_CHARS = 200  # tiny fragments (headers, page numbers) are not useful answers
MIN_LETTER_RATIO = 0.55  # chunks that are mostly numbers/symbols (tables) are skipped


@dataclass
class Chunk:
    id: str
    text: str
    metadata: dict


def is_useful(text: str) -> bool:
    if len(text) < MIN_CHUNK_CHARS:
        return False
    letters = sum(ch.isalpha() for ch in text)
    return letters / max(1, len(text.replace(" ", ""))) >= MIN_LETTER_RATIO


def chunk_pages(doc: DocumentInfo, pages: list[Page], chunk_size: int, overlap: int) -> list[Chunk]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks: list[Chunk] = []
    for page in pages:
        for n, piece in enumerate(splitter.split_text(page.text)):
            text = " ".join(piece.split())  # one clean line of text per chunk
            if not is_useful(text):
                continue
            chunks.append(Chunk(
                id=f"{doc.id}-p{page.page}-c{n}",
                text=text,
                metadata={
                    "doc_id": doc.id,
                    "citation": doc.citation,
                    "title": doc.title,
                    "year": doc.year,
                    "venue": doc.venue,
                    "page": page.page,
                    "url": doc.url,
                    "doi": doc.doi or "",
                },
            ))
    return chunks
