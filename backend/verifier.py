"""Quality gate: grounding + confidence grading.

A separate verification step (a "second pair of eyes") catches hallucinations
the drafting model is biased to miss. Always uses Tier-1 — grading is a cheap
classification task, much easier than generating the answer itself.
"""
from .config import settings
from .llm import call
from .utils import parse_json

VERIFY_SYSTEM = """You are a strict grader. Given SOURCES and a DRAFT answer, judge:
1) grounded: is every claim in the draft supported by the sources?
2) confidence: 0.0-1.0, how confident a customer-safe answer this is.
Respond with ONLY JSON: {"grounded": <bool>, "confidence": <float>, "reason": "<short>"}"""

_FALLBACK = {"grounded": False, "confidence": 0.0, "reason": "parse error"}


def verify(question: str, draft_text: str, chunks: list[dict]) -> dict:
    # Short-circuit: the model explicitly flagged it can't answer.
    if "INSUFFICIENT_CONTEXT" in (draft_text or ""):
        return {"grounded": False, "confidence": 0.0,
                "reason": "model flagged insufficient context", "_cost": 0.0}

    sources = "\n\n".join(c["doc"] for c in chunks)
    user = f"SOURCES:\n{sources}\n\nDRAFT:\n{draft_text}"
    out = call(settings.tier1_model, VERIFY_SYSTEM, user, max_tokens=150)
    verdict = parse_json(out["text"], _FALLBACK)
    verdict["_cost"] = out["cost"]
    return verdict


def passes(verdict: dict) -> bool:
    """Gate: a draft auto-sends only if grounded AND confident enough."""
    return bool(verdict.get("grounded")) and \
        verdict.get("confidence", 0.0) >= settings.confidence_threshold
