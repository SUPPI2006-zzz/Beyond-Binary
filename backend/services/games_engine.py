"""Original Educational Games Engine: 6 interactive domain games with deterministic scoring & strict evidence isolation."""
from __future__ import annotations

import hashlib
import heapq
from typing import Any

from backend.algorithms.coding_analyzer import analyze_coding_submission

EDUCATIONAL_GAMES: tuple[dict[str, Any], ...] = (
    {
        "game_id": "GAME-BUG-HUNTER",
        "title": "Bug Hunt Code Detective",
        "skill_id": "S07",
        "category": "Debugging",
        "difficulty": "intermediate",
        "estimated_minutes": 8,
        "execution_mode": "static_ast_analysis",
        "host_code_executed": False,
        "description": "Identify and repair subtle off-by-one, mutable default, or null-boundary bugs in Python snippets.",
        "rounds": [
            {
                "round_id": "R1",
                "prompt": "Fix the bug in `def append_item(val, items=[]): items.append(val); return items` so calls do not share state.",
                "hint": "Replace the mutable default `[]` with `None` and initialize `if items is None: items = []`.",
                "starter_code": "def append_item(val, items=[]):\n    items.append(val)\n    return items\n",
                "required_tokens": ["items=None", "if items is None"],
                "forbidden_tokens": ["items=[]"],
            },
            {
                "round_id": "R2",
                "prompt": "Fix `def avg_positive(nums): return sum(n for n in nums if n > 0) / len(nums)` so empty or all-negative inputs never raise ZeroDivisionError.",
                "hint": "Filter positive values into a list first and return `0` when empty.",
                "starter_code": "def avg_positive(nums):\n    return sum(n for n in nums if n > 0) / len(nums)\n",
                "required_tokens": ["if not", "return 0"],
                "forbidden_tokens": [],
            },
        ],
    },
    {
        "game_id": "GAME-SQL-SPRINT",
        "title": "SQL Query Builder Sprint",
        "skill_id": "S05",
        "category": "Data & SQL",
        "difficulty": "intermediate",
        "estimated_minutes": 8,
        "execution_mode": "static_sql_validation",
        "host_code_executed": False,
        "description": "Construct safe, parameterized SQL aggregations without `SELECT *` or SQL injection patterns.",
        "rounds": [
            {
                "round_id": "R1",
                "prompt": "Write a parameterized query counting active learners per `skill_id` with `estimated_level >= :min_lvl` and `HAVING COUNT(*) >= 3`.",
                "hint": "Include explicit columns, `WHERE estimated_level >= :min_lvl`, `GROUP BY skill_id`, and `HAVING COUNT(*) >= 3`.",
                "starter_code": "SELECT skill_id, COUNT(*) AS cnt\nFROM learner_skill_profiles\nWHERE estimated_level >= :min_lvl\nGROUP BY skill_id\nHAVING COUNT(*) >= 3;\n",
                "required_tokens": ["select", "group by", "having", ":min_lvl"],
                "forbidden_tokens": ["select *"],
            },
        ],
    },
    {
        "game_id": "GAME-LOGIC-CIRCUIT",
        "title": "Logic Gate & Binary Puzzle",
        "skill_id": "S01",
        "category": "Computer Fundamentals",
        "difficulty": "beginner",
        "estimated_minutes": 6,
        "execution_mode": "deterministic_simulation",
        "host_code_executed": False,
        "description": "Solve combinational logic gates (AND/OR/XOR/NAND) and binary bitwise masks.",
        "rounds": [
            {
                "round_id": "R1",
                "prompt": "Given A=1, B=0, C=1: compute `(A XOR B) AND (B OR C)`.",
                "hint": "1 XOR 0 = 1, and 0 OR 1 = 1.",
                "options": ["0", "1", "Undefined", "2"],
                "expected_answer": "1",
            },
            {
                "round_id": "R2",
                "prompt": "What is `0b1010 & 0b1100` in binary (4-bit)?",
                "hint": "Bitwise AND keeps only positions where both bits are 1.",
                "options": ["1000", "1110", "0010", "0110"],
                "expected_answer": "1000",
            },
        ],
    },
    {
        "game_id": "GAME-DSA-RACE",
        "title": "DSA Complexity & Structure Matcher",
        "skill_id": "S06",
        "category": "Algorithms",
        "difficulty": "intermediate",
        "estimated_minutes": 7,
        "execution_mode": "deterministic_simulation",
        "host_code_executed": False,
        "description": "Pick the optimal data structure or graph algorithm for real-world latency constraints.",
        "rounds": [
            {
                "round_id": "R1",
                "prompt": "Which structure supports O(log n) pop of the highest-urgency stale skill in Proof Freshness?",
                "hint": "Complete binary tree maintaining min/max order at the root.",
                "options": ["Min-Heap Priority Queue", "Unsorted Linked List", "Stack", "Bubble Sort Array"],
                "expected_answer": "Min-Heap Priority Queue",
            },
            {
                "round_id": "R2",
                "prompt": "Which algorithm orders prerequisite skills while detecting cycles in a directed graph in O(V + E)?",
                "hint": "Tracks in-degrees or 3-color DFS states.",
                "options": ["Kahn Topological Sort / 3-Color DFS", "Linear Scan", "Binary Search", "Sliding Window"],
                "expected_answer": "Kahn Topological Sort / 3-Color DFS",
            },
        ],
    },
    {
        "game_id": "GAME-CYBER-DEFENSE",
        "title": "Cyber Defense Triage Game",
        "skill_id": "S10",
        "category": "Cybersecurity",
        "difficulty": "advanced",
        "estimated_minutes": 10,
        "execution_mode": "deterministic_simulation",
        "host_code_executed": False,
        "description": "Triage sanitized security logs to block SSRF, brute-force, and XSS payloads safely.",
        "rounds": [
            {
                "round_id": "R1",
                "prompt": "A portfolio verifier receives `http://169.254.169.254/latest/meta-data/`. Which attack vector is this and what blocks it?",
                "hint": "Cloud instance metadata probing is Server-Side Request Forgery.",
                "options": [
                    "SSRF — block private/link-local CIDRs before HTTP egress",
                    "CSS Overflow — increase max-width",
                    "Cache Miss — add CDN header",
                    "Off-by-one Loop — adjust index",
                ],
                "expected_answer": "SSRF — block private/link-local CIDRs before HTTP egress",
            },
        ],
    },
    {
        "game_id": "GAME-ARCH-TRADEOFF",
        "title": "Architecture Tradeoff Studio",
        "skill_id": "S08",
        "category": "System Design",
        "difficulty": "advanced",
        "estimated_minutes": 10,
        "execution_mode": "deterministic_simulation",
        "host_code_executed": False,
        "description": "Balance read latency, write amplification, idempotency, and graceful degradation.",
        "rounds": [
            {
                "round_id": "R1",
                "prompt": "Offline mobile submissions replay on reconnect. Which property prevents duplicate assessment submissions?",
                "hint": "Repeated identical requests produce the same server state.",
                "options": [
                    "Idempotency key deduplication on server",
                    "Disabling HTTPS TLS",
                    "Removing primary keys",
                    "Client-only localStorage counter",
                ],
                "expected_answer": "Idempotency key deduplication on server",
            },
        ],
    },
)

