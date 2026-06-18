"""Load the KB + ticket cache into ChromaDB.

Run once before starting the server:
    python -m backend.ingest

  kb      ← wix_kb_corpus.jsonl  (article `contents` → RAG retrieval)
  tickets ← test.jsonl           (resolved Q&A → semantic cache)
"""
import hashlib
import json

from .vectorstore import add, kb, tickets

BATCH_SIZE = 256


def _stable_id(text: str, source: str) -> str:
    """Deterministic ID so re-running ingest doesn't create duplicates."""
    return hashlib.sha256(f"{text}:{source}".encode()).hexdigest()


def _load(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def _batched_add(collection, ids, docs, metadatas) -> None:
    for i in range(0, len(ids), BATCH_SIZE):
        add(
            collection,
            ids[i:i + BATCH_SIZE],
            docs[i:i + BATCH_SIZE],
            metadatas[i:i + BATCH_SIZE],
        )
        print(f"  {min(i + BATCH_SIZE, len(ids))}/{len(ids)} ingested")


def ingest_kb(path: str = "wix_kb_corpus.jsonl") -> None:
    rows = _load(path)
    ids = [r.get("id") or _stable_id(r["contents"], "kb") for r in rows]
    docs = [r["contents"] for r in rows]
    metadatas = [
        {
            "source": "kb",
            "title": r.get("title", ""),
            "url": r.get("url", ""),
            "article_type": r.get("article_type", ""),
        }
        for r in rows
    ]
    print(f"Ingesting {len(ids)} KB articles ...")
    _batched_add(kb, ids, docs, metadatas)
    print("KB ingestion complete.")


def ingest_tickets(path: str = "test.jsonl") -> None:
    rows = _load(path)
    ids = [_stable_id(r["question"], "tickets") for r in rows]
    docs = [r["question"] for r in rows]
    metadatas = [
        {
            "source": "tickets",
            "answer": r.get("answer", ""),
            "article_ids": ",".join(r.get("article_ids", [])),
        }
        for r in rows
    ]
    print(f"Ingesting {len(ids)} ticket cache entries ...")
    _batched_add(tickets, ids, docs, metadatas)
    print("Ticket cache ingestion complete.")


if __name__ == "__main__":
    ingest_kb()
    ingest_tickets()
