# Adaptive Multilingual AI Skill Assessment Engine (Phase 3)

Beyond Binary Phase 3 replaces static multiple-choice quizzes with a practical, adaptive, bilingual (English & Kannada) assessment engine that produces explainable, evidence-backed skill proficiency levels.

## 1. Practical Challenge Formats

- **Code Understanding**: Predict behavior, trace loops/conditions, and explain edge cases.
- **Debugging Challenges**: Identify bugs, explain root causes, propose fixes, and cite edge cases.
- **Case-Based Problem Solving**: Realistic scenarios in SQL indexing, API/deployment debugging, Excel/Pandas analysis, networking, customer support, and requirement gathering.
- **Concept Explanation**: Explain technical concepts in plain language with simple analogies.
- **Mini-Project Design**: Propose lightweight architectures, database schemas, and test plans.

**28 original bilingual challenges** (`C001`–`C028` in `backend/algorithms/challenge_bank.py`, spanning beginner, intermediate, and advanced tiers) complement the **40 organizer `assessment_questions`** (`I001`–`I040`). Learner-submitted code is evaluated statically and never executed inside Flask.

## 2. Adaptive Algorithm & Data Structures

Implemented in `backend/algorithms/adaptive_engine.py`:
- **Hash maps (`dict`)**: O(1) lookup of challenges (`by_id`) and per-skill adaptive state (`skill_states`).
- **Sorted arrays + Binary search (`bisect_left`)**: Selects the unattempted challenge closest to `target_difficulty` for a skill.
- **Sets (`set`)**: Tracks `attempted_ids` to prevent question repetition.
- **Min-heap priority queue (`heapq`)**: Prioritizes `(session_evidence_count, not is_required, not is_resume_claimed, skill_id)` so untested role requirements and unverified resume claims are assessed first.
- **Adaptation rules**:
  - Score `3–4` (strong): increases `target_difficulty` by `+0.9` (up to `2.25`).
  - Score `2` (partial): keeps similar difficulty and queues any `follow_up_ids` diagnostic challenge.
  - Score `0–1` (weak): decreases `target_difficulty` by `-0.9` (down to `-2.0`).
- **Session lengths**: `quick` (5), `standard` (10), `deep` (15).

## 3. Evidence Aggregation & Proficiency Guardrails

Follows the organizer's `0–4` proficiency scale (`0`: No demonstrated evidence, `1`: Guided beginner, `2`: Independent normal tasks, `3`: Explain/debug unfamiliar variations, `4`: Advanced reasoning & design).

- **Weighted aggregation**: Higher-difficulty items carry higher weight (`1.0 + (difficulty + 1.5) * 0.35`).
- **Anti-inflation guardrail**: A single beginner challenge (`difficulty < 0.0`) can never establish Level 3 or Level 4 proficiency; Level 3+ requires at least 2 independent pieces of evidence including intermediate/advanced difficulty.
- **Separation of claims vs. evidence**: Resume claims remain `resume_claimed`; only evaluated assessment attempts create `demonstrated_evidence` and `skill_progression`.

## 4. Hybrid AI Evaluation & Explainable Scoring

Implemented in `backend/services/ai_evaluator.py`:
- `LLMEvaluationProvider` reads `GEMINI_API_KEY` or `OPENAI_API_KEY` from environment variables only, wraps learner answers in `<untrusted_learner_answer>` delimiters to prevent prompt injection, strips personal identifiers, and validates JSON output (`0..4` bounds) with bounded retries and timeouts.
- `DeterministicEvaluationProvider` handles objective items (`predict_output`, `mcq`) via exact matching and provides a rubric-constrained fallback (`evaluation_method: "deterministic_rubric_fallback"`, `review_status: "limited_confidence_fallback"`) when no AI key is configured.
- **Sample Agreement (22 organizer descriptive answers, deterministic fallback)**: `exact_agreement_pct = 13.64%`, `mae = 1.227`, `within_one_pct = 63.64%`.

## 5. Multilingual Support & Fairness

- Native Kannada Unicode prompts (`prompt_kn`) and Kannada reasoning markers ensure Kannada and mixed Kannada-English answers are evaluated fairly without penalizing language choice or grammar.
- **Fairness Probes (20 organizer probes across `PR01`–`PR05`)**: Deterministic evaluation produced **zero variance** within every probe group (`PR01: [2]`, `PR02: [2]`, `PR03: [2]`, `PR04: [1]`, `PR05: [2]`). This demonstrates input-identity invariance on the organizer probes, not comprehensive bias elimination.

## 6. Integrity & Low-Bandwidth Support

- Session expiration (`2 hours`), unassigned item rejection (`403`), duplicate submission blocking (`409`), idempotent `client_attempt_id` retries, and `save_draft` support for unstable connections.
- Optional similarity flagging against stored reference answers is logged in `integrity_flags` for human review without auto-penalizing proficiency. No webcam, microphone, or invasive surveillance is used.

## 7. Known Limitations

- Without an external `GEMINI_API_KEY` or `OPENAI_API_KEY` configured, descriptive answers use the deterministic rubric fallback, which has lower exact-score precision (`MAE 1.227`) than a calibrated LLM.
- Static code evaluation cannot run arbitrary learner code against hidden unit test suites.
