# Project scope

Beyond Binary, team CB26-038, addresses the PS3 context "The Unproven Talent: Where Ability Waits to Be Seen." This document uses the team-provided requirements, the organizer kit, and the team's ideation Word document. The detailed standalone PS3 statement remains to be cross-checked. "Phase 1" in this repository means the first software implementation milestone after ideation.

## Source reconciliation

The ideation commitment table prioritizes resume upload, recruiter ATS compatibility and job posting. It also calls for skill and salary search, recruiter-defined requirements and demand by employer. The platform will explain ATS compatibility using observable resume and job criteria. Authorship detection and automatic applicant rejection are excluded. Employers make final hiring decisions. Demand counts measure employer interest separately from a learner's demonstrated level.

The kit defines a 0..4 capability scale, practical item difficulties, sample human scoring and matched fairness probes. Scoring must explain observed work and reasoning. Names, gender, college tier and marks are excluded from ability scoring and ranking. Multilingual answers are judged on substance. Private assessment material is stored server-side. Only synthetic learner data may enter the demo.

## Current milestone

Schema, original-file preservation, repeatable transactional seed, eight read APIs, validation, rate limiting, CORS, pytest coverage and the integration contract. Existing historical attempts and claims generate zero new skill proofs and zero credentials.

| Verified import | Count |
|---|---:|
| Skills | 32 |
| Job roles | 8 |
| Fictional learners (CSV and JSON reconciled by ID) | 120 |
| Historical assessment attempts | 1680 |
| Assessment items | 40 |
| Descriptive prompts | 3 |
| Sample descriptive answers | 22 |
| Fictional free learning resources | 60 |
| Recruiter queries | 6 |
| Fairness probe records | 20 |
| Distinct fairness probe sets | 5 |

The kit README lists 24 sample answers. The CSV and imported table each contain 22. Both original learner representations, the level definitions, scoring guide and both README files are retained. The resources are fictional teaching examples.

## Subsequent implementation commitments

| Area | Deliverables and acceptance |
|---|---|
| Learner onboarding | Authentication, role-based access, consented resume upload, parsing and skill extraction. Keep resume-derived skills identifiable. Explain ATS components against the selected job. |
| Practical evidence | English and Kannada adaptive assessments, server-side rubric-based AI evaluation, explained levels, and evidence-linked progression. Test equal scoring across all five matched probe groups. Enforce session ownership, randomized selection, server-side keys and replay-resistant submissions. |
| Guidance | Compare demonstrated levels with role requirements. Generate weekly roadmaps under learner time budgets, recommend free resources with provenance, and show learner dashboards and skill progression charts. |
| Credentials | Issue Ed25519-signed evidence snapshots. QR links resolve to a public minimal verifier with key identification and revocation status. Keep private signing keys server-side. |
| Employment | Recruiters post openings and requirements. Learners filter jobs by skill and salary range. Recruiters discover consenting talent through evidence. Show demand counts and explanations. |
| Career chatbot | Complete the ingestion, embedding, retrieval and cited generation pipeline. Maintain private conversation history and authorize each use of learner context. |
| Experience | Responsive bilingual React/Vite UI with Tailwind, Motion, Recharts and Lucide. Respect reduced motion. Paginate reads, minimize payloads, support resumable low-connectivity interactions and clearly indicate synchronization state. |
| Delivery | SQLAlchemy with SQLite fallback and Supabase PostgreSQL persistence. Add Vitest, Playwright and deployment verification when frontend and hosting exist. Publish frontend on Netlify and backend on Render. Review, commit, push when permitted and verify remote SHA after each completed milestone. |
