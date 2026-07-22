#!/usr/bin/env python3
"""Ingest data/knowledge/*.md into the configured vector store.

Chunking is conservative (paragraph-grouped, ~700 chars) — the corpus is small enough that
recall is what matters, not speed. Ported unchanged from fusion360-agent's ingest script.
"""
from __future__ import annotations

import sys
from pathlib import Path

from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from agent.tools.rag import KNOWLEDGE_DIR, get_store  # noqa: E402

TARGET_CHARS = 700


def chunk(text: str) -> list[str]:
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    out: list[str] = []
    buf = ""
    for p in paragraphs:
        if not buf:
            buf = p
            continue
        if len(buf) + len(p) + 2 <= TARGET_CHARS:
            buf = f"{buf}\n\n{p}"
        else:
            out.append(buf)
            buf = p
    if buf:
        out.append(buf)
    return out


def main() -> int:
    load_dotenv(REPO_ROOT / ".env")
    store = get_store()

    files = sorted(p for p in KNOWLEDGE_DIR.glob("*.md") if p.name != "manifest.md")
    if not files:
        print(f"No corpus files in {KNOWLEDGE_DIR}. Add some .md sources and retry.")
        return 1

    docs: list[tuple[str, str]] = []
    for f in files:
        text = f.read_text(encoding="utf-8")
        chunks = chunk(text)
        print(f"  {f.name}: {len(chunks)} chunks")
        for c in chunks:
            docs.append((f.name, c))

    store.upsert(docs)
    print(f"\nIngested {len(docs)} chunks from {len(files)} files into the store.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
