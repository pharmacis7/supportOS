"""Automated quality measurement against a hand-labeled gold set.

Imports the operator directly (live=False) so it never pollutes metrics.

    python -m eval.run_eval
"""
import json
from collections import Counter

from backend.config import settings
from backend.llm import call
from backend.operator import handle

JUDGE = """Score 0-1 how well the CANDIDATE answer matches the GOLD answer in meaning.
Respond ONLY with a float between 0 and 1."""


def judge(gold: str, candidate: str) -> float:
    out = call(settings.tier1_model, JUDGE,
               f"GOLD:\n{gold}\n\nCANDIDATE:\n{candidate}", max_tokens=10)
    try:
        return float(out["text"].strip()[:5])
    except Exception:
        return 0.5


def highest_tier(res: dict) -> str:
    tiers = res.get("tiers", "")
    for t in ("tier3", "tier2", "tier1"):
        if t in tiers:
            return t
    return "tier0_cache" if "cache" in tiers else "none"


def main(goldset: str = "eval/goldset.jsonl") -> None:
    rows = [json.loads(line) for line in open(goldset, encoding="utf-8") if line.strip()]

    correct_route = 0
    scores = 0.0
    total_cost = 0.0
    tier_mix: Counter = Counter()

    for r in rows:
        res = handle(r["question"], live=False)
        total_cost += res.get("cost_usd", 0.0)
        tier_mix[highest_tier(res)] += 1

        if res.get("route") == r.get("expected_route"):
            correct_route += 1

        if r.get("gold_answer") and res.get("route") == "auto_resolve":
            scores += judge(r["gold_answer"], res["answer"])

    n = len(rows)
    print(f"route accuracy:                 {correct_route / n:.1%}")
    print(f"answer quality (auto-resolved): {scores / n:.2f}")
    print(f"avg cost/ticket:                ${total_cost / n:.5f}")
    print(f"tier mix:                       {dict(tier_mix)}")


if __name__ == "__main__":
    main()
