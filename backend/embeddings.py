"""Text → vector embeddings via sentence-transformers.

The model is loaded once at import time (~2s) so every subsequent embed()
call is instant. all-MiniLM-L6-v2 is 80MB, runs on CPU, and emits
L2-normalised 384-dim vectors (so cosine similarity == dot product).
"""
from sentence_transformers import SentenceTransformer

from .config import settings

_model = SentenceTransformer(settings.embed_model)


def embed(texts: list[str]) -> list[list[float]]:
    return _model.encode(texts, normalize_embeddings=True).tolist()
