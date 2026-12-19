# Beyond Binary HTTP contract

## Implemented catalog

All paths below are relative to /api. These public GET requests take no body. Success is HTTP 200 with a JSON data member. Collections also include meta.limit, meta.offset and meta.has_more. Results use ascending organizer ID order. List queries accept optional decimal limit (1..100, default 25) and offset (0..999999999, default 0). Fetch the next page by adding limit to offset. Empty pages return an empty array. Detail and health routes take no query parameters.

| GET path | Parameters | data |
|---|---|---|
| /health | None | Object with status after a database round trip |
| /learners | List query | Array of mock id and target_role |
| /learners/{id} | L + three digits | Mock id, target_role, array of claimed skill IDs |
| /skills | List query | Array of id, name, category and aliases (string) |
| /skills/{id} | S + two digits | Skill fields plus array of prerequisite IDs |
| /roles | List query | Array of id, title and description |
| /roles/{id} | J + two digits | Role fields plus required_skills array with skill_id and min_level (0..4) |
| /resources | List query | Array of resource metadata including minutes, taught level, delivery format, data use, cost and fictional flag |

All routes return JSON errors of the form {"error":{"code":400,"message":"Bad Request"}}. Invalid identifiers or parameters return 400. Unknown paths and absent or nonpublic detail records return 404. Unsupported methods return 405, the default per-route IP limit of 120 requests/minute returns 429, and unexpected failures return 500. CORS uses an exact origin allowlist. IDs do not grant access to private profiles.

### Recorded examples

GET /api/health

~~~json
{"data":{"status":"ok"}}
~~~

GET /api/learners?limit=1

~~~json
{"data":[{"id":"L001","target_role":"J04"}],"meta":{"has_more":true,"limit":1,"offset":0}}
~~~

GET /api/learners/L001

~~~json
{"data":{"claimed_skills":["S03","S06","S08","S11","S15","S17","S20","S24"],"id":"L001","target_role":"J04"}}
~~~

GET /api/skills?limit=1

~~~json
{"data":[{"aliases":"","category":"Programming","id":"S01","name":"Python"}],"meta":{"has_more":true,"limit":1,"offset":0}}
~~~

GET /api/skills/S06

~~~json
{"data":{"aliases":"DSA","category":"Programming","id":"S06","name":"Data structures","prerequisites":["S01"]}}
~~~

GET /api/roles?limit=1

~~~json
{"data":[{"description":"We need a junior developer who can write clean Python, use Git, query databases and fix bugs. Freshers welcome. Good communication a plus. Hybrid, Hubballi.","id":"J01","title":"Junior Software Developer"}],"meta":{"has_more":true,"limit":1,"offset":0}}
~~~

GET /api/roles/J01

~~~json
{"data":{"description":"We need a junior developer who can write clean Python, use Git, query databases and fix bugs. Freshers welcome. Good communication a plus. Hybrid, Hubballi.","id":"J01","required_skills":[{"min_level":2,"skill_id":"S01"},{"min_level":2,"skill_id":"S04"},{"min_level":2,"skill_id":"S05"},{"min_level":2,"skill_id":"S06"},{"min_level":2,"skill_id":"S07"},{"min_level":2,"skill_id":"S18"},{"min_level":2,"skill_id":"S32"}],"title":"Junior Software Developer"}}
~~~

GET /api/resources?limit=1

~~~json
{"data":[{"cost":"free","data_use":"low","fictional":true,"id":"R001","kind":"practice set","language":"English","minutes":20,"skill_id":"S09","teaches_up_to_level":1,"title":"Software testing: common mistakes 1"}],"meta":{"has_more":true,"limit":1,"offset":0}}
~~~

## Implemented Resume Intelligence & ATS Endpoints (Phase 2)

All resume endpoints are restricted to synthetic mock learners (`is_mock = true`) and enforce `learner_id` ownership checks (preparing for Bearer token auth in later phases). Rate limit on resume endpoints is 30 requests/minute per IP. Maximum file upload size is 5 MB (413 if exceeded); allowed extensions are `.pdf`, `.docx`, `.txt` (415 otherwise).

