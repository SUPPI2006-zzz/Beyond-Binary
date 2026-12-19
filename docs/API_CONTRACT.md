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
