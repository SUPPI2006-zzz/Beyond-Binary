"""Original bilingual (English & Kannada) practical challenges across 5 assessment formats."""
from __future__ import annotations

from typing import Any

PRACTICAL_CHALLENGES: tuple[dict[str, Any], ...] = (
    # S01: Python (beginner, intermediate, advanced)
    {
        "id": "C001",
        "skill_id": "S01",
        "challenge_type": "code_understanding",
        "difficulty": -1.2,
        "difficulty_tier": "beginner",
        "prompt_en": (
            "Read this Python snippet:\n"
            "```python\n"
            "def total_even(nums):\n"
            "    total = 0\n"
            "    for n in nums:\n"
            "        if n % 2 == 0:\n"
            "            total += n\n"
            "    return total\n"
            "```\n"
            "Explain what this function returns for `[1, 2, 3, 4, 6]` and what happens if `nums` is empty `[]`."
        ),
        "prompt_kn": (
            "ಈ ಪೈಥಾನ್ ಕೋಡ್ ಓದಿ:\n"
            "```python\n"
            "def total_even(nums):\n"
            "    total = 0\n"
            "    for n in nums:\n"
            "        if n % 2 == 0:\n"
            "            total += n\n"
            "    return total\n"
            "```\n"
            "`[1, 2, 3, 4, 6]` ಗೆ ಈ ಫಂಕ್ಷನ್ ಏನನ್ನು ಹಿಂತಿರುಗಿಸುತ್ತದೆ ಮತ್ತು `nums` ಖಾಲಿ `[]` ಆಗಿದ್ದರೆ ಏನಾಗುತ್ತದೆ ಎಂಬುದನ್ನು ವಿವರಿಸಿ."
        ),
        "expected_evidence": ["12", "even", "0", "empty", "loop", "modulo"],
        "rubric": {
            "0": "No meaningful attempt.",
            "1": "Guesses output without explaining even-number filtering or empty list behavior.",
            "2": "Identifies 12 or empty-list 0, but misses reasoning.",
            "3": "Correctly explains 12 (2+4+6) and returns 0 for empty list with clear step-by-step trace.",
            "4": "Gives exact trace, empty-list behavior, and notes edge cases (e.g. non-integer inputs or negative even numbers).",
        },
        "estimated_minutes": 4,
        "follow_up_ids": ["C002"],
    },
    {
        "id": "C002",
        "skill_id": "S01",
        "challenge_type": "debugging",
        "difficulty": 0.2,
        "difficulty_tier": "intermediate",
        "prompt_en": (
            "Debug this Python function intended to count word frequency:\n"
            "```python\n"
            "def word_counts(words, cache={}):\n"
            "    for w in words:\n"
            "        cache[w] = cache.get(w, 0) + 1\n"
            "    return cache\n"
            "```\n"
            "1. Identify the bug.\n2. Explain why it happens across multiple calls.\n3. Provide the corrected code and an edge case."
        ),
        "prompt_kn": (
            "ಪದಗಳ ಸಂಖ್ಯೆಯನ್ನು ಎಣಿಸುವ ಈ ಪೈಥಾನ್ ಫಂಕ್ಷನ್‌ನಲ್ಲಿರುವ ದೋಷವನ್ನು ಪತ್ತೆಹಚ್ಚಿ:\n"
            "```python\n"
            "def word_counts(words, cache={}):\n"
            "    for w in words:\n"
            "        cache[w] = cache.get(w, 0) + 1\n"
            "    return cache\n"
            "```\n"
            "1. ದೋಷವನ್ನು ಗುರುತಿಸಿ.\n2. ಹಲವು ಬಾರಿ ಕರೆ ಮಾಡಿದಾಗ ಇದು ಏಕೆ ಸಂಭವಿಸುತ್ತದೆ ಎಂದು ವಿವರಿಸಿ.\n3. ಸರಿಪಡಿಸಿದ ಕೋಡ್ ಮತ್ತು ಒಂದು ಎಡ್ಜ್ ಕೇಸ್ ನೀಡಿ."
        ),
        "expected_evidence": ["mutable default", "cache=None", "shared", "dict", "none", "edge case"],
        "rubric": {
            "0": "No meaningful attempt.",
            "1": "Vague guess without identifying mutable default argument.",
            "2": "Identifies `cache={}` issue or proposes `cache=None` partially.",
            "3": "Explains mutable default dict shared across calls and fixes using `cache=None`.",
            "4": "Explains Python default-argument evaluation at definition time, gives clean fix, and cites edge cases (empty list, case sensitivity).",
        },
        "estimated_minutes": 6,
        "follow_up_ids": ["C003"],
    },
    {
        "id": "C003",
        "skill_id": "S01",
        "challenge_type": "mini_project_design",
        "difficulty": 1.6,
        "difficulty_tier": "advanced",
        "prompt_en": (
            "Design a lightweight Python CLI or service to process 100,000 CSV attendance rows on a low-RAM device. "
            "Describe how you would stream rows, handle malformed lines, avoid memory spikes, and test it."
        ),
        "prompt_kn": (
            "ಕಡಿಮೆ RAM ಇರುವ ಸಾಧನದಲ್ಲಿ 100,000 CSV ಹಾಜರಾತಿ ಸಾಲುಗಳನ್ನು ಸಂಸ್ಕರಿಸುವ ಪೈಥಾನ್ ಸೇವೆಯನ್ನು ವಿನ್ಯಾಸಗೊಳಿಸಿ. "
            "ಸಾಲುಗಳನ್ನು ಸ್ಟ್ರೀಮ್ ಮಾಡುವುದು, ತಪ್ಪು ಸಾಲುಗಳನ್ನು ನಿರ್ವಹಿಸುವುದು, ಮೆಮೊರಿ ಉಳಿಸುವುದು ಮತ್ತು ಪರೀಕ್ಷಿಸುವ ವಿಧಾನವನ್ನು ವಿವರಿಸಿ."
        ),
        "expected_evidence": ["generator", "stream", "chunk", "csv", "try", "except", "memory", "test"],
        "rubric": {
            "0": "No meaningful attempt.",
            "1": "Suggests loading entire file into a list without memory consideration.",
            "2": "Mentions reading line-by-line or basic error handling.",
            "3": "Uses generators/streaming, handles malformed rows with logging, and outlines unit tests.",
            "4": "Covers O(1) memory streaming, batched DB writes, malformed row isolation, and edge-case tests.",
        },
        "estimated_minutes": 8,
        "follow_up_ids": [],
    },
    # S05: SQL (beginner, intermediate, advanced)
    {
        "id": "C004",
        "skill_id": "S05",
        "challenge_type": "concept_explanation",
        "difficulty": -1.1,
        "difficulty_tier": "beginner",
        "prompt_en": "Explain what a SQL primary key and foreign key are using a simple example of Students and Courses.",
        "prompt_kn": "ವಿದ್ಯಾರ್ಥಿಗಳು ಮತ್ತು ಕೋರ್ಸ್‌ಗಳ ಸರಳ ಉದಾಹರಣೆಯೊಂದಿಗೆ SQL ಪ್ರೈಮರಿ ಕೀ ಮತ್ತು ಫಾರಿನ್ ಕೀ ಎಂದರೇನು ಎಂಬುದನ್ನು ವಿವರಿಸಿ.",
        "expected_evidence": ["unique", "primary key", "foreign key", "reference", "table", "student"],
        "rubric": {
            "0": "No meaningful attempt.",
            "1": "Mentions keys vaguely without explaining uniqueness or table linking.",
            "2": "Correctly defines one key or gives partial example.",
            "3": "Clearly explains unique row identity and cross-table reference with Students/Courses.",
            "4": "Explains uniqueness, referential integrity, and what happens on invalid inserts/deletes.",
        },
        "estimated_minutes": 4,
        "follow_up_ids": ["C005"],
    },
    {
        "id": "C005",
        "skill_id": "S05",
        "challenge_type": "debugging",
        "difficulty": 0.3,
        "difficulty_tier": "intermediate",
        "prompt_en": (
            "A query to find departments with more than 5 employees fails:\n"
            "```sql\n"
            "SELECT dept_id, COUNT(*) FROM employees WHERE COUNT(*) > 5 GROUP BY dept_id;\n"
            "```\n"
            "Identify the error, explain why SQL rejects it, and write the corrected query."
        ),
        "prompt_kn": (
            "5 ಕ್ಕಿಂತ ಹೆಚ್ಚು ಉದ್ಯೋಗಿಗಳಿರುವ ವಿಭಾಗಗಳನ್ನು ಹುಡುಕುವ ಈ SQL ಕ್ವೆರಿ ವಿಫಲವಾಗಿದೆ:\n"
            "```sql\n"
            "SELECT dept_id, COUNT(*) FROM employees WHERE COUNT(*) > 5 GROUP BY dept_id;\n"
            "```\n"
            "ದೋಷವನ್ನು ಗುರುತಿಸಿ, ಕಾರಣವನ್ನು ವಿವರಿಸಿ ಮತ್ತು ಸರಿಪಡಿಸಿದ ಕ್ವೆರಿ ಬರೆಯಿರಿ."
        ),
        "expected_evidence": ["having", "where", "group by", "aggregate", "count"],
        "rubric": {
            "0": "No meaningful attempt.",
            "1": "Says syntax is wrong without mentioning HAVING.",
            "2": "Replaces WHERE with HAVING without explaining why.",
            "3": "Explains WHERE filters rows before GROUP BY while HAVING filters grouped aggregates, and gives valid SQL.",
            "4": "Explains SQL execution order (WHERE -> GROUP BY -> HAVING) and notes NULL/empty group edge cases.",
        },
        "estimated_minutes": 5,
        "follow_up_ids": ["C006"],
    },
    {
        "id": "C006",
        "skill_id": "S05",
        "challenge_type": "case_based",
        "difficulty": 1.5,
        "difficulty_tier": "advanced",
        "prompt_en": (
            "An orders table has 2 million rows. A dashboard query filtering by `customer_id` and `created_at` takes 9 seconds. "
            "Propose an indexing strategy, explain trade-offs on INSERT/UPDATE speed, and mention how you would verify improvement."
        ),
        "prompt_kn": (
            "orders ಟೇಬಲ್‌ನಲ್ಲಿ 2 ಮಿಲಿಯನ್ ಸಾಲುಗಳಿವೆ. `customer_id` ಮತ್ತು `created_at` ಫಿಲ್ಟರ್ ಕ್ವೆರಿಗೆ 9 ಸೆಕೆಂಡ್ ತೆಗೆದುಕೊಳ್ಳುತ್ತಿದೆ. "
            "ಇಂಡೆಕ್ಸಿಂಗ್ ತಂತ್ರ, INSERT/UPDATE ವೇಗದ ಮೇಲಿನ ಪರಿಣಾಮ ಮತ್ತು ಪರಿಶೀಲಿಸುವ ವಿಧಾನವನ್ನು ವಿವರಿಸಿ."
        ),
        "expected_evidence": ["composite index", "index", "explain", "write", "insert", "trade-off", "selectivity"],
        "rubric": {
            "0": "No meaningful attempt.",
            "1": "Only says 'add an index' with no column order or trade-off.",
            "2": "Suggests indexing customer_id/created_at but omits write trade-offs or verification.",
            "3": "Proposes composite index `(customer_id, created_at)`, notes write overhead, and uses EXPLAIN.",
            "4": "Covers composite column ordering, write amplification trade-offs, and EXPLAIN ANALYZE verification.",
        },
        "estimated_minutes": 7,
        "follow_up_ids": [],
    },
    # S04: Git and version control
    {
        "id": "C007",
        "skill_id": "S04",
        "challenge_type": "concept_explanation",
        "difficulty": -1.0,
        "difficulty_tier": "beginner",
        "prompt_en": "Explain the difference between `git commit` and `git push`, and why teams use branches instead of committing directly to `main`.",
        "prompt_kn": "`git commit` ಮತ್ತು `git push` ನಡುವಿನ ವ್ಯತ್ಯಾಸವೇನು ಮತ್ತು ತಂಡಗಳು ನೇರವಾಗಿ `main` ಗೆ ಕಮಿಟ್ ಮಾಡುವ ಬದಲು ಬ್ರಾಂಚ್‌ಗಳನ್ನು ಏಕೆ ಬಳಸುತ್ತವೆ?",
        "expected_evidence": ["local", "remote", "branch", "main", "merge", "review", "history"],
        "rubric": {
            "0": "No meaningful attempt.",
            "1": "Vague statement that both save code.",
            "2": "Distinguishes commit vs push or explains branches.",
            "3": "Clearly explains local snapshot vs remote upload and branch isolation for safe review.",
            "4": "Covers local vs remote, conflict reduction, PR review, and rollback safety.",
        },
        "estimated_minutes": 4,
        "follow_up_ids": ["C008"],
    },
    {
        "id": "C008",
        "skill_id": "S04",
        "challenge_type": "case_based",
        "difficulty": 0.4,
        "difficulty_tier": "intermediate",
        "prompt_en": "Two developers edited the same function on different branches and Git reports a merge conflict. Describe your step-by-step process to resolve it safely.",
        "prompt_kn": "ಇಬ್ಬರು ಡೆವಲಪರ್‌ಗಳು ಒಂದೇ ಫಂಕ್ಷನ್ ಅನ್ನು ಬೇರೆ ಬ್ರಾಂಚ್‌ಗಳಲ್ಲಿ ಬದಲಾಯಿಸಿದ್ದರಿಂದ merge conflict ಬಂದಿದೆ. ಅದನ್ನು ಸುರಕ್ಷಿತವಾಗಿ ಪರಿಹರಿಸುವ ಹಂತಗಳನ್ನು ವಿವರಿಸಿ.",
        "expected_evidence": ["conflict", "markers", "diff", "test", "commit", "pull", "merge"],
        "rubric": {
            "0": "No meaningful attempt.",
            "1": "Says 'delete conflict markers' without checking logic.",
            "2": "Mentions inspecting conflict markers and committing.",
            "3": "Inspects both changes, resolves markers, runs tests, and commits merge.",
            "4": "Includes communication with teammate, careful diff review, re-running test suite, and avoiding force-push.",
        },
        "estimated_minutes": 5,
        "follow_up_ids": [],
    },
    # S06: Data structures
    {
        "id": "C009",
        "skill_id": "S06",
        "challenge_type": "concept_explanation",
        "difficulty": -0.8,
        "difficulty_tier": "beginner",
        "prompt_en": "When would you choose a hash map (dictionary) instead of a list to look up learner records by ID? Explain with time complexity.",
        "prompt_kn": "ID ಮೂಲಕ ವಿದ್ಯಾರ್ಥಿ ದಾಖಲೆಗಳನ್ನು ಹುಡುಕಲು ಲಿಸ್ಟ್ ಬದಲು ಹ್ಯಾಶ್ ಮ್ಯಾಪ್ (ಡಿಕ್ಷನರಿ) ಅನ್ನು ಯಾವಾಗ ಆಯ್ಕೆ ಮಾಡುತ್ತೀರಿ? ಸಮಯದ ಸಂಕೀರ್ಣತೆಯೊಂದಿಗೆ ವಿವರಿಸಿ.",
        "expected_evidence": ["o(1)", "o(n)", "key", "hash", "lookup", "fast"],
        "rubric": {
            "0": "No meaningful attempt.",
            "1": "Says dictionary is faster without explaining why.",
            "2": "Mentions key-value lookup without complexity comparison.",
            "3": "Compares O(1) average hash lookup vs O(n) linear list scan.",
            "4": "Explains O(1) vs O(n), hash collisions/memory trade-off, and when list ordering matters.",
        },
        "estimated_minutes": 4,
        "follow_up_ids": ["C010"],
    },
    {
        "id": "C010",
        "skill_id": "S06",
        "challenge_type": "code_understanding",
        "difficulty": 0.9,
        "difficulty_tier": "intermediate",
        "prompt_en": (
            "Explain how binary search finds a target in a sorted array of 1,000 items. "
            "Why must the array be sorted, and roughly how many comparisons does it take in the worst case?"
        ),
        "prompt_kn": (
            "1,000 ಅಂಶಗಳಿರುವ ಕ್ರಮಬದ್ಧ (sorted) ಪಟ್ಟಿಯಲ್ಲಿ binary search ಹೇಗೆ ಹುಡುಕುತ್ತದೆ? "
            "ಪಟ್ಟಿ ಏಕೆ sorted ಆಗಿರಬೇಕು ಮತ್ತು ಗರಿಷ್ಠ ಎಷ್ಟು ಹೋಲಿಕೆಗಳು ಬೇಕಾಗುತ್ತವೆ?"
        ),
        "expected_evidence": ["sorted", "middle", "half", "log", "10", "o(log n)"],
        "rubric": {
            "0": "No meaningful attempt.",
            "1": "Says it searches faster without halving explanation.",
            "2": "Mentions splitting in half or sorted requirement.",
            "3": "Explains halving search space, sorted invariant, and ~10 comparisons (log2(1000)).",
            "4": "Explains O(log n), sorted precondition, ~10 comparisons, and off-by-one boundary safety.",
        },
        "estimated_minutes": 5,
        "follow_up_ids": [],
    },
    # S07: Debugging
    {
        "id": "C011",
        "skill_id": "S07",
        "challenge_type": "debugging",
        "difficulty": -0.6,
        "difficulty_tier": "beginner",
        "prompt_en": (
            "A script crashes with `KeyError: 'email'` on row 42 of a user import. "
            "How do you reproduce, fix, and prevent this crash for future rows?"
        ),
        "prompt_kn": (
            "ಬಳಕೆದಾರರ ಆಮದಿನ 42ನೇ ಸಾಲಿನಲ್ಲಿ `KeyError: 'email'` ದೋಷದಿಂದ ಸ್ಕ್ರಿಪ್ಟ್ ನಿಂತಿದೆ. "
            "ಇದನ್ನು ಹೇಗೆ ಸರಿಪಡಿಸುತ್ತೀರಿ ಮತ್ತು ಮುಂದೆ ತಡೆಯುತ್ತೀರಿ?"
        ),
        "expected_evidence": ["get", "missing", "validate", "default", "key", "test"],
        "rubric": {
            "0": "No meaningful attempt.",
            "1": "Says add email to row 42 manually.",
            "2": "Suggests `.get()` or `try/except` without validation.",
            "3": "Reproduces row 42, uses `.get()`/validation with clear error reporting, and adds a test.",
            "4": "Covers safe dict access, schema validation, logging bad rows without halting batch, and regression test.",
        },
        "estimated_minutes": 5,
        "follow_up_ids": ["C012"],
    },
    {
        "id": "C012",
        "skill_id": "S07",
        "challenge_type": "case_based",
        "difficulty": 0.7,
        "difficulty_tier": "intermediate",
        "prompt_en": "An API works on your laptop but returns 500 on staging after deployment. List your systematic debugging steps.",
        "prompt_kn": "ಒಂದು API ನಿಮ್ಮ ಲ್ಯಾಪ್‌ಟಾಪ್‌ನಲ್ಲಿ ಸರಿಯಾಗಿ ಕೆಲಸ ಮಾಡುತ್ತದೆ ಆದರೆ staging ನಲ್ಲಿ 500 ದೋಷ ನೀಡುತ್ತಿದೆ. ನಿಮ್ಮ ಕ್ರಮಬದ್ಧ ಡೀಬಗ್ಗಿಂಗ್ ಹಂತಗಳನ್ನು ಪಟ್ಟಿ ಮಾಡಿ.",
        "expected_evidence": ["logs", "env", "database", "reproduce", "config", "version"],
        "rubric": {
            "0": "No meaningful attempt.",
            "1": "Suggests restarting the server only.",
            "2": "Mentions checking logs or environment variables.",
            "3": "Checks server logs/stack trace, env vars/DB connection, dependency versions, and reproduces.",
            "4": "Systematic isolation: logs -> config/env diff -> DB migrations/permissions -> minimal reproduction -> regression test.",
        },
        "estimated_minutes": 6,
        "follow_up_ids": [],
    },
    # S08: APIs and JSON
    {
        "id": "C013",
        "skill_id": "S08",
        "challenge_type": "concept_explanation",
        "difficulty": -0.7,
        "difficulty_tier": "beginner",
        "prompt_en": "Explain the difference between HTTP status codes 200, 400, 404, and 500 when building a JSON REST API.",
        "prompt_kn": "JSON REST API ನಿರ್ಮಿಸುವಾಗ HTTP ಸ್ಟೇಟಸ್ ಕೋಡ್‌ಗಳಾದ 200, 400, 404 ಮತ್ತು 500 ನಡುವಿನ ವ್ಯತ್ಯಾಸವನ್ನು ವಿವರಿಸಿ.",
        "expected_evidence": ["200", "400", "404", "500", "success", "client", "not found", "server"],
        "rubric": {
            "0": "No meaningful attempt.",
            "1": "Knows 200 is good and others are errors.",
            "2": "Correctly defines 2 or 3 status codes.",
            "3": "Accurately distinguishes 200 OK, 400 Bad Request, 404 Not Found, 500 Internal Server Error.",
            "4": "Accurately defines all 4 with client-vs-server responsibility and JSON error payload examples.",
        },
        "estimated_minutes": 4,
        "follow_up_ids": ["C014"],
    },
    {
        "id": "C014",
        "skill_id": "S08",
        "challenge_type": "mini_project_design",
        "difficulty": 0.6,
        "difficulty_tier": "intermediate",
        "prompt_en": "Design a `POST /api/tasks` JSON endpoint: specify request validation, response envelope, error handling, and idempotency.",
        "prompt_kn": "`POST /api/tasks` JSON ಎಂಡ್‌ಪಾಯಿಂಟ್ ವಿನ್ಯಾಸಗೊಳಿಸಿ: ವಿನಂತಿ ಪರಿಶೀಲನೆ, ಪ್ರತಿಕ್ರಿಯೆ ವಿನ್ಯಾಸ, ದೋಷ ನಿರ್ವಹಣೆ ಮತ್ತು idempotency ವಿವರಿಸಿ.",
        "expected_evidence": ["201", "400", "json", "validation", "idempotency", "schema"],
        "rubric": {
            "0": "No meaningful attempt.",
            "1": "Only writes a URL without validation or status codes.",
            "2": "Includes JSON body and basic 200/400 handling.",
            "3": "Specifies field validation, 201 Created, structured JSON errors, and client idempotency key.",
            "4": "Full contract: schema validation, 201/400/409 codes, consistent error envelope, and idempotency key.",
        },
        "estimated_minutes": 6,
        "follow_up_ids": [],
    },
    # S09 & S30: Software testing & Test case design
    {
        "id": "C015",
        "skill_id": "S09",
        "challenge_type": "concept_explanation",
        "difficulty": -0.5,
        "difficulty_tier": "beginner",
        "prompt_en": "Why do we write automated unit tests instead of only testing manually in the browser? Give one concrete example.",
        "prompt_kn": "ಬ್ರೌಸರ್‌ನಲ್ಲಿ ಕೈಯಾರೆ ಪರೀಕ್ಷಿಸುವ ಬದಲು ಸ್ವಯಂಚಾಲಿತ unit tests ಏಕೆ ಬರೆಯುತ್ತೇವೆ? ಒಂದು ಉದಾಹರಣೆ ನೀಡಿ.",
        "expected_evidence": ["regression", "fast", "repeatable", "bug", "automated", "example"],
        "rubric": {
            "0": "No meaningful attempt.",
            "1": "Says automated tests save time.",
            "2": "Mentions repeatability or catching bugs.",
            "3": "Explains fast regression checks and repeatability with a concrete function example.",
            "4": "Explains regression safety, CI feedback speed, boundary testing, and concrete example.",
        },
        "estimated_minutes": 4,
        "follow_up_ids": ["C016"],
    },
    {
        "id": "C016",
        "skill_id": "S30",
        "challenge_type": "case_based",
        "difficulty": 0.4,
        "difficulty_tier": "intermediate",
        "prompt_en": "Design 4 test cases (valid, boundary, invalid, security/abuse) for a resume file upload endpoint limited to 5 MB PDF/DOCX.",
        "prompt_kn": "5 MB ಮಿತಿಯ PDF/DOCX ರೆಸ್ಯೂಮ್ ಅಪ್‌ಲೋಡ್ ಎಂಡ್‌ಪಾಯಿಂಟ್‌ಗಾಗಿ 4 ಟೆಸ್ಟ್ ಕೇಸ್‌ಗಳನ್ನು (ಸರಿಯಾದ, ಗಡಿ, ತಪ್ಪು, ಸುರಕ್ಷತೆ) ವಿನ್ಯಾಸಗೊಳಿಸಿ.",
        "expected_evidence": ["5 mb", "413", "415", "empty", "corrupted", "extension"],
        "rubric": {
            "0": "No meaningful attempt.",
            "1": "Lists only 'upload valid file'.",
            "2": "Covers 2 test cases (valid and oversized).",
            "3": "Covers valid PDF/DOCX, exact 5 MB boundary, wrong extension, and corrupted/empty file.",
            "4": "Covers all 4 categories with expected HTTP codes (201, 400, 413, 415) and filename sanitization.",
        },
        "estimated_minutes": 6,
        "follow_up_ids": [],
    },
    # S02 & S03 & S29: JavaScript, HTML/CSS, Frontend
    {
        "id": "C017",
        "skill_id": "S02",
        "challenge_type": "code_understanding",
        "difficulty": -0.4,
        "difficulty_tier": "beginner",
        "prompt_en": "In JavaScript, explain the difference between `===` and `==`, and why `const` is preferred over `var`.",
        "prompt_kn": "ಜಾವಾಸ್ಕ್ರಿಪ್ಟ್‌ನಲ್ಲಿ `===` ಮತ್ತು `==` ನಡುವಿನ ವ್ಯತ್ಯಾಸವೇನು ಮತ್ತು `var` ಗಿಂತ `const` ಅನ್ನು ಏಕೆ ಆದ್ಯತೆ ನೀಡಲಾಗುತ್ತದೆ?",
        "expected_evidence": ["type", "coercion", "strict", "scope", "reassign", "block"],
        "rubric": {
            "0": "No meaningful attempt.",
            "1": "Says `===` is stricter.",
            "2": "Explains `===` checks type or `const` prevents reassignment.",
            "3": "Explains strict equality vs type coercion and block scope / immutability of `const`.",
            "4": "Explains both with concrete examples (e.g. `'5' == 5`) and hoisting/scope bugs of `var`.",
        },
        "estimated_minutes": 4,
        "follow_up_ids": [],
    },
    {
        "id": "C018",
        "skill_id": "S03",
        "challenge_type": "case_based",
        "difficulty": -0.5,
        "difficulty_tier": "beginner",
        "prompt_en": "A webpage looks fine on desktop but overflows horizontally on a 360px phone screen. What CSS fixes would you apply?",
        "prompt_kn": "ಒಂದು ವೆಬ್‌ಪೇಜ್ ಡೆಸ್ಕ್‌ಟಾಪ್‌ನಲ್ಲಿ ಸರಿಯಾಗಿದೆ ಆದರೆ 360px ಫೋನ್ ಪರದೆಯಲ್ಲಿ ಅಡ್ಡಲಾಗಿ ಹೊರಹೋಗುತ್ತಿದೆ. ಯಾವ CSS ಪರಿಹಾರಗಳನ್ನು ಅನ್ವಯಿಸುತ್ತೀರಿ?",
        "expected_evidence": ["viewport", "flex", "media", "max-width", "responsive", "overflow"],
        "rubric": {
            "0": "No meaningful attempt.",
            "1": "Says make font smaller.",
            "2": "Mentions media queries or flexbox.",
            "3": "Uses responsive units (`max-width: 100%`), flex/grid wrap, and mobile-first media queries.",
            "4": "Covers viewport meta tag, fluid widths, flex-wrap/grid, and testing at 360px.",
        },
        "estimated_minutes": 4,
        "follow_up_ids": [],
    },
    # S10, S11, S12, S14: Data Analyst skills
    {
        "id": "C019",
        "skill_id": "S10",
        "challenge_type": "case_based",
        "difficulty": -0.6,
        "difficulty_tier": "beginner",
        "prompt_en": "You have 1,200 weekly sales rows in Excel with Region, Product, and Revenue. How do you summarize revenue by Region and find top products?",
        "prompt_kn": "ಎಕ್ಸೆಲ್‌ನಲ್ಲಿ ಪ್ರದೇಶ, ಉತ್ಪನ್ನ ಮತ್ತು ಆದಾಯದ 1,200 ಸಾಲುಗಳಿವೆ. ಪ್ರದೇಶವಾರು ಆದಾಯ ಮತ್ತು ಪ್ರಮುಖ ಉತ್ಪನ್ನಗಳನ್ನು ಹೇಗೆ ಸಾರಾಂಶ ಮಾಡುತ್ತೀರಿ?",
        "expected_evidence": ["pivot", "sumif", "sort", "filter", "region", "revenue"],
        "rubric": {
            "0": "No meaningful attempt.",
            "1": "Says add numbers manually.",
            "2": "Mentions SUM or filtering.",
            "3": "Uses Pivot Table (or SUMIFS) grouped by Region and sorted by Revenue.",
            "4": "Uses Pivot Table + validation checks (duplicates/blanks) and clear chart/summary for managers.",
        },
        "estimated_minutes": 4,
        "follow_up_ids": [],
    },
    {
        "id": "C020",
        "skill_id": "S11",
        "challenge_type": "concept_explanation",
        "difficulty": -0.3,
        "difficulty_tier": "beginner",
        "prompt_en": "When summarizing student marks or salaries, when is the median more reliable than the mean (average)? Give an example.",
        "prompt_kn": "ವಿದ್ಯಾರ್ಥಿಗಳ ಅಂಕಗಳು ಅಥವಾ ಸಂಬಳವನ್ನು ಸಾರಾಂಶ ಮಾಡುವಾಗ, ಸರಾಸರಿ (mean) ಗಿಂತ ಮಧ್ಯಮ (median) ಯಾವಾಗ ಹೆಚ್ಚು ವಿಶ್ವಾಸಾರ್ಹವಾಗಿರುತ್ತದೆ?",
        "expected_evidence": ["outlier", "skew", "median", "mean", "example", "extreme"],
        "rubric": {
            "0": "No meaningful attempt.",
            "1": "Confuses mean and median.",
            "2": "States median is the middle value.",
            "3": "Explains outliers/skew distort the mean while median resists extreme values, with example.",
            "4": "Gives numerical example showing mean shift vs stable median under skewed distribution.",
        },
        "estimated_minutes": 4,
        "follow_up_ids": [],
    },
    {
        "id": "C021",
        "skill_id": "S14",
        "challenge_type": "debugging",
        "difficulty": 0.4,
        "difficulty_tier": "intermediate",
        "prompt_en": "In Pandas, a sales DataFrame has missing `amount` values and string dates `'2026-01-05'`. How do you clean it before summing monthly sales?",
        "prompt_kn": "ಪಾಂಡಾಸ್ DataFrame ನಲ್ಲಿ ಕೆಲವು `amount` ಮೌಲ್ಯಗಳು ಖಾಲಿ ಇವೆ ಮತ್ತು ದಿನಾಂಕಗಳು ಸ್ಟ್ರಿಂಗ್ ರೂಪದಲ್ಲಿವೆ. ಮಾಸಿಕ ಮಾರಾಟವನ್ನು ಲೆಕ್ಕಹಾಕುವ ಮೊದಲು ಹೇಗೆ ಸ್ವಚ್ಛಗೊಳಿಸುತ್ತೀರಿ?",
        "expected_evidence": ["to_datetime", "fillna", "dropna", "groupby", "numeric", "dtype"],
        "rubric": {
            "0": "No meaningful attempt.",
            "1": "Says delete rows in Excel.",
            "2": "Mentions `fillna` or `to_datetime`.",
            "3": "Converts dates with `pd.to_datetime`, handles missing amounts explicitly, and groups by month.",
            "4": "Covers `to_datetime(errors='coerce')`, numeric coercion, missing-value policy, and `groupby` verification.",
        },
        "estimated_minutes": 5,
        "follow_up_ids": [],
    },
    # S20, S21, S23, S24: IT & Customer Support
    {
        "id": "C022",
        "skill_id": "S20",
        "challenge_type": "case_based",
        "difficulty": -0.4,
        "difficulty_tier": "beginner",
        "prompt_en": "An office user can open an internal IP `192.168.1.10` but cannot open `example.com`. What is the most likely cause and how do you test it?",
        "prompt_kn": "ಒಬ್ಬ ಬಳಕೆದಾರರು `192.168.1.10` IP ತೆರೆಯಬಲ್ಲರು ಆದರೆ `example.com` ತೆರೆಯಲು ಸಾಧ್ಯವಾಗುತ್ತಿಲ್ಲ. ಇದಕ್ಕೆ ಕಾರಣವೇನು ಮತ್ತು ಹೇಗೆ ಪರೀಕ್ಷಿಸುತ್ತೀರಿ?",
        "expected_evidence": ["dns", "nslookup", "dig", "gateway", "ip", "ping"],
        "rubric": {
            "0": "No meaningful attempt.",
            "1": "Says restart computer.",
            "2": "Mentions internet or DNS.",
            "3": "Identifies DNS resolution or external gateway issue and tests with `nslookup`/`ping`.",
            "4": "Separates local LAN vs DNS vs default gateway/firewall with `nslookup`, `ping`, and `traceroute`.",
        },
        "estimated_minutes": 4,
        "follow_up_ids": [],
    },
    {
        "id": "C023",
        "skill_id": "S23",
        "challenge_type": "case_based",
        "difficulty": 0.1,
        "difficulty_tier": "intermediate",
        "prompt_en": "A teammate's laptop is suddenly running very slowly during a video call. Walk through your troubleshooting steps from fastest check to deeper fix.",
        "prompt_kn": "ವೀಡಿಯೊ ಕರೆಯ ಸಮಯದಲ್ಲಿ ಸಹೋದ್ಯೋಗಿಯ ಲ್ಯಾಪ್‌ಟಾಪ್ ತುಂಬಾ ನಿಧಾನವಾಗಿದೆ. ವೇಗದ ಪರಿಶೀಲನೆಯಿಂದ ಆಳವಾದ ಪರಿಹಾರದವರೆಗೆ ನಿಮ್ಮ ಹಂತಗಳನ್ನು ವಿವರಿಸಿ.",
        "expected_evidence": ["cpu", "ram", "processes", "network", "disk", "restart"],
        "rubric": {
            "0": "No meaningful attempt.",
            "1": "Only says buy a new laptop.",
            "2": "Checks task manager or internet speed.",
            "3": "Checks CPU/RAM usage, background apps, network bandwidth, and thermal/disk space.",
            "4": "Structured triage: resource monitor -> network vs local bottleneck -> close heavy apps -> driver/storage check.",
        },
        "estimated_minutes": 5,
        "follow_up_ids": [],
    },
    {
        "id": "C024",
        "skill_id": "S24",
        "challenge_type": "case_based",
        "difficulty": -0.2,
        "difficulty_tier": "beginner",
        "prompt_en": "An angry customer emails that their payment was deducted twice. Write a calm, clear reply explaining your next steps without making false promises.",
        "prompt_kn": "ಒಬ್ಬ ಗ್ರಾಹಕರು ತಮ್ಮ ಹಣ ಎರಡು ಬಾರಿ ಕಡಿತಗೊಂಡಿದೆ ಎಂದು ಕೋಪದಿಂದ ಇಮೇಲ್ ಮಾಡಿದ್ದಾರೆ. ಸುಳ್ಳು ಭರವಸೆ ನೀಡದೆ ಶಾಂತ ಮತ್ತು ಸ್ಪಷ್ಟ ಉತ್ತರ ಬರೆಯಿರಿ.",
        "expected_evidence": ["apolog", "understand", "verify", "transaction", "timeline", "update"],
        "rubric": {
            "0": "No meaningful attempt.",
            "1": "Rude or dismissive reply.",
            "2": "Polite but vague without asking for transaction details or timeline.",
            "3": "Empathetic acknowledgment, requests transaction ID, explains verification & realistic update timeline.",
            "4": "Calm, structured, empathetic, avoids false guarantees, and gives clear escalation/follow-up timeline.",
        },
        "estimated_minutes": 5,
        "follow_up_ids": [],
    },
    # S26, S27: Business Analysis
    {
        "id": "C025",
        "skill_id": "S26",
        "challenge_type": "case_based",
        "difficulty": 0.2,
        "difficulty_tier": "intermediate",
        "prompt_en": "A clinic asks for 'a better appointment system'. List 5 concrete requirement-gathering questions you would ask before designing anything.",
        "prompt_kn": "ಒಂದು ಕ್ಲಿನಿಕ್ 'ಉತ್ತಮ ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್ ವ್ಯವಸ್ಥೆ' ಕೇಳುತ್ತಿದೆ. ವಿನ್ಯಾಸಗೊಳಿಸುವ ಮೊದಲು ನೀವು ಕೇಳುವ 5 ನಿರ್ದಿಷ್ಟ ಪ್ರಶ್ನೆಗಳನ್ನು ಪಟ್ಟಿ ಮಾಡಿ.",
        "expected_evidence": ["users", "volume", "notifications", "cancellations", "workflow", "constraints"],
        "rubric": {
            "0": "No meaningful attempt.",
            "1": "Asks only 'what color do you want?'.",
            "2": "Asks 2-3 basic questions about users or booking.",
            "3": "Covers users/roles, daily volume, rescheduling/cancellations, reminders, and device/connectivity limits.",
            "4": "Comprehensive elicitation covering stakeholders, edge cases, constraints, and success metrics.",
        },
        "estimated_minutes": 5,
        "follow_up_ids": [],
    },
    # S28, S32: Backend & Problem Solving
    {
        "id": "C026",
        "skill_id": "S28",
        "challenge_type": "mini_project_design",
        "difficulty": 0.8,
        "difficulty_tier": "intermediate",
        "prompt_en": "Design the backend architecture for a simple URL shortener (create short code, redirect, count clicks). Include database schema and edge cases.",
        "prompt_kn": "ಸರಳ URL ಶಾರ್ಟ್‌ನರ್‌ನ ಬ್ಯಾಕ್‌ಎಂಡ್ ವಿನ್ಯಾಸವನ್ನು (ಶಾರ್ಟ್ ಕೋಡ್ ರಚನೆ, ರೀಡೈರೆಕ್ಟ್, ಕ್ಲಿಕ್ ಎಣಿಕೆ) ಡೇಟಾಬೇಸ್ ಮತ್ತು ಎಡ್ಜ್ ಕೇಸ್‌ಗಳೊಂದಿಗೆ ವಿವರಿಸಿ.",
        "expected_evidence": ["table", "unique", "redirect", "301", "302", "validation", "collision"],
        "rubric": {
            "0": "No meaningful attempt.",
            "1": "Just says store URL in a database.",
            "2": "Defines basic endpoints without collision or validation handling.",
            "3": "Covers schema, unique short code generation, redirect endpoint, click counter, and invalid URL checks.",
            "4": "Covers schema/indexes, collision handling, 302 vs 301 trade-offs, validation, and rate limiting.",
        },
        "estimated_minutes": 7,
        "follow_up_ids": [],
    },
    {
        "id": "C027",
        "skill_id": "S32",
        "challenge_type": "case_based",
        "difficulty": 0.5,
        "difficulty_tier": "intermediate",
        "prompt_en": "A delivery app's notifications arrive 10 minutes late during peak lunch hours. How would you break down this problem to locate the bottleneck?",
        "prompt_kn": "ಮಧ್ಯಾಹ್ನದ ಊಟದ ಸಮಯದಲ್ಲಿ ಡೆಲಿವರಿ ಆ್ಯಪ್ ನೋಟಿಫಿಕೇಶನ್‌ಗಳು 10 ನಿಮಿಷ ತಡವಾಗಿ ಬರುತ್ತಿವೆ. ಈ ಸಮಸ್ಯೆಯ ಮೂಲವನ್ನು ಹೇಗೆ ಪತ್ತೆಹಚ್ಚುತ್ತೀರಿ?",
        "expected_evidence": ["queue", "latency", "database", "provider", "measure", "bottleneck"],
        "rubric": {
            "0": "No meaningful attempt.",
            "1": "Guesses 'server is slow' without isolation.",
            "2": "Checks one component like database or push provider.",
            "3": "Decomposes pipeline (event trigger -> queue -> worker -> push provider) and measures latency at each stage.",
            "4": "Systematic timestamp tracing across stages, queue depth analysis, and targeted mitigation.",
        },
        "estimated_minutes": 6,
        "follow_up_ids": [],
    },
    # S16, S17: Written communication & Explaining ideas clearly
    {
        "id": "C028",
        "skill_id": "S17",
        "challenge_type": "concept_explanation",
        "difficulty": 0.0,
        "difficulty_tier": "intermediate",
        "prompt_en": "Explain to a non-technical shop owner why backing up their sales database daily matters and what could go wrong without it.",
        "prompt_kn": "ತಾಂತ್ರಿಕೇತರ ಅಂಗಡಿ ಮಾಲೀಕರಿಗೆ ಪ್ರತಿದಿನ ಮಾರಾಟದ ಡೇಟಾಬೇಸ್ ಬ್ಯಾಕಪ್ ಮಾಡುವುದು ಏಕೆ ಮುಖ್ಯ ಮತ್ತು ಇಲ್ಲದಿದ್ದರೆ ಏನಾಗಬಹುದು ಎಂಬುದನ್ನು ವಿವರಿಸಿ.",
        "expected_evidence": ["loss", "recovery", "simple", "example", "restore", "hardware"],
        "rubric": {
            "0": "No meaningful attempt.",
            "1": "Uses heavy jargon without practical meaning.",
            "2": "Says backups prevent data loss.",
            "3": "Uses plain language and relatable shop analogy explaining failure scenarios and recovery.",
            "4": "Clear analogy, covers hardware/accidental deletion risks, and mentions testing restore.",
        },
        "estimated_minutes": 4,
        "follow_up_ids": [],
    },
    # Phase 2 Extended Question Formats & 9 Real-World Domain Role Simulations
    {
        "id": "C029",
        "skill_id": "S06",
        "challenge_type": "mcq",
        "question_format": "multiple_choice",
        "difficulty": -0.4,
        "difficulty_tier": "beginner",
        "prompt_en": "Which data structure guarantees O(log n) pop of the smallest element while maintaining dynamic insertions?\nA) Unsorted array\nB) Min-Heap priority queue\nC) Doubly linked list\nD) FIFO queue",
        "prompt_kn": "ಡೈನಾಮಿಕ್ ಸೇರ್ಪಡೆಗಳೊಂದಿಗೆ ಅತ್ಯಂತ ಚಿಕ್ಕ ಅಂಶವನ್ನು O(log n) ಸಮಯದಲ್ಲಿ ತೆಗೆಯಲು ಯಾವ ಡೇಟಾ ಸ್ಟ್ರಕ್ಚರ್ ಸೂಕ್ತ?\nA) Unsorted array\nB) Min-Heap priority queue\nC) Doubly linked list\nD) FIFO queue",
        "options": [
            {"key": "A", "text": "Unsorted array"},
            {"key": "B", "text": "Min-Heap priority queue"},
            {"key": "C", "text": "Doubly linked list"},
            {"key": "D", "text": "FIFO queue"},
        ],
        "answer_key": "B",
        "expected_evidence": ["min-heap", "priority queue"],
        "rubric": {"0": "Incorrect choice.", "4": "Exact option matched."},
        "estimated_minutes": 2,
        "follow_up_ids": [],
    },
    {
        "id": "C030",
        "skill_id": "S08",
        "challenge_type": "msq",
        "question_format": "multiple_select",
        "difficulty": 0.4,
        "difficulty_tier": "intermediate",
        "prompt_en": "Select ALL HTTP status codes that represent client/authorization errors rather than server crashes (reply e.g. `A, C`):\nA) 401 Unauthorized\nB) 500 Internal Server Error\nC) 403 Forbidden\nD) 502 Bad Gateway",
        "prompt_kn": "ಸರ್ವರ್ ದೋಷಗಳಲ್ಲದ ಕ್ಲೈಂಟ್/ಅನುಮತಿ ದೋಷಗಳನ್ನು ಸೂಚಿಸುವ ಎಲ್ಲಾ HTTP ಸ್ಥಿತಿ ಕೋಡ್‌ಗಳನ್ನು ಆಯ್ಕೆಮಾಡಿ (`A, C` ರೂಪದಲ್ಲಿ ಉತ್ತರಿಸಿ):\nA) 401 Unauthorized\nB) 500 Internal Server Error\nC) 403 Forbidden\nD) 502 Bad Gateway",
        "options": [
            {"key": "A", "text": "401 Unauthorized"},
            {"key": "B", "text": "500 Internal Server Error"},
            {"key": "C", "text": "403 Forbidden"},
            {"key": "D", "text": "502 Bad Gateway"},
        ],
        "answer_key": "A, C",
        "expected_evidence": ["401", "403"],
        "rubric": {"0": "Incorrect set.", "2": "Partial selection.", "4": "Exact multi-select set."},
        "estimated_minutes": 3,
        "follow_up_ids": [],
    },
    {
        "id": "C031",
        "skill_id": "S11",
        "challenge_type": "numerical",
        "question_format": "numerical",
        "difficulty": 0.1,
        "difficulty_tier": "intermediate",
        "prompt_en": "A telemetry batch processed 120 API requests, and 18 failed validation. Compute the failure percentage (numeric value only, e.g. `15`).",
        "prompt_kn": "ಒಂದು ಟೆಲಿಮೆಟ್ರಿ ಬ್ಯಾಚ್ 120 API ವಿನಂತಿಗಳನ್ನು ಸಂಸ್ಕರಿಸಿದೆ ಮತ್ತು 18 ವಿಫಲವಾಗಿವೆ. ವಿಫಲತೆಯ ಶೇಕಡಾವಾರು ಪ್ರಮಾಣವನ್ನು ಲೆಕ್ಕಹಾಕಿ (ಸಂಖ್ಯೆ ಮಾತ್ರ, ಉದಾ: `15`).",
        "answer_key": "15",
        "numerical_tolerance": 0.25,
        "expected_evidence": ["15"],
        "rubric": {"0": "Outside tolerance.", "4": "Exact numerical calculation."},
        "estimated_minutes": 3,
        "follow_up_ids": [],
    },
    # 9 Real-World Domain Role Simulations
    {
        "id": "SIM-SWDEV",
        "domain": "software_development",
        "skill_id": "S07",
        "challenge_type": "role_simulation",
        "question_format": "debugging",
        "difficulty": 0.6,
        "difficulty_tier": "intermediate",
        "prompt_en": "[Role Simulation · Software Development] A Flask API endpoint `/api/orders?page=2&limit=20` returns duplicate orders from page 1 because SQL uses `OFFSET (page * limit)` instead of `(page - 1) * limit` and lacks an explicit `ORDER BY`. Diagnose both bugs, write the corrected query/logic, and explain one regression test.",
        "prompt_kn": "[ಪಾತ್ರ ಸಿಮ್ಯುಲೇಶನ್ · ಸಾಫ್ಟ್‌ವೇರ್ ಅಭಿವೃದ್ಧಿ] `/api/orders?page=2&limit=20` ಪೇಜಿನೇಶನ್ ನಕಲಿ ಫಲಿತಾಂಶಗಳನ್ನು ನೀಡುತ್ತಿದೆ (`OFFSET page*limit` ಮತ್ತು `ORDER BY` ಇಲ್ಲದ ಕಾರಣ). ಎರಡೂ ದೋಷಗಳನ್ನು ಸರಿಪಡಿಸಿ ಮತ್ತು ರಿಗ್ರೆಶನ್ ಟೆಸ್ಟ್ ವಿವರಿಸಿ.",
        "expected_evidence": ["page - 1", "order by", "offset", "deterministic", "test", "duplicate"],
        "rubric": {"0": "Missing diagnosis.", "2": "Identifies offset or order_by.", "3": "Fixes both bugs with test.", "4": "Fixes formula, deterministic sort, boundary check, and pytest pagination case."},
        "estimated_minutes": 7,
        "follow_up_ids": [],
    },
    {
        "id": "SIM-DS",
        "domain": "data_science",
        "skill_id": "S12",
        "challenge_type": "role_simulation",
        "question_format": "practical_exercise",
        "difficulty": 0.5,
        "difficulty_tier": "intermediate",
        "prompt_en": "[Role Simulation · Data Science] A 5,000-row salary CSV contains negative entries (`-4500`), missing nulls (`NaN`), duplicate candidate IDs, and mixed `'12L'` / `'1200000'` strings. Outline a reproducible cleaning and verification pipeline before computing median salary.",
        "prompt_kn": "[ಪಾತ್ರ ಸಿಮ್ಯುಲೇಶನ್ · ಡೇಟಾ ಸೈನ್ಸ್] 5,000 ಸಾಲುಗಳ CSV ನಲ್ಲಿ ಋಣಾತ್ಮಕ ಮೌಲ್ಯಗಳು, NaN ಮತ್ತು ನಕಲಿ ID ಗಳಿವೆ. ಮೀಡಿಯನ್ ಲೆಕ್ಕಹಾಕುವ ಮುನ್ನ ಸ್ವಚ್ಛಗೊಳಿಸುವ ಪೈಪ್‌ಲೈನ್ ವಿವರಿಸಿ.",
        "expected_evidence": ["duplicate", "null", "negative", "normalize", "median", "validation"],
        "rubric": {"0": "No cleaning plan.", "2": "Mentions dropping nulls only.", "3": "Normalizes units, filters invalid negatives, deduplicates, documents dropped rows.", "4": "Reproducible audit log + unit conversion + outlier isolation + median check."},
        "estimated_minutes": 7,
        "follow_up_ids": [],
    },
    {
        "id": "SIM-SEC",
        "domain": "cybersecurity",
        "skill_id": "S20",
        "challenge_type": "role_simulation",
        "question_format": "scenario",
        "difficulty": 0.9,
        "difficulty_tier": "advanced",
        "prompt_en": "[Role Simulation · Cybersecurity Training] Controlled incident log shows 140 failed `/auth/login` requests in 45 seconds from one IP followed by URL probes containing `' OR 1=1--` and `http://169.254.169.254`. Identify the three attack vectors and three non-destructive defensive controls.",
        "prompt_kn": "[ಪಾತ್ರ ಸಿಮ್ಯುಲೇಶನ್ · ಸೈಬರ್ ಸೆಕ್ಯೂರಿಟಿ] ನಿಯಂತ್ರಿತ ಲಾಗ್‌ನಲ್ಲಿ 140 ವಿಫಲ ಲಾಗಿನ್, `' OR 1=1--`, ಮತ್ತು `169.254.169.254` ಕಂಡುಬಂದಿವೆ. ಮೂರು ದಾಳಿ ವಿಧಾನಗಳು ಮತ್ತು ರಕ್ಷಣಾ ಕ್ರಮಗಳನ್ನು ವಿವರಿಸಿ.",
        "expected_evidence": ["brute force", "sql injection", "ssrf", "rate limit", "parameterized", "allowlist"],
        "rubric": {"0": "Incorrect vectors.", "2": "Names 1-2 vectors.", "3": "Identifies brute-force, SQLi, SSRF + defenses.", "4": "Full vector mapping, rate limiting, parameterized SQL, IP egress blocking, and audit alerts."},
        "estimated_minutes": 8,
        "follow_up_ids": [],
    },
    {
        "id": "SIM-FIN",
        "domain": "finance",
        "skill_id": "S31",
        "challenge_type": "role_simulation",
        "question_format": "practical_exercise",
        "difficulty": 0.4,
        "difficulty_tier": "intermediate",
        "prompt_en": "[Role Simulation · Finance] Ledger reconciliation shows bank statement balance Rs 84,500 vs internal book balance Rs 79,200. You spot one Rs 6,000 unpresented cheque and one Rs 700 bank fee missing from books. Reconcile the true adjusted balance and explain audit trail documentation.",
        "prompt_kn": "[ಪಾತ್ರ ಸಿಮ್ಯುಲೇಶನ್ · ಹಣಕಾಸು] ಬ್ಯಾಂಕ್ ಬ್ಯಾಲೆನ್ಸ್ Rs 84,500 ಮತ್ತು ಬುಕ್ ಬ್ಯಾಲೆನ್ಸ್ Rs 79,200 ಇದೆ. Rs 6,000 ಚೆಕ್ ಮತ್ತು Rs 700 ಶುಲ್ಕವನ್ನು ಹೊಂದಿಸಿ ನಿಜವಾದ ಬ್ಯಾಲೆನ್ಸ್ ಲೆಕ್ಕಹಾಕಿ.",
        "expected_evidence": ["78500", "78,500", "6000", "700", "reconcile", "audit"],
        "rubric": {"0": "Unreconciled.", "2": "Partial arithmetic.", "3": "Reaches 78,500 adjusting both sides.", "4": "Exact 78,500 reconciliation (84,500 - 6,000 = 79,200 - 700) with voucher/timestamp audit trail."},
        "estimated_minutes": 6,
        "follow_up_ids": [],
    },
    {
        "id": "SIM-ELEC",
        "domain": "electronics",
        "skill_id": "S23",
        "challenge_type": "role_simulation",
        "question_format": "debugging",
        "difficulty": 0.3,
        "difficulty_tier": "intermediate",
        "prompt_en": "[Role Simulation · Electronics Diagnostics] A 5V microcontroller analog pin connected to a resistor voltage divider (R1=10kΩ top, R2=10kΩ ground) reads 5.0V continuously instead of 2.5V. Identify the likely circuit faults and safe multimeter troubleshooting steps.",
        "prompt_kn": "[ಪಾತ್ರ ಸಿಮ್ಯುಲೇಶನ್ · ಎಲೆಕ್ಟ್ರಾನಿಕ್ಸ್] 5V ವೋಲ್ಟೇಜ್ ಡಿವೈಡರ್ (R1=10kΩ, R2=10kΩ) 2.5V ಬದಲಿಗೆ 5.0V ತೋರಿಸುತ್ತಿದೆ. ಸಂಭಾವ್ಯ ದೋಷಗಳು ಮತ್ತು ಮಲ್ಟಿಮೀಟರ್ ಪರೀಕ್ಷಾ ಕ್ರಮಗಳನ್ನು ವಿವರಿಸಿ.",
        "expected_evidence": ["ground", "open", "r2", "continuity", "multimeter", "short"],
        "rubric": {"0": "No fault diagnosis.", "2": "Mentions resistor issue.", "3": "Diagnoses open R2/missing ground or R1 short + multimeter checks.", "4": "Systematic continuity/resistance measurement with power off and divider verification under load."},
        "estimated_minutes": 6,
        "follow_up_ids": [],
    },
    {
        "id": "SIM-HEALTH",
        "domain": "healthcare",
        "skill_id": "S11",
        "challenge_type": "role_simulation",
        "question_format": "scenario",
        "difficulty": 0.2,
        "difficulty_tier": "intermediate",
        "prompt_en": "[Role Simulation · Healthcare Informatics (Non-Clinical Training)] Synthetic clinic CSV shows wait-time outliers (e.g. negative `-15 min` due to clock drift and one missing timestamp) alongside PII fields. Explain how you anonymize records and handle anomalies before reporting average clinic wait time.",
        "prompt_kn": "[ಪಾತ್ರ ಸಿಮ್ಯುಲೇಶನ್ · ಹೆಲ್ತ್‌ಕೇರ್ ತರಬೇತಿ] ಸಿಂಥೆಟಿಕ್ ಕ್ಲಿನಿಕ್ ಡೇಟಾದಲ್ಲಿ `-15 min` ದೋಷ ಮತ್ತು PII ಇದೆ. ಅನಾಮಧೇಯಗೊಳಿಸುವಿಕೆ ಮತ್ತು ಅನಾಮಲಿ ನಿರ್ವಹಣೆಯನ್ನು ವಿವರಿಸಿ.",
        "expected_evidence": ["anonymize", "pii", "negative", "timestamp", "median", "filter"],
        "rubric": {"0": "Ignores PII/outliers.", "2": "Mentions removing names or negatives.", "3": "De-identifies PII, fixes/excludes clock-drift negatives, reports median/IQR.", "4": "Full privacy redaction, audit log of excluded clock-drift anomalies, and robust statistics."},
        "estimated_minutes": 6,
        "follow_up_ids": [],
    },
    {
        "id": "SIM-LAW",
        "domain": "law",
        "skill_id": "S16",
        "challenge_type": "role_simulation",
        "question_format": "short_answer",
        "difficulty": 0.7,
        "difficulty_tier": "intermediate",
        "prompt_en": "[Role Simulation · Legal / Compliance Review] Fictional SaaS clause states: 'Vendor may retain all uploaded learner records indefinitely and change privacy terms without notice.' Identify three compliance risks and draft precise replacement language requiring consent, retention limits, and notice.",
        "prompt_kn": "[ಪಾತ್ರ ಸಿಮ್ಯುಲೇಶನ್ · ಕಾನೂನು ಮತ್ತು ನಿಯಮಾವಳಿ] 'ಮಾರಾಟಗಾರರು ಡೇಟಾವನ್ನು ಅನಿರ್ದಿಷ್ಟಾವಧಿ ಇರಿಸಿಕೊಳ್ಳಬಹುದು' ಎಂಬ ಮಾದರಿ ಒಪ್ಪಂದದ ಷರತ್ತಿನಲ್ಲಿರುವ ಮೂರು ಅಪಾಯಗಳು ಮತ್ತು ತಿದ್ದುಪಡಿ ಪಠ್ಯವನ್ನು ಬರೆಯಿರಿ.",
        "expected_evidence": ["retention", "consent", "notice", "deletion", "purpose", "risk"],
        "rubric": {"0": "No risks identified.", "2": "Notes missing notice or deletion.", "3": "Identifies indefinite retention, missing notice, & unilateral change; drafts clear revision.", "4": "Covers data minimization, fixed retention + deletion SLA, explicit consent, and 30-day notice."},
        "estimated_minutes": 7,
        "follow_up_ids": [],
    },
    {
        "id": "SIM-UIUX",
        "domain": "ui_ux",
        "skill_id": "S29",
        "challenge_type": "role_simulation",
        "question_format": "architecture_design",
        "difficulty": 0.5,
        "difficulty_tier": "intermediate",
        "prompt_en": "[Role Simulation · UI/UX Engineering] Usability audit finds low grey-on-white placeholder contrast, icon-only buttons without `aria-label`, and modals that trap keyboard focus without Escape closing. Propose concrete WCAG fixes for keyboard navigation, screen readers, and dark/light modes.",
        "prompt_kn": "[ಪಾತ್ರ ಸಿಮ್ಯುಲೇಶನ್ · UI/UX] ಕಡಿಮೆ ಕಾಂಟ್ರಾಸ್ಟ್, `aria-label` ಇಲ್ಲದ ಐಕಾನ್ ಬಟನ್‌ಗಳು ಮತ್ತು ಕೀಬೋರ್ಡ್ ಫೋಕಸ್ ಸಮಸ್ಯೆಗಳಿಗೆ WCAG ಪರಿಹಾರಗಳನ್ನು ಸೂಚಿಸಿ.",
        "expected_evidence": ["contrast", "aria-label", "keyboard", "focus", "escape", "wcag"],
        "rubric": {"0": "No UI fixes.", "2": "Mentions color contrast or labels.", "3": "Addresses contrast ratios, ARIA labels, Escape close, and focus return.", "4": "Covers 4.5:1 contrast across light/dark tokens, roving focus/trap return, and screen-reader announcements."},
        "estimated_minutes": 6,
        "follow_up_ids": [],
    },
    {
        "id": "SIM-PM",
        "domain": "project_management",
        "skill_id": "S19",
        "challenge_type": "role_simulation",
        "question_format": "practical_exercise",
        "difficulty": 0.4,
        "difficulty_tier": "intermediate",
        "prompt_en": "[Role Simulation · Project Management] With 36 engineering hours left before demo freeze, prioritize among: Task A (Auth RBAC fix, 14h, blocks deploy), Task B (Dark theme chart polish, 10h), Task C (Unit/E2E regression suite, 12h, depends on A), Task D (Optional confetti animation, 8h). Justify your critical-path schedule.",
        "prompt_kn": "[ಪಾತ್ರ ಸಿಮ್ಯುಲೇಶನ್ · ಪ್ರಾಜೆಕ್ಟ್ ಮ್ಯಾನೇಜ್‌ಮೆಂಟ್] 36 ಗಂಟೆಗಳ ಮಿತಿಯಲ್ಲಿ Task A (14h, ಬ್ಲಾಕರ್), B (10h), C (12h, A ಮೇಲೆ ಅವಲಂಬಿತ), D (8h) ಗಳನ್ನು ಆದ್ಯತೆಯ ಮೇಲೆ ಜೋಡಿಸಿ ವಿವರಿಸಿ.",
        "expected_evidence": ["task a", "task c", "dependency", "36", "blocker", "defer"],
        "rubric": {"0": "Ignores constraints/dependencies.", "2": "Includes Task A but exceeds budget or misses C dependency.", "3": "Schedules A (14h) -> C (12h) -> B (10h) = 36h, defers D cleanly.", "4": "Exact 36h critical-path schedule, risk buffer note, and clear stakeholder rationale for deferring D."},
        "estimated_minutes": 6,
        "follow_up_ids": [],
    },
)

CHALLENGES_BY_ID: dict[str, dict[str, Any]] = {c["id"]: c for c in PRACTICAL_CHALLENGES}