| Method and path under /api | Request | Response data |
|---|---|---|
| POST /resumes/analyze | `multipart/form-data`: `file`, `learner_id`, optional `target_role_id`, `language` (`en`\|`kn`), `weights` (JSON) | 201 (or 200 if duplicate) with `id`, `overall_score`, `extracted_skills` (`resume_claimed`), `extracted_info`, `score_breakdown`, `recommendations`, `rag_context` |
| POST /resumes/analyze-text | JSON: `text`, `learner_id`, optional `target_role_id`, `language`, `weights` | Same compact envelope as `/resumes/analyze` (low-bandwidth alternative) |
| GET /resumes/{id} | Query: `learner_id` (required), optional `language` | Stored resume analysis for the owning mock learner |
| GET /learners/{id}/resumes | Query: `limit` (1..100), `offset` (0..) | Paginated analysis history for mock learner |
| POST /resumes/{id}/match-role | JSON: `learner_id`, `role_id`, optional `language`, `weights` | Role-specific ATS compatibility breakdown, matched/missing skills, and recommended assessments |
| GET /resumes/{id}/role-matches | Query: `learner_id` (required), optional `language` | Deterministically ranked compatibility across all 8 organizer job roles |
| DELETE /resumes/{id} | Query or JSON: `learner_id` (required) | Deletes analysis and child skill/role match rows |

### Recorded Phase 2 examples

POST /api/resumes/analyze-text

~~~json
{"learner_id":"L001","target_role_id":"J01","text":"Summary\nJunior dev.\nSkills\nPython, SQL, Git, Debugging, Data structures\nProjects\n- Built Flask API and fixed 8 bugs with 30% faster queries.\nEducation\nB.E. CS"}
~~~

Response (`201 Created`):

~~~json
{"data":{"algorithm_version":"bb-ats-v1.0","created_at":"2026-12-19T21:15:00","document_fingerprint":"...","extracted_info":{"bullet_count":1,"education":["B.E. CS"],"programming_languages":["Python","SQL"],"projects":["- Built Flask API and fixed 8 bugs with 30% faster queries."],"sections_detected":["education","projects","skills","summary"],"technical_skills":["Python","Git and version control","SQL","Data structures","Debugging"],"word_count":27},"extracted_skills":[{"category":"Programming","excerpt":"...","match_type":"exact","name":"Python","skill_id":"S01","status":"resume_claimed"}],"id":"RA-fcee73fe25eb","language":"en","learner_id":"L001","overall_score":67.46,"parser_version":"bb-parser-v1.0","recommendations":[...],"score_breakdown":{"metric_name":"Beyond Binary Resume Compatibility Metric","overall_score":67.46},"source_type":"text","target_role_id":"J01"},"meta":{"duplicate":false}}
~~~

GET /api/resumes/RA-fcee73fe25eb/role-matches?learner_id=L001

~~~json
{"data":{"algorithm_version":"bb-ats-v1.0","learner_id":"L001","resume_id":"RA-fcee73fe25eb","role_matches":[{"overall_score":67.46,"rank":1,"role":{"id":"J01","title":"Junior Software Developer"}},{"overall_score":65.08,"rank":2,"role":{"id":"J08","title":"Backend Trainee"}}]}}
~~~

## Implemented Adaptive Assessment Endpoints (Phase 3)

All assessment endpoints are restricted to synthetic mock learners (`is_mock = true`) and enforce `learner_id` ownership checks. Rate limit on assessment endpoints is 60 requests/minute per IP. Challenge payloads never expose `answer_key`, `expected_evidence`, or `rubric`.

