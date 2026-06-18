"""Shadow mode — replay historical tickets WITHOUT sending replies.

Runs each ticket through the operator with live=False, then uses an LLM-as-judge
to compare the AI answer against the real human answer. Reports the deflection
rate and the agreement rate so you can gauge readiness before going live.

    python -m backend.shadow test.jsonl
"""
import json
import sys

from .config import settings
from .llm import call
from .operator import handle

AGREE = """Do these two support answers say substantially the same thing?
Respond ONLY "yes" or "no"."""


def run(jsonl_path: str) -> None:
    rows = [json.loads(line) for line in open(jsonl_path, encoding="utf-8") if line.strip()]
    auto = agree = 0

    for r in rows:
        res = handle(r["question"], live=False)
        if res["route"] == "auto_resolve":
            auto += 1
            out = call(
                settings.tier1_model,
                AGREE,
                f"A:\n{res['answer']}\n\nB:\n{r.get('answer', '')}",
                max_tokens=5,
            )
            if "yes" in out["text"].lower():
                agree += 1

    print(f"would auto-resolve: {auto}/{len(rows)}")
    print(f"agreement with humans: {agree}/{max(auto, 1)}")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "test.jsonl")
