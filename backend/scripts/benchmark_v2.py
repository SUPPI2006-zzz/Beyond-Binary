"""Measure real in-process execution benchmarks for Beyond Binary 2.0 DSA & services."""
from __future__ import annotations

import statistics
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.algorithms.proof_freshness import prioritize_freshness_queue
from backend.algorithms.proof_graph import build_proof_graph
from backend.algorithms.readiness_simulator import simulate_career_readiness
from backend.app import create_app
from backend.scripts.seed import seed
from backend.scripts.seed_recruitment import seed_recruitment
from backend.scripts.seed_v2 import seed_v2_demo
from backend.services.crypto_keys import load_or_init_issuer_key
from backend.services.games_engine import evaluate_game_submission, list_games_for_learner
from backend.services.portable_bundle import build_portable_proof_bundle, verify_portable_bundle
from backend.services.rag_retrieval import retrieve_chunks


def _bench(label: str, fn, iterations: int = 20) -> dict[str, float | str]:
    times_ms: list[float] = []
    for _ in range(iterations):
        t0 = time.perf_counter()
        fn()
        times_ms.append((time.perf_counter() - t0) * 1000.0)
    times_ms.sort()
    p95_idx = min(len(times_ms) - 1, int(round(0.95 * (len(times_ms) - 1))))
    return {
        "operation": label,
        "iterations": iterations,
        "median_ms": round(statistics.median(times_ms), 3),
        "p95_ms": round(times_ms[p95_idx], 3),
        "min_ms": round(times_ms[0], 3),
        "max_ms": round(times_ms[-1], 3),
    }


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        db_path = Path(td) / "bench.sqlite"
        app = create_app(f"sqlite:///{db_path}")
        engine = app.extensions["database"]
        seed(engine)
        seed_recruitment(engine)
        seed_v2_demo(engine)
        signing_key = load_or_init_issuer_key()
        trusted_keys = {signing_key.key_id: signing_key.public_key_pem}

        with engine.connect() as conn:
            results = [
                _bench("build_proof_graph (DAG + DFS + Topo + Freshness)", lambda: build_proof_graph(conn, learner_id="L050", target_role_id="J01")),
                _bench("simulate_career_readiness (8 roles + Greedy Scheduler)", lambda: simulate_career_readiness(conn, learner_id="L050", hypothetical_skill_levels={"S01": 3, "S05": 3}, target_role_id="J01", weekly_hours=8)),
                _bench("prioritize_freshness_queue (Min-Heap)", lambda: prioritize_freshness_queue({"S01": {"estimated_level": 2}, "S05": {"estimated_level": 1}})),
                _bench("retrieve_chunks (TF-IDF Lexical RAG Top-5)", lambda: retrieve_chunks(conn, query="Python SQL Proof Graph Evidence Receipt", top_k=5)),
                _bench("build_and_verify_portable_bundle (SHA-256 + Ed25519)", lambda: verify_portable_bundle(conn, build_portable_proof_bundle(conn, learner_id="L050", trusted_keys=trusted_keys), trusted_keys=trusted_keys)),
                _bench("games_engine (Min-Heap Prioritization + Static Eval)", lambda: (list_games_for_learner({"S07", "S05"}), evaluate_game_submission("GAME-LOGIC-CIRCUIT", round_id="R1", answer="1"))),
            ]
        engine.dispose()

        for row in results:
            print(f"{row['operation']}: median={row['median_ms']}ms p95={row['p95_ms']}ms (n={row['iterations']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
