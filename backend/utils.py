"""Shared helpers: robust JSON extraction + cost bookkeeping."""
import json
import re

# Grab everything between the first { and the last } (DOTALL so it spans newlines).
_JSON_RE = re.compile(r"\{.*\}", re.DOTALL)


def parse_json(text: str, fallback: dict) -> dict:
    """Extract a JSON object from possibly-messy LLM output.

    Models sometimes wrap JSON in markdown fences or add prose; the regex
    isolates the object. If anything fails we return the fallback so callers
    can fail-safe rather than crash.
    """
    match = _JSON_RE.search(text or "")
    if not match:
        return dict(fallback)
    try:
        return json.loads(match.group(0))
    except Exception:
        return dict(fallback)


def with_cost(data: dict, llm_out: dict) -> dict:
    """Attach billing metadata from an llm.call() result onto a payload."""
    data["_cost"] = llm_out["cost"]
    data["_in"] = llm_out["in_tokens"]
    data["_out"] = llm_out["out_tokens"]
    data["_model"] = llm_out["model"]
    return data
