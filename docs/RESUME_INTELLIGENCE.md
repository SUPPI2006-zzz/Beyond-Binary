# Resume Intelligence, ATS Analysis & Skill Extraction

Beyond Binary Phase 2 adds an offline-capable, explainable, and fairness-aware resume analysis engine designed for low-bandwidth devices and bilingual (English and Kannada) learners.

## 1. Document Extraction

Supported inputs:
- **PDF** (`pypdf`): Validates the `%PDF` header, rejects encrypted or corrupted files, and detects scanned image-only PDFs with no selectable text.
- **DOCX** (`python-docx`): Extracts paragraphs and table cells while cleaning up temporary files immediately in a `finally` block.
- **TXT**: Decodes UTF-8 (with `utf-8-sig`, `cp1252`, and `latin-1` fallbacks) and rejects binary/null-byte files.
- **Direct text input**: Designed for learners on low-end phones or unstable connections, avoiding file upload overhead.

Safety and size controls:
- Maximum upload size: **5 MB** (`413 Payload Too Large` if exceeded).
- Allowed extensions: `.pdf`, `.docx`, `.txt` (`415 Unsupported Media Type` otherwise).
- Filenames are sanitized via `secure_filename`; no macros, scripts, or embedded executables are ever run.
- Raw uploaded files are not retained; only a SHA-256 `document_fingerprint` and PII-redacted structured sections are stored.

## 2. Skill Normalization & Data Structures

- **32-Skill Taxonomy**: Loaded into a Python `dict` (`skill_id -> skill metadata`) for O(1) lookup.
- **Deduplication**: A `set` of matched `skill_id`s guarantees each skill appears at most once per analysis, enforced at the database level by `UNIQUE (resume_id, skill_id)`.
- **Word-Boundary & Case-Insensitive Matching**:
  - English terms use ASCII boundary assertions (`(?<![A-Za-z0-9_])term(?![A-Za-z0-9_])`) so **Java** never false-matches **JavaScript** (`S02`).
  - Kannada terms use Unicode punctuation/whitespace boundaries so Kannada vowel signs and combining marks are preserved.
  - Context-aware patterns (such as `.py` file references or OpenAPI/Swagger mentions) capture implicit skill signals.
- **Unverified Status**: Every extracted skill is labeled `resume_claimed`. A resume mention never grants demonstrated proficiency or a verified credential.

## 3. Explainable ATS Scoring Formula

This is **Beyond Binary's resume compatibility metric**, not an official or industry-standard ATS score. All weights are configurable (default total = 100):

| Component | Max Score | Calculation |
|---|---:|---|
| Required skill coverage | 50 | `(matched_required_skills / total_required_skills) * 50` |
| Project & experience relevance | 20 | Presence of project/experience sections (50%) + role skill overlap in those sections (50%) |
| Resume structure & readability | 15 | Core sections detected (60%) + readable word count (25%) + bullet formatting (15%) |
| Evidence of accomplishments | 10 | Action verbs (50%) + measurable outcome indicators such as percentages/counts (50%) |
| Role-specific terminology | 5 | Overlap with domain terms from the target job role title and description |

For multi-role comparison across all 8 organizer roles (`J01`–`J08`), roles are ranked deterministically by `(-overall_score, -matched_skill_count, role_id)`.

## 4. Actionable Recommendations

An offline `RuleBasedRecommendationProvider` generates concrete, non-fabricating suggestions (in English or Kannada) for missing required skills, unsupported skill claims lacking project examples, missing testing/debugging evidence, and missing measurable outcomes. An abstract `AIRecommendationProvider` interface is prepared for optional AI personalization in later phases.

## 5. Fairness & Privacy Protections

- **Fairness**: Scoring never inspects or penalizes name, gender, age, college name/tier, marks/CGPA, home language, or location. Equivalent resumes with changed personal details receive identical component and total scores.
- **Language Equality**: Kannada resumes and mixed English-Kannada resumes use the exact same scoring rules and are never penalized for language choice.
- **Privacy**: Emails, phone numbers, and URLs are redacted from stored excerpts. Raw resume text is not stored. Access is restricted to the owning synthetic demo learner (`learner_id` ownership check, preparing for JWT auth in later phases).

## 6. Known Limitations

- **Scanned PDFs**: Image-only PDFs without OCR text are rejected with a clear prompt to paste text directly or upload a searchable document (no heavy OCR/ML models are bundled to keep the backend lightweight).
- **Kannada Extraction**: Bilingual alias matching covers core technical terms and section headers in Kannada, while highly idiomatic Kannada phrasing without English or mapped Kannada keywords may have lower recall.
- **Claims vs. Readiness**: Resume compatibility measures keyword and structural alignment only; practical assessments (Phase 3+) are required to verify actual skill proficiency.

## 7. Integration with Later Phases

- **Practical Assessments (Phase 3+)**: Missing and `resume_claimed` skills map directly to recommended learning resources and future practical assessments.
- **RAG Chatbot (Phase 7)**: `backend/services/rag_context.py` provides `build_resume_rag_context()`, returning sanitized, learner-authorized compatibility summaries and role requirements without exposing raw resumes, PII, or assessment keys.