| Method and path under /api | Request | Response data |
|---|---|---|
| POST /assessments/start | JSON: `learner_id`, optional `role_id`, `skill_id`, `mode` (`quick`\|`standard`\|`deep`), `language` (`en`\|`kn`) | 201 with `session_id`, `max_challenges`, `expires_at`, `next_challenge` |
| GET /assessments/{id} | Query: `learner_id` | Session status, `completed_count`, `assignments`, `drafts` |
| GET /assessments/{id}/next | Query: `learner_id` | Resumes pending assignment or assigns next adaptive challenge |
| POST /assessments/{id}/submit | JSON: `learner_id`, `item_id`, `response`, optional `client_attempt_id`, `language`, `save_draft` | Evaluation (`0..4`), adaptation update, `skill_profile_update`, `next_challenge` |
| POST /assessments/{id}/complete | JSON/Query: `learner_id` | Marks session completed |
| GET /assessments/{id}/results | Query: `learner_id` | Per-attempt evaluations, `selection_log`, and `integrity_flags` |
| GET /learners/{id}/skills | None | Separated `demonstrated_skills`, `resume_claimed_skills`, `self_claimed_skills`, and `rag_context` |
| GET /learners/{id}/progress | Query: optional `skill_id` | Chronological `skill_progression` events |
| GET /learners/{id}/assessments | None | Assessment session history for the mock learner |

### Recorded Phase 3 examples

POST /api/assessments/start

~~~json
{"learner_id":"L016","role_id":"J01","mode":"quick","language":"en"}
~~~

Response (`201 Created`):

~~~json
{"data":{"expires_at":"2026-12-19T23:18:00+00:00","language":"en","learner_id":"L016","max_challenges":5,"mode":"quick","next_challenge":{"challenge_type":"code_understanding","difficulty":-1.2,"difficulty_tier":"beginner","estimated_minutes":4,"item_id":"C001","ordinal":1,"prompt":"Read this Python snippet:...","selection_reason":"untested_required_skill_S01_at_difficulty_-0.8","skill_id":"S01"},"session_id":"AS-105616a1a244","status":"active","target_role_id":"J01"}}
~~~

POST /api/assessments/AS-105616a1a244/submit

~~~json
{"learner_id":"L016","item_id":"C001","response":"The loop iterates over [1,2,3,4,6], checks n % 2 == 0 modulo, sums 2+4+6=12, and returns 0 for empty list [] because loop never runs."}
~~~

Response (`200 OK`):

~~~json
{"data":{"adaptation":{"new_target_difficulty":0.1,"reason":"difficulty_increased_after_strong_answer","skill_id":"S01"},"attempt_id":"AT-...","complete":false,"evaluation":{"evaluation_method":"deterministic_rubric_fallback","feedback_language":"en","review_status":"limited_confidence_fallback","score":4},"evidence_id":"EV-...","skill_profile_update":{"confidence":0.53,"estimated_level":2,"evidence_count":1,"skill_id":"S01"}}}
~~~

## Implemented Skill Gap, Career Matching & Roadmap Endpoints (Phase 4)

All roadmap and gap endpoints are restricted to synthetic mock learners (`is_mock = true`) and enforce `learner_id` ownership checks. Rate limit is 60 requests/minute per IP.

| Method and path under /api | Request | Response data |
|---|---|---|
| POST /skill-gap/analyze | JSON: `learner_id`, optional `role_id`, `language` (`en`\|`kn`), `skill_weights` | `confirmed_readiness`, `provisional_readiness`, per-skill gaps, `recommended_learning_sequence`, `dashboard` |
| GET /learners/{id}/role-matches | Query: `sort_by` (`confirmed_readiness`\|`fewest_remaining`\|`lowest_effort`\|`interest_match`), `language` | Ranked readiness across all 8 organizer roles |
| GET /skills/{id}/prerequisites | None | Direct/transitive prerequisites, `ordered_learning_sequence`, and graph nodes/edges |
| POST /roadmaps/generate | JSON: `learner_id`, optional `role_id`, `weekly_hours` (1..60), `language`, `skill_weights` | 201 with `roadmap_id`, `version`, `weeks`, `ordered_skills`, `rag_context` |
| GET /roadmaps/{id} | Query: `learner_id` | Stored roadmap, `weeks`, and `progress` |
| GET /learners/{id}/roadmaps | None | Historical roadmap versions for the mock learner |
| PATCH /roadmaps/{id}/progress | JSON: `learner_id`, `activity_id`, `status` (`started`\|`completed`) | Updates activity completion without altering demonstrated proficiency |
| POST /roadmaps/{id}/recalculate | JSON: `learner_id`, optional `role_id`, `weekly_hours`, `language` | Creates new roadmap version preserving completed activities and skipping satisfied skills |
| GET /learners/{id}/readiness-history | None | Chronological `confirmed_readiness` and `provisional_readiness` snapshots |

