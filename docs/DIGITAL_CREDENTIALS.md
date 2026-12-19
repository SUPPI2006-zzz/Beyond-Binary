# Digital Skill Passport & Ed25519 Credential Verification (Phase 5)

Beyond Binary Phase 5 issues portable, tamper-resistant digital skill credentials backed by demonstrated assessment evidence and Ed25519 digital signatures.

## 1. Hashing vs. Digital Signatures

- **SHA-256 Hashing**: Produces a deterministic fingerprint (`evidence_digest`) of the underlying evidence IDs and level. Anyone can compute a hash, so a hash alone detects accidental changes but cannot prove *who* created it.
- **Ed25519 Digital Signatures**: Uses an asymmetric keypair (`cryptography`). Only the Beyond Binary backend holds the **private key** to sign canonical credential bytes; any employer or verifier can use the **public key** to verify both **integrity** (zero tampering) and **authenticity** (issued by Beyond Binary).
- **Why Ed25519**: Fast signing/verification (~4 ms end-to-end HTTP verification), compact 64-byte signatures, deterministic signing, and strong modern security without heavy key sizes.

## 2. Eligibility Rules

A credential is issued **only** when confirmed assessment evidence satisfies:
- `confirmed_level >= 1`
- `confirmed_evidence_count >= 2` (a single item never qualifies)
- `confidence >= 0.65`
- `review_status == "evaluated"` (excludes resume claims, completed learning resources, ATS scores, and provisional fallback assessments)
- No unresolved `pending_review` integrity flags on the supporting sessions.

## 3. Signing & Verification Workflows

1. **Signing**: Canonical JSON (`sort_keys=True`, compact separators) of immutable fields (`bb-cred-v1.0`) is signed with Ed25519 (`sign_payload`). Revocation status is stored separately in `credential_verification`, never inside the signed payload.
2. **Verification**: `verify_submitted_credential` validates structure, `schema_version`, trusted `public_key_id` registry (never trusting a key embedded in the credential), Ed25519 signature, `expires_at`, and `credential_verification` revocation status.
3. **Verification Outcomes**: `valid_and_active`, `invalid_signature`, `unknown_issuer`, `unsupported_schema`, `malformed_credential`, `expired`, `revoked`, `not_registered`, `signature_valid_revocation_unavailable`.

## 4. Key Persistence, Rotation & Revocation

- Keys are loaded from `ISSUER_PRIVATE_KEY_PEM` or `ISSUER_PRIVATE_KEY_PATH` (`database/issuer_ed25519_private.pem`, gitignored). Local development keys can be generated with `python -m backend.scripts.generate_issuer_keys` and persist across server restarts.
- **Private keys never leave the backend** (excluded from APIs, downloads, logs, RAG, and GitHub).
- **Revocation**: `POST /api/credentials/{id}/revoke` requires `X-Issuer-Admin-Token` and marks the registry entry `revoked=true` with timestamp and reason while keeping the cryptographic signature intact.

## 5. QR Verification, Privacy & Limitations

- QR codes (`qrcode`, 570-byte PNG or SVG) encode `{APP_PUBLIC_URL}/verify/{credential_id}` alongside accessible text URLs and JSON downloads.
- Public verification excludes raw resumes, private answers, PII, gender, college tier, and marks.
- **Limitation**: A valid signature confirms data integrity and issuer authenticity; it does not independently prove that the underlying assessment process was infallible. QR scanning was verified via PNG/SVG generation and byte inspection (no external camera decoder was run in this environment).
