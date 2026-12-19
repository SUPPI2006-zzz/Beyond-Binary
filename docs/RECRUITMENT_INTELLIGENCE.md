# Recruitment Intelligence, Job Matching & Skill Demand Analytics (Phase 6)

Beyond Binary Phase 6 connects verified learner skill passports with employers through evidence-first discovery, explainable compatibility scoring, blind-review workflows, and distinct-organization skill demand analytics.

## 1. Seeded Fictional Demonstration Data

Run idempotently with `python -m backend.scripts.seed_recruitment`:
- **6 fictional organizations** (`ORG01`–`ORG06`): Kaveri Cloud Labs, Hubballi Retail Analytics, Sahyadri QA Works, Deccan NetSupport, Tungabhadra Web Studio, Malnad FinTech Services.
- **6 mock recruiters** (`REC01`–`REC06`).
- **12 fictional job postings** (`JOB01`–`JOB12`) spanning all **8 organizer job roles** (`J01`–`J08`). All salaries, companies, and postings are explicitly flagged `is_fictional_demo: true`.

## 2. Evidence-Based Job Matching Formula (`60 / 15 / 15 / 10`)

Implemented in `backend/algorithms/job_matching.py` with configurable weights:

| Component | Max Score | Basis |
|---|---:|---|
| Confirmed required skill coverage | 60 | Average `min(confirmed_level / required_level, 1)` |
| Relevant preferred skills | 15 | Average `min(confirmed_level / preferred_level, 1)` |
| Relevant active credentials | 15 | Non-revoked, non-expired Ed25519 credentials matching job skills |
| Practical assessment evidence | 10 | Ratio of required skills with confirmed assessment records |

Resume claims and limited-confidence fallback evaluations **never** contribute to confirmed scores. Compatibility scores are labeled as **Beyond Binary Job Compatibility Estimate**, not hiring probabilities.

## 3. Data Structures, Inverted Index & Search

Implemented in `backend/algorithms/candidate_search.py`:
- **Hash maps**: O(1) lookup for skills, learners, preferences, and postings.
- **Inverted indexes**: `skill_id -> set[learner_id]` for both confirmed skills and active credentials enables fast multi-skill set intersection (`&`) across learners in $O(\sum |P_s|)$.
- **Natural-language query parser**: Converts free text (and all 6 organizer queries `Q1`–`Q6`) into validated structured filters without executing raw SQL. Discriminatory terms (college tier, gender, marks, age, caste, religion) are excluded from ranking.

## 4. Skill Demand Intelligence

Implemented in `backend/services/skill_demand.py`:
- **Primary Metric**: `Skill Demand Count = Distinct organizations with active postings requiring that skill`
- **Normalized Metric**: `Demand Score = (Organizations requiring skill / Organizations with active postings) × 100` (returns `0.0` safely when there are zero active organizations).
- Multiple active postings by the same organization count once toward distinct-company demand; archived/closed postings are excluded.
- Clearly labeled `demonstration_platform_demand` (distinct from real-world labour-market statistics).

## 5. Consent, Blind Review & Limitations

- Learners control `discoverable` and `blind_review` flags via `PATCH /api/learners/{id}/sharing-preferences`.
- Blind-review mode masks learner IDs as `CAND-Lxxx` and hides `target_role`.
- Hiring decisions, applications, and shortlists remain strictly human-controlled. No real companies are contacted.
- **Limitations**: Current demo authorization relies on synthetic IDs until full JWT authentication is integrated.