### Recorded Phase 4 examples

POST /api/skill-gap/analyze

~~~json
{"learner_id":"L030","role_id":"J01"}
~~~

Response (`200 OK`):

~~~json
{"data":{"confirmed_readiness":0.0,"evidence_completeness_pct":0.0,"learner_id":"L030","metric_name":"Beyond Binary Readiness Estimate","provisional_readiness":0.0,"recommended_learning_sequence":["S01","S04","S05","S06","S07","S18","S32"],"requirements_satisfied":0,"total_requirements":7}}
~~~

## Implemented Digital Credentials & Public Verification Endpoints (Phase 5)

Issuance and learner passport routes are restricted to synthetic mock learners (`is_mock = true`). Public verification (`GET /api/verify/{id}`, `POST /api/verify`, `GET /api/issuer/public-keys`) is anonymous and rate-limited (`60/min`). Revocation requires `X-Issuer-Admin-Token`.

| Method and path under /api | Request | Response data |
|---|---|---|
| GET /credentials/eligibility/{learner_id} | None | Per-skill eligibility, confirmed evidence counts, and missing requirements |
| POST /credentials/issue | JSON: `learner_id`, `skill_id`, optional `expires_in_days`, `public_share_enabled` | 201 (or 200 if duplicate) with `credential_id`, `verification_url`, `signed_credential`, `printable_card` |
| GET /learners/{id}/credentials | None | Digital skill passport (`verified_credentials`, `demonstrated_awaiting_eligibility`, `provisional_assessments`, `unverified_resume_claims`, `rag_context`) |
| GET /credentials/{id}/download | None | Downloadable signed JSON (`Content-Disposition: attachment`) |
| GET /credentials/{id}/qr | Query: `format` (`png`\|`svg`) | High-contrast QR image encoding public verification URL |
| GET /verify/{id} | None | Public verification status (`valid_and_active`, `revoked`, `not_registered`, etc.) |
| POST /verify | JSON: full signed credential | Independent verification of signature, schema, issuer key, expiration, and registry |
| GET /issuer/public-keys | None | Active recognized issuer Ed25519 public keys |
| POST /credentials/{id}/revoke | Header: `X-Issuer-Admin-Token`; JSON: `reason` | Marks credential revoked in registry |

### Recorded Phase 5 examples

GET /api/verify/CRED-2c8eca0a6f0de8a4

~~~json
{"data":{"credential_id":"CRED-2c8eca0a6f0de8a4","evidence_count":2,"issued_at":"2026-12-19T21:32:00+00:00","issuer_id":"beyond-binary-issuer","learner_id":"L050","proficiency_level":2,"public_key_id":"bb-issuer-ed25519-v1","signature_valid":true,"skill_id":"S01","skill_name":"Python","status":"valid_and_active","valid":true}}
~~~

## Implemented Recruitment, Matching & Skill Demand Endpoints (Phase 6)

All recruitment data is explicitly labeled fictional demonstration data (`is_fictional_demo: true`). Candidate discovery respects learner sharing consent (`discoverable`) and supports blind-review mode (`blind_review=true`).

