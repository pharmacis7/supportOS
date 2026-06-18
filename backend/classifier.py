"""One-shot ticket triage: intent / urgency / risk / sentiment.

Always uses the cheapest Tier-1 model with a tiny token budget because we
call this on every ticket and the output is a small JSON object.
"""
from .config import settings
from .llm import call
from .utils import parse_json, with_cost

CLASSIFIER_SYSTEM = """You classify customer-support tickets. Respond with ONLY a JSON object, no prose:
{"intent": "<billing|account|technical|shipping|refund|other>",
 "urgency": "<low|medium|high>",
 "requires_action": <true|false>,
 "angry": <true|false>}"""

# Fail-safe: an unparseable ticket is treated as risky → routed to a human.
_FALLBACK = {"intent": "other", "urgency": "medium", "requires_action": True, "angry": False}


def classify(question: str) -> dict:
    out = call(settings.tier1_model, CLASSIFIER_SYSTEM, question, max_tokens=120)
    data = parse_json(out["text"], _FALLBACK)
    return with_cost(data, out)
