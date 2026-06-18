"""The brain — orchestrates the full ticket lifecycle.

Six-step pipeline every ticket flows through:
  0. Spend-cap guard   — circuit breaker if the daily budget is exhausted
  1. Semantic cache    — return a cached answer at ~$0 cost
  2. Classify          — intent / urgency / risk / sentiment (Tier 1)
  3. Pre-human gate     — risky/angry tickets skip the ladder, go to a human
  4. Escalation ladder  — Tier1 → Tier2 → Tier3, stop at the first passing answer
  5. Post-human gate    — final grounding/confidence check before auto-send
"""
import json
import uuid
from datetime import datetime, timezone

from . import actions, cache, classifier, router, verifier
from .config import settings
from .events import log_event
from .metrics import spend_today


def _stage_name(model: str) -> str:
    return {
        settings.tier1_model: "tier1",
        settings.tier2_model: "tier2",
        settings.tier3_model: "tier3",
    }.get(model, "tier?")


def handle(question: str, live: bool = True) -> dict:
    """Process a single support ticket end-to-end.

    Args:
        question: the raw customer question.
        live: when False, the event is NOT logged (used by eval/shadow runs).
    """
    ticket_id = uuid.uuid4().hex[:8]
    tier_costs: dict[str, float] = {}

    def spend(stage: str, amount: float):
        tier_costs[stage] = tier_costs.get(stage, 0.0) + amount

    def _finish(route, reason, answer, tiers, cls=None, verdict=None) -> dict:
        total_cost = round(sum(tier_costs.values()), 6)
        event = {
            "ticket_id": ticket_id,
            "ts": datetime.now(timezone.utc).isoformat(),
            "route": route,
            "reason": reason,
            "answer": answer,
            "cost_usd": total_cost,
            "tier_costs": tier_costs,
            "tier_costs_json": json.dumps(tier_costs),
            "tiers": ",".join(tiers),
            "intent": cls.get("intent") if cls else None,
            "confidence": verdict.get("confidence") if verdict else None,
            "human_cost_saved": settings.human_cost_per_ticket_usd
            if route == "auto_resolve" else 0.0,
        }
        if live:
            log_event(event)
        event.pop("tier_costs_json", None)  # internal-only field
        return event

    tiers_used: list[str] = []

    # ── 0. Spend-cap guard ───────────────────────────────────────────────────
    if spend_today() >= settings.daily_spend_cap_usd:
        return _finish("human", "spend_cap_reached", "", tiers_used)

    # ── 1. Semantic cache (~$0) ────────────────────────────────────────────────
    cached = cache.lookup(question)
    if cached:
        tiers_used.append("tier0_cache")
        return _finish("auto_resolve", "cache_hit", cached["answer"], tiers_used)

    # ── 2. Classify ────────────────────────────────────────────────────────────
    cls = classifier.classify(question)
    spend("classifier", cls["_cost"])
    tiers_used.append("classifier")

    # ── 3. Pre-human gate ──────────────────────────────────────────────────────
    needs_human, reason = actions.requires_human_pre(cls)
    if needs_human:
        suggestion = router.draft(question, settings.tier1_model)
        spend("tier1", suggestion["cost"])
        tiers_used.append("tier1_suggestion")
        return _finish("human", reason, suggestion["text"], tiers_used, cls=cls)

    # ── 4. Escalation ladder ────────────────────────────────────────────────────
    answer, verdict, resolved = "", None, False
    for model in router.ESCALATION_TIERS:
        stage = _stage_name(model)

        d = router.draft(question, model)
        spend(stage, d["cost"])
        tiers_used.append(stage)

        verdict = verifier.verify(question, d["text"], d["chunks"])
        spend(stage, verdict["_cost"])
        answer = d["text"]

        if verifier.passes(verdict):
            resolved = True
            break  # good enough — don't spend on a higher rung

    # ── 5. Final routing ────────────────────────────────────────────────────────
    if not resolved:
        return _finish("human", "exhausted_tiers_low_confidence", answer,
                       tiers_used, cls=cls, verdict=verdict)

    needs_human, reason = actions.requires_human_post(verdict)
    if needs_human:
        return _finish("human", reason, answer, tiers_used, cls=cls, verdict=verdict)

    return _finish("auto_resolve", "ok", answer, tiers_used, cls=cls, verdict=verdict)
