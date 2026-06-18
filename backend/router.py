"""RAG-grounded answer drafter + the escalation tier list.

The model is told to answer ONLY from the retrieved sources and to reply
"INSUFFICIENT_CONTEXT" when they don't cover the question — that string is the
signal the operator uses to escalate to a more capable (more expensive) tier.
"""
from .config import settings
from .llm import call
from .retriever import context_block, retrieve

ANSWER_SYSTEM = """You are a support agent. Answer ONLY using the provided sources.
If the sources do not contain the answer, reply EXACTLY: "INSUFFICIENT_CONTEXT".
Be concise and friendly. Cite the source name in brackets."""

# Cheapest → most capable. Adding a tier is a one-line change.
ESCALATION_TIERS = [settings.tier1_model, settings.tier2_model, settings.tier3_model]


def draft(question: str, model: str) -> dict:
    chunks = retrieve(question)
    ctx = context_block(chunks)
    user = f"Sources:\n{ctx}\n\nCustomer question: {question}"
    out = call(model, ANSWER_SYSTEM, user, max_tokens=600)
    out["chunks"] = chunks
    return out
