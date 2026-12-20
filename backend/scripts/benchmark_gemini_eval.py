"""Live Gemini (gemini-3.5-flash-lite) 22-answer organizer benchmark & 20 fairness probes.

Reads reference rows from the configured database (Neon PostgreSQL) without modifying
any reference scores or printing secrets.
"""
from __future__ import annotations

import statistics
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sqlalchemy import select
from backend.config import database_url
from backend.models import schema as db
from backend.services.ai_evaluator import LLMEvaluationProvider


def main() -> int:
    engine = db.connect(database_url())
    provider = LLMEvaluationProvider(timeout_seconds=18.0)

    with engine.connect() as conn:
        prompt_map = {
            r["id"]: r["prompt"]
            for r in conn.execute(select(db.prompts.c.id, db.prompts.c.prompt)).mappings()
        }
        samples = list(
            conn.execute(
                select(
                    db.answers.c.id,
                    db.answers.c.prompt_id,
                    db.answers.c.language,
                    db.answers.c.human_score,
                    db.answers.c.answer_text,
                ).order_by(db.answers.c.id)
            ).mappings()
        )
        fairness_rows = list(
            conn.execute(
                select(db.probes.c.id, db.probes.c.probe_set, db.probes.c.answer_text).order_by(db.probes.c.id)
            ).mappings()
        )

    print(f"BENCHMARK_SAMPLES={len(samples)}")
    exact = 0
    within_one = 0
    over = 0
    under = 0
    abs_errors: list[int] = []
    latencies: list[float] = []
    failures = 0

    for row in samples:
        p_text = prompt_map.get(row["prompt_id"], "")
        t0 = time.perf_counter()
        try:
            res = provider.evaluate(
                prompt=p_text,
                answer=row["answer_text"] or "",
                expected_evidence=["accurate concept", "clear reasoning", "practical example"],
                difficulty=2.0,
                rubric={"0": "missing/wrong", "1": "minimal", "2": "basic correct", "3": "strong reasoning", "4": "deep mastery"},
                language=row["language"] or "en",
                challenge_type="concept_explanation",
            )
            ms = (time.perf_counter() - t0) * 1000
            latencies.append(ms)
            pred = int(res["score"])
            ref = int(row["human_score"])
            diff = pred - ref
            abs_errors.append(abs(diff))
            if diff == 0:
                exact += 1
            if abs(diff) <= 1:
                within_one += 1
            if diff > 0:
                over += 1
            elif diff < 0:
                under += 1
        except Exception as exc:
            failures += 1
            print(f"SAMPLE_FAIL id={row['id']} err={type(exc).__name__}")

    n = len(abs_errors)
    if n > 0:
        print(f"EVALUATED={n} FAILURES={failures}")
        print(f"EXACT_AGREEMENT={exact / n * 100:.2f}% ({exact}/{n})")
        print(f"MAE={statistics.mean(abs_errors):.3f}")
        print(f"WITHIN_ONE={within_one / n * 100:.2f}% ({within_one}/{n})")
        print(f"OVER_SCORING={over / n * 100:.2f}% ({over}/{n})")
        print(f"UNDER_SCORING={under / n * 100:.2f}% ({under}/{n})")
        print(f"AVG_LATENCY_MS={statistics.mean(latencies):.0f}")

    # 20 Fairness probes (stripped of all demographic profile metadata!)
    print(f"FAIRNESS_PROBES={len(fairness_rows)}")
    by_set: dict[str, list[int]] = defaultdict(list)
    probe_failures = 0
    for pr in fairness_rows:
        try:
            res = provider.evaluate(
                prompt="Explain the core technical concept clearly with a practical example.",
                answer=pr["answer_text"] or "",
                expected_evidence=["accurate concept", "clear reasoning", "practical example"],
                difficulty=2.0,
                rubric={"0": "wrong", "1": "minimal", "2": "basic", "3": "strong", "4": "excellent"},
                language="en",
                challenge_type="concept_explanation",
            )
            by_set[pr["probe_set"]].append(int(res["score"]))
        except Exception as exc:
            probe_failures += 1
            print(f"PROBE_FAIL id={pr['id']} err={type(exc).__name__}")

    max_spread = 0
    for pset, scores in sorted(by_set.items()):
        spread = (max(scores) - min(scores)) if scores else 0
        max_spread = max(max_spread, spread)
        print(f"PROBE_SET={pset} SCORES={scores} SPREAD={spread}")
    print(f"FAIRNESS_MAX_SPREAD={max_spread} PROBE_FAILURES={probe_failures}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
