"""Download the knowledge-base PDFs listed in data/knowledge_base/documents.json.

Run from the project root:
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\download_knowledge_base.py

Each PDF is checked: it must be a real PDF and its first pages must contain the
document's "verify" phrase, so a wrong or changed file is never used silently.
PDFs go to data/knowledge_base/papers/ (git-ignored: we do not re-publish papers).
"""

from __future__ import annotations

import io
import json
import logging
import sys
import time
from pathlib import Path

import httpx
from pypdf import PdfReader

PROJECT_ROOT = Path(__file__).resolve().parents[2]
KB_DIR = PROJECT_ROOT / "data" / "knowledge_base"
PAPERS_DIR = KB_DIR / "papers"

logging.getLogger("pypdf").setLevel(logging.ERROR)  # hide harmless PDF-structure warnings


def normalise(text: str) -> str:
    text = text.replace("­", "")  # invisible soft hyphens (e.g. "Earth-­sized")
    text = text.replace("ﬁ", "fi").replace("ﬂ", "fl").replace("‐", "-").replace("–", "-")
    return " ".join(text.split()).lower()


def first_pages_text(content: bytes, pages: int = 2) -> str:
    reader = PdfReader(io.BytesIO(content))
    return normalise(" ".join((p.extract_text() or "") for p in reader.pages[:pages]))


def main() -> int:
    docs = json.loads((KB_DIR / "documents.json").read_text(encoding="utf-8"))["documents"]
    PAPERS_DIR.mkdir(parents=True, exist_ok=True)
    failures = 0
    with httpx.Client(timeout=180, follow_redirects=True) as client:
        for doc in docs:
            path = PAPERS_DIR / f"{doc['id']}.pdf"
            if path.exists():
                content = path.read_bytes()
                print(f"  have  {path.name}")
            else:
                r = client.get(doc["url"])
                if r.status_code != 200 or not r.content.startswith(b"%PDF-"):
                    print(f"  FAIL  {doc['id']}: HTTP {r.status_code}, not a PDF")
                    failures += 1
                    continue
                content = r.content
                if "arxiv.org" in doc["url"]:
                    time.sleep(3.5)  # be polite to arXiv
            if normalise(doc["verify"]) not in first_pages_text(content):
                print(f"  FAIL  {doc['id']}: phrase '{doc['verify']}' not found on first pages")
                path.unlink(missing_ok=True)
                failures += 1
                continue
            if not path.exists():
                path.write_bytes(content)
            print(f"  ok    {path.name} ({len(content) / 1e6:.1f} MB) - {doc['citation']}")
    print("Done." if not failures else f"Done with {failures} failure(s).")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