| Method and path under /api | Purpose |
|---|---|
| GET /jobs | List/filter fictional job postings (`role_id`, `skill_id`, `location`, `work_mode`, `employment_type`, `status`, `q`) |
| POST /jobs | Create a job posting for an existing mock recruiter |
| GET /jobs/{id} | Retrieve posting details and requirements |
| PATCH /jobs/{id} | Edit posting (owning recruiter only) |
| DELETE /jobs/{id} | Archive posting (owning recruiter only) |
| GET /jobs/{id}/candidates | Ranked consenting candidates (`blind_review`, `active_credentials_only`, `min_score`) |
| POST /recruiters/search | Inverted-index multi-skill candidate search |
| POST /recruiters/query | Parse NL query or organizer query ID (`Q1`–`Q6`) into validated structured filters |
| GET /learners/{id}/job-matches | Learner-side ranked job compatibility |
| POST /jobs/{id}/apply | Submit job application (duplicate-protected) |
| GET /learners/{id}/applications | Retrieve learner application history |
| PATCH /applications/{id} | Update status (recruiter) or withdraw (learner) |
| GET / POST /recruiters/{id}/shortlist | Retrieve or add shortlisted candidates |
| DELETE /recruiters/{id}/shortlist/{entry_id} | Remove candidate from shortlist |
| GET /analytics/skill-demand | Distinct-organization skill demand across all 32 skills |
| GET /analytics/skill-demand/{skill_id} | Demand & supply detail for one skill |
| PATCH /learners/{id}/sharing-preferences | Update learner `discoverable`, `blind_review`, and work preferences |

### Recorded Phase 6 examples

GET /api/analytics/skill-demand

~~~json
{"data":{"active_organizations_count":6,"active_postings_count":12,"scope":"demonstration_platform_demand","skills":[{"demand_score":50.0,"distinct_organizations_requiring":3,"skill_id":"S01"},{"demand_score":50.0,"distinct_organizations_requiring":3,"skill_id":"S05"}]}}
~~~

## Implemented RAG & Multilingual Career Assistant Endpoints (Phase 7)

Chat sessions are restricted to synthetic mock learners (`is_mock = true`) with ownership enforcement. Index rebuilding requires `X-Issuer-Admin-Token`. Rate limit on chat endpoints is 30 requests/minute per IP.

| Method and path under /api | Purpose |
|---|---|
| GET /chat/status | AI generation, embedding, and retrieval availability |
| POST /chat/sessions | Create conversation session (`learner_id`, `title`, `language`, `include_personal_context`) |
| GET /chat/sessions?learner_id=... | List authorized learner conversations |
| GET /chat/sessions/{id}?learner_id=... | Retrieve conversation message history & citations |
| POST /chat/sessions/{id}/message | Retrieve context, run safety guardrails, generate grounded response with citations |
| DELETE /chat/sessions/{id}?learner_id=... | Delete conversation and messages |
| GET /rag/status | Safe knowledge index metadata (`documents_count`, `chunks_count`, `embedded_chunks_count`) |
| POST /rag/reindex | Protected admin incremental knowledge index rebuild |

### Recorded Phase 7 examples

GET /api/chat/status

~~~json
{"data":{"embedding_provider":{"configured":false,"embedding_model":null,"provider":null},"generation_provider":{"configured":false,"generation_model":null,"provider":null},"live_ai_generation_status":"pending_api_key_configuration","live_embedding_status":"pending_api_key_configuration","retrieval_mode":"lexical_tfidf_fallback"}}
~~~

## Implemented Auth, RBAC & CEO Admin Endpoints (Phase 9)

All `/api/admin/*` endpoints require a verified Supabase Bearer JWT with server-managed `role=admin` **and** MFA assurance `aal2`. Rate limit is 40 requests/minute per IP.

| Method and path under /api | Access | Purpose |
|---|---|---|
| POST /auth/validate-registration | Public | Strict validation (`email-validator`, 12+ char passphrase, privacy consent, blocks self-assigned `admin`) |
| POST /auth/session-event | Authenticated | Deduplicated login/access/logout event recording |
| GET /admin/overview | Admin (`aal2`) | Real account metrics, DAU/MAU, platform activity, AI status, DB health |
| GET /admin/users | Admin (`aal2`) | Search, paginate, and filter accounts |
| PATCH /admin/users/{user_id} | Admin (`aal2`) | Suspend/restore/approve recruiter/update role (protects final active admin + logs audit record) |
| GET /admin/activity | Admin (`aal2`) | Recent registration & login activity feed (protected 30s polling) |
| GET /admin/audit-logs | Admin (`aal2`) | Immutable administrative audit logs |

