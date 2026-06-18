"""Dashboard data provider — aggregates the events table into KPIs."""
import json
from datetime import date

from .events import all_rows, rows_where


def spend_today() -> float:
    """Sum of today's spend — powers the operator's spend-cap guard."""
    today = date.today().isoformat()
    return sum(r["cost_usd"] or 0.0 for r in rows_where("ts LIKE ?", (f"{today}%",)))


def summary() -> dict:
    rows = all_rows()
    total = len(rows)
    denom = max(total, 1)  # avoid division by zero on an empty DB

    auto = [r for r in rows if r["route"] == "auto_resolve"]
    spent = sum(r["cost_usd"] or 0.0 for r in rows)
    saved = sum(r["human_cost_saved"] or 0.0 for r in rows)

    by_tier: dict[str, float] = {}
    for r in rows:
        for stage, amt in json.loads(r["tier_costs"] or "{}").items():
            by_tier[stage] = by_tier.get(stage, 0.0) + amt
    by_tier = {k: round(v, 4) for k, v in sorted(by_tier.items())}

    deflection = round(len(auto) / denom, 3)
    return {
        "total_tickets": total,
        "deflection_rate": deflection,
        "dollars_saved": round(saved, 2),
        "dollars_spent": round(spent, 4),
        "net_roi": round(saved - spent, 2),
        "cost_per_resolution": round(spent / denom, 5),
        "escalation_rate": round(1.0 - len(auto) / denom, 3),
        "spend_by_tier": by_tier,
    }
