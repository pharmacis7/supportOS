"""The ONLY module that talks to the Gemini API.

Every other module calls `call()` from here, so swapping LLM providers means
editing this one file. Returns a dict with the text plus full token/cost
accounting so the operator can track spend per tier.
"""
from google import genai
from google.genai import types

from .config import settings, cost_usd

_client = genai.Client(api_key=settings.gemini_api_key)


def call(model: str, system: str, user: str, max_tokens: int = 600) -> dict:
    """One round-trip to Gemini.

    Args:
        model: Gemini model ID (tier1/tier2/tier3 from settings).
        system: System instruction text.
        user: User message.
        max_tokens: Cap on the response length.
    """
    resp = _client.models.generate_content(
        model=model,
        contents=user,
        config=types.GenerateContentConfig(
            system_instruction=system,
            max_output_tokens=max_tokens,
            temperature=0.0,
        ),
    )

    text = resp.text or ""
    usage = resp.usage_metadata
    in_tokens = getattr(usage, "prompt_token_count", 0) or 0
    out_tokens = getattr(usage, "candidates_token_count", 0) or 0
    cached = getattr(usage, "cached_content_token_count", 0) or 0

    return {
        "text": text,
        "model": model,
        "in_tokens": in_tokens,
        "out_tokens": out_tokens,
        "cached_tokens": cached,
        "cost": cost_usd(model, in_tokens, out_tokens, cached),
    }
