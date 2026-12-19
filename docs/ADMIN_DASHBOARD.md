# CEO Control Panel & Audit Logging (Phase 9)

Route: `/admin` ([AdminPage.jsx](file:///e:/PROJECTS/IIIT%20HACKATHON/frontend/src/pages/AdminPage.jsx)) backed by `backend/routes/admin_auth.py`.

## Endpoints (all require `role=admin` + MFA `aal2`)
- `GET /api/admin/overview` — Total real accounts, verified/unverified, suspended, role breakdown, 24h signups, DAU (24h), MAU (30d), plus separated platform activity (assessments, skills, roadmaps, credentials, demo orgs/postings/apps, AI status, DB health).
- `GET /api/admin/users` — Search, role filter, status filter.
- `PATCH /api/admin/users/<user_id>` — Suspend, restore, approve recruiter, or update role. Prevents suspending/demoting the final active administrator (`409`).
- `GET /api/admin/activity` — Deduplicated registration & login event feed (protected 30s polling).
- `GET /api/admin/audit-logs` — Immutable administrative audit trail (`actor_id`, `action`, `target_id`, `outcome`, `correlation_id`, minimal context).

**Active User Definition**: Distinct authenticated user with at least one successful `successful_login` or `first_app_access` event in the time window (24h for DAU, 30d for MAU).
