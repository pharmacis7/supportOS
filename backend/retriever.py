"""RAG retrieval — the "R" in Retrieval-Augmented Generation."""
from .vectorstore import kb, query


def retrieve(question: str, k: int = 4) -> list[dict]:
    """Return the top-k KB chunks most relevant to the question."""
    return query(kb, question, k=k)


def context_block(chunks: list[dict]) -> str:
    """Format retrieved chunks into a readable sources block for the prompt."""
    return "\n\n".join(
        f"[Source: {c['meta'].get('source', 'kb')}]\n{c['doc']}" for c in chunks
    )
