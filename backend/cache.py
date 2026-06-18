"""Semantic cache over past resolved tickets.

Unlike a key-value cache, this matches by *meaning*: a new question is
embedded and compared to past tickets by cosine similarity. Above the
threshold we return the stored answer at ~$0 cost (only a local embedding).
"""
from .config import settings
from .vectorstore import query, tickets


def lookup(question: str):
    hits = query(tickets, question, k=1)
    if not hits:
        return None
    top = hits[0]
    similarity = 1 - top["distance"]  # cosine distance → similarity
    if similarity >= settings.cache_sim_threshold:
        return {"answer": top["meta"].get("answer", ""), "similarity": similarity}
    return None