GAMES_BY_ID: dict[str, dict[str, Any]] = {g["game_id"]: g for g in EDUCATIONAL_GAMES}


def list_games_for_learner(skill_gaps: set[str] | None = None) -> list[dict[str, Any]]:
    """Return educational games prioritized via Min-Heap against learner's current skill gaps."""
    gaps = skill_gaps or set()
    heap: list[tuple[int, str, dict[str, Any]]] = []
    for g in EDUCATIONAL_GAMES:
        pri = 0 if g["skill_id"] in gaps else 1
        public_rounds = [
            {
                "round_id": r["round_id"],
                "prompt": r["prompt"],
                "hint": r["hint"],
                "starter_code": r.get("starter_code"),
                "options": r.get("options"),
            }
            for r in g["rounds"]
        ]
        item = {
            "game_id": g["game_id"],
            "title": g["title"],
            "skill_id": g["skill_id"],
            "category": g["category"],
            "difficulty": g["difficulty"],
            "estimated_minutes": g["estimated_minutes"],
            "execution_mode": g["execution_mode"],
            "host_code_executed": False,
            "description": g["description"],
            "recommended_for_gap": g["skill_id"] in gaps,
            "rounds": public_rounds,
        }
        heapq.heappush(heap, (pri, g["game_id"], item))
    out: list[dict[str, Any]] = []
    while heap:
        _, _, it = heapq.heappop(heap)
        out.append(it)
    return out


def evaluate_game_submission(game_id: str, *, round_id: str, answer: str) -> dict[str, Any]:
    """Deterministically score a game round without executing host code or modifying verified skills."""
    game = GAMES_BY_ID.get(game_id)
    if game is None:
        raise KeyError("Game not found.")
    rnd = next((r for r in game["rounds"] if r["round_id"] == round_id), None)
    if rnd is None:
        raise KeyError("Game round not found.")

    ans = (answer or "").strip()
    if not ans:
        return {"passed": False, "score": 0.0, "xp_awarded": 0, "feedback": "Provide an answer before submitting.", "execution_mode": game["execution_mode"], "host_code_executed": False}

    if "expected_answer" in rnd:
        passed = ans.lower() == rnd["expected_answer"].lower()
        score = 100.0 if passed else 20.0
        fb = "Correct! " + rnd["hint"] if passed else f"Not quite. Hint: {rnd['hint']}"
    else:
        lang = "sql" if game["execution_mode"] == "static_sql_validation" else "python"
        static = analyze_coding_submission(code=ans, language=lang)
        low = ans.lower()
        req_ok = all(tok.lower() in low for tok in rnd.get("required_tokens", []))
        forb_bad = any(tok.lower() in low for tok in rnd.get("forbidden_tokens", []))
        passed = bool(static.get("syntax_valid")) and req_ok and not forb_bad
        score = 100.0 if passed else (55.0 if static.get("syntax_valid") else 20.0)
        fb = "Clean static solution!" if passed else f"Needs refinement. Hint: {rnd['hint']}"

    digest = hashlib.sha256(f"{game_id}:{round_id}:{ans}".encode("utf-8")).hexdigest()[:12]
    return {
        "game_id": game_id,
        "round_id": round_id,
        "passed": passed,
        "score": score,
        "xp_awarded": 25 if passed else 5,
        "feedback": fb,
        "submission_digest": digest,
        "execution_mode": game["execution_mode"],
        "host_code_executed": False,
        "evidence_isolation_notice": "Educational games award formative practice XP only and NEVER alter verified skill levels or Skill Passport credentials.",
    }
