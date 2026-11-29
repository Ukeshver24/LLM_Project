"""Build the knowledge-base vector index from the terminal.

Run from the project root (after download_knowledge_base.py):
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\build_knowledge_index.py
"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # make "app" importable

from app.rag import service  # noqa: E402

if __name__ == "__main__":
    started = time.time()
    try:
        info = service.build_index()
    except service.KnowledgeError as err:
        print("Error:", err.message)
        sys.exit(1)
    for doc in info["documents"]:
        skipped = f"  (unreadable pages: {doc['unreadable_pages']})" if doc["unreadable_pages"] else ""
        print(f"  {doc['id']:<30} {doc['pages']:>4} pages {doc['chunks']:>5} chunks{skipped}")
    if info["missing"]:
        print("  missing PDFs:", ", ".join(info["missing"]))
    print(f"Indexed {info['chunk_count']} chunks with {info['embedding_model']} "
          f"in {time.time() - started:.0f} s.")
