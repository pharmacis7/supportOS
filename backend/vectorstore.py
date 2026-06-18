"""ChromaDB vector store — persistent, embedded, no server required.

Two collections mirror the two retrieval use-cases:
  kb      — Wix knowledge-base articles (source for RAG retrieval)
  tickets — past resolved tickets (source for the semantic cache)
"""
import chromadb

from .config import settings
from .embeddings import embed

_client = chromadb.PersistentClient(path=settings.chroma_path)
kb = _client.get_or_create_collection("kb")
tickets = _client.get_or_create_collection("tickets")


def add(collection, ids: list[str], docs: list[str], metadatas: list[dict]) -> None:
    collection.add(
        ids=ids,
        documents=docs,
        embeddings=embed(docs),
        metadatas=metadatas,
    )


def query(collection, text: str, k: int = 5) -> list[dict]:
    res = collection.query(query_embeddings=embed([text]), n_results=k)
    return [
        {"doc": d, "meta": m, "distance": dist}
        for d, m, dist in zip(
            res["documents"][0], res["metadatas"][0], res["distances"][0]
        )
    ]
