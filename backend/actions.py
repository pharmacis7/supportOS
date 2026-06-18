"""Safety rails — the two human-escalation gates.

Pre-gate runs on the classifier output alone (before any expensive drafting),
so tickets we already know need a human skip the escalation ladder. The
post-gate runs on the verified answer as a final ungrounded/low-confidence check.
"""
RISKY_INTENTS = {"refund", "billing"}


def requires_human_pre(cls: dict) -> tuple[bool, str]:
    if cls.get("requires_action") or cls.get("intent") in RISKY_INTENTS:
        return True, "risky_action_requires_approval"
    if cls.get("angry"):
        return True, "negative_sentiment"
    return False, ""


def requires_human_post(verdict: dict) -> tuple[bool, str]:
    if not verdict.get("grounded"):
        return True, "ungrounded"
    if verdict.get("confidence", 0.0) < 0.5:
        return True, "very_low_confidence"
    return False, ""
