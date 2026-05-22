"""Semantic retrieval over regulation reference texts (ChromaDB).

Used for *narrative* questions ("what are my obligations under REACH Article
33?") where the structured store can't help. Every passage is returned with its
source citation so the agent can attribute claims.
"""
from __future__ import annotations

import json

from . import config, seed_data


def _docs() -> list[dict]:
    """Seed regulation docs plus any extra JSONL docs dropped in data/corpus/."""
    docs = list(seed_data.REG_DOCS)
    if config.CORPUS_DIR.exists():
        for path in sorted(config.CORPUS_DIR.glob("*.jsonl")):
            for line in path.read_text().splitlines():
                line = line.strip()
                if line:
                    docs.append(json.loads(line))
    return docs


def _client():
    import chromadb
    config.CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(path=str(config.CHROMA_DIR))


def get_collection():
    return _client().get_or_create_collection(config.CHROMA_COLLECTION)


def build_index(force: bool = False) -> int:
    """(Re)build the vector index. Idempotent. Returns number of docs indexed."""
    client = _client()
    if force:
        try:
            client.delete_collection(config.CHROMA_COLLECTION)
        except Exception:
            pass
    col = client.get_or_create_collection(config.CHROMA_COLLECTION)
    docs = _docs()
    if col.count() >= len(docs) and not force:
        return col.count()
    col.upsert(
        ids=[d["id"] for d in docs],
        documents=[d["text"] for d in docs],
        metadatas=[{"title": d["title"], "source": d["source"],
                    "jurisdiction": d.get("jurisdiction", "")} for d in docs],
    )
    return col.count()


def search(query: str, k: int = 3) -> list[dict]:
    """Return up to k regulation passages most relevant to the query."""
    col = get_collection()
    if col.count() == 0:
        build_index()
        col = get_collection()
    res = col.query(query_texts=[query], n_results=min(k, max(1, col.count())),
                    include=["documents", "metadatas", "distances"])
    out = []
    for doc, meta, dist in zip(res["documents"][0], res["metadatas"][0], res["distances"][0]):
        out.append({
            "title": meta.get("title", ""),
            "source": meta.get("source", ""),
            "jurisdiction": meta.get("jurisdiction", ""),
            "text": doc,
            "relevance": round(1.0 / (1.0 + float(dist)), 3),
        })
    return out
