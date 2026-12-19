# Authentication, RBAC & MFA (Phase 9)

Beyond Binary uses **Supabase Auth** (`@supabase/supabase-js`) on the frontend and strict **PyJWT** verification (`backend/middleware/auth.py`) on the Flask backend.

## 1. Registration & Password Policy
- Validated server-side at `POST /api/auth/validate-registration` using `email-validator` (supporting international domains).
- Minimum password length: **12 characters**, supporting spaces, Unicode passphrases, and password managers.
- Public signup only allows `learner` or `recruiter` (never `admin`).
- Mandatory email confirmation and custom SMTP are required for external users.

## 2. Backend JWT Verification
- Verifies cryptographic signature via `SUPABASE_JWKS_URL` (`RS256`/`ES256`) or explicitly configured `SUPABASE_JWT_SECRET` (`HS256`).
- Rejects unsigned tokens, algorithm substitution, wrong `iss`/`aud`, expired tokens, and missing `sub`.
- Reads trusted roles strictly from server-managed `account_statuses` (never trusting editable `user_metadata.role`).
- Suspended accounts are rejected immediately with `403 Forbidden`.

## 3. Administrator MFA (`aal2`) & Provisioning
- Every `/api/admin/*` route enforces `@require_role("admin", require_mfa=True)`, requiring a verified TOTP `aal2` claim.
- Never auto-assign admin privilege to the first user. Provision the owner via Supabase dashboard + a protected SQL insert into `account_statuses` with `role='admin'`.
