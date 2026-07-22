"""RAG over the general mechanical-design knowledge corpus (data/knowledge/).

Ported from fusion360-agent's agent/tools/rag.py: same Chroma-default / pgvector-adapter
split behind one VectorStore interface, just exposed as a plain LangChain @tool instead of
an SDK in-process MCP tool (deepagents consumes plain LangChain tools directly).
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from langchain_core.tools import tool

KNOWLEDGE_DIR = Path(__file__).resolve().parents[2] / "data" / "knowledge"
COLLECTION_NAME = "nx_agent_corpus"


@dataclass
class Passage:
    text: str
    source: str
    score: float


class VectorStore(Protocol):
    def query(self, text: str, k: int) -> list[Passage]: ...
    def upsert(self, docs: list[tuple[str, str]]) -> None: ...  # (source_path, text_chunk)


# --------------------------------------------------------------------------- Chroma


class ChromaStore:
    def __init__(self, persist_dir: Path):
        import chromadb
        from chromadb.config import Settings

        self._client = chromadb.PersistentClient(
            path=str(persist_dir),
            settings=Settings(anonymized_telemetry=False),
        )
        self._collection = self._client.get_or_create_collection(name=COLLECTION_NAME)

    def query(self, text: str, k: int) -> list[Passage]:
        res = self._collection.query(query_texts=[text], n_results=k)
        docs = res.get("documents", [[]])[0]
        metas = res.get("metadatas", [[]])[0]
        dists = res.get("distances", [[]])[0]
        out = []
        for doc, meta, dist in zip(docs, metas, dists):
            out.append(
                Passage(
                    text=doc,
                    source=(meta or {}).get("source", "unknown"),
                    score=1.0 - float(dist),
                )
            )
        return out

    def upsert(self, docs: list[tuple[str, str]]) -> None:
        ids = [f"{i:06d}" for i in range(len(docs))]
        self._collection.upsert(
            ids=ids,
            documents=[d[1] for d in docs],
            metadatas=[{"source": d[0]} for d in docs],
        )


# --------------------------------------------------------------------------- pgvector adapter


class PgVectorStore:
    """Thin adapter behind the same interface as ChromaStore. Not used by default."""

    def __init__(self, dsn: str):  # pragma: no cover - production path
        try:
            import psycopg  # noqa: F401
        except ImportError as e:
            raise RuntimeError(
                "psycopg not installed. `pip install .[pgvector]` to use this backend."
            ) from e
        self._dsn = dsn

    def query(self, text: str, k: int) -> list[Passage]:  # pragma: no cover
        raise NotImplementedError("pgvector backend is a roadmap adapter, not wired for v1.")

    def upsert(self, docs: list[tuple[str, str]]) -> None:  # pragma: no cover
        raise NotImplementedError("pgvector backend is a roadmap adapter, not wired for v1.")


# --------------------------------------------------------------------------- factory + tool


def get_store() -> VectorStore:
    backend = os.environ.get("RAG_BACKEND", "chroma").lower()
    if backend == "pgvector":
        return PgVectorStore(dsn=os.environ["PGVECTOR_DSN"])
    persist_dir = Path(os.environ.get("CHROMA_DIR", "./data/.chroma")).resolve()
    persist_dir.mkdir(parents=True, exist_ok=True)
    return ChromaStore(persist_dir=persist_dir)


@tool
def rag_search(query: str, k: int = 5) -> str:
    """Retrieve passages from the general mechanical-design knowledge corpus: DFM rules,
    ASME Y14.5 GD&T primer, tolerancing/fits, materials, and NX modeling conventions. Call
    this before invoking a geometry skill when defaults (tolerances, materials, hole-edge
    distances, etc.) aren't specified by the user, and always before the dfm-check skill
    verifies a part.
    """
    store = get_store()
    passages = store.query(query, k=k)
    if not passages:
        return "No passages indexed yet. Run `make ingest` to load the corpus, then retry."
    blocks = [f"[{i + 1}] ({p.source}, score={p.score:.2f})\n{p.text}" for i, p in enumerate(passages)]
    return "\n\n---\n\n".join(blocks)