## Proposed interfaces for later phases

These routes are design contracts. Clients can use fixtures during parallel development. IDs are opaque strings unless the catalog format above applies. All request bodies are JSON except the upload. Successful creations return 201 and other successful calls return 200, wrapped in data. Collection routes use the catalog pagination envelope. Language values for application-generated content are en or kn. Times are UTC ISO 8601. Amounts are integer INR per year.

| Method and path under /api | Access | Request body or query | Response data |
|---|---|---|---|
| POST /auth/register | Public | email, password, role (learner or recruiter) | user_id, role |
| POST /auth/login | Public | email, password | access_token, expires_at, role |
| POST /resumes | Learner | multipart file (PDF or DOCX) | resume_id, extracted_skills [{skill_id, excerpt}], parser_version |
| POST /ats | Resume owner or authorized recruiter | resume_id, posting_id | score (0..100), components [{criterion,weight,points,reason}], missing_skills |
| POST /assessments | Learner | skill_id, language | session_id, item {id,prompt,format}, expires_at |
| POST /assessments/{id}/attempts | Session owner | item_id, response, client_attempt_id | attempt_id, next_item (nullable), complete |
| POST /attempts/{id}/evaluation | Internal evaluator | rubric_version | feedback_id, criteria [{criterion,score,reason}], evidence_ids, evaluator_version |
| GET /me/gaps | Learner | role_id query | skills [{skill_id,required_level,evidenced_level,gap,evidence_ids}] |
| POST /me/roadmaps | Learner | role_id, hours_per_week, language | roadmap_id, weeks [{week,skill_ids,tasks,resource_ids}] |
| POST /credentials | Authorized issuer | evidence_ids | credential_id, signed_payload, signature, key_id, verification_url, qr_url |
| GET /verify/{credential_id} | Public | None | status (valid, revoked or invalid), disclosed_skills, issuer, issued_at, key_id |
| POST /postings | Recruiter | role_id, title, salary_min, salary_max, requirements [{skill_id,min_level}] | posting_id, role_id, title, salary_min, salary_max, requirements |
| GET /postings | Public | skill_id, salary_min, salary_max, pagination | Array of postings matching skills and overlapping salary range |
| GET /postings/{id}/candidates | Posting owner | Pagination | Array of consenting candidate IDs, matched skills with evidence IDs, unmet requirements |
| GET /analytics/skill-demand | Public | Optional role_id | skills [{skill_id,posting_count,employer_count}], as_of |
| GET /me/progress | Learner | Optional skill_id | events [{skill_id,level,observed_at,evidence_id,explanation}] |
| POST /knowledge/documents | Admin | source_type, source_id (allowlisted catalog record), language | document_id, chunk_count, embedding_version |
| POST /chats | Authenticated | language, include_my_context (boolean) | session_id |
| POST /chats/{id}/messages | Session owner | message, client_message_id | message_id, answer, citations [{document_id,chunk_id,title}], grounded |
| GET /chats/{id}/messages | Session owner | Pagination | Array of message_id, role, text, citations, created_at |

Protected calls use Authorization: Bearer <access_token>. The server derives identity from the token. Learners control access to resume analyses and candidate discovery. Recruiters retain the hiring decision. Auth errors use 401 for invalid sessions and 403 for insufficient permission. Invalid fields use 400, missing objects 404, conflicting submissions 409, oversized files 413, unsupported formats 415, throttling 429 and unavailable model services 503. A retried client_attempt_id or client_message_id with identical contents returns the prior result. Conflicting contents return 409. Assessment items and evaluation responses omit scoring keys and reference texts.
