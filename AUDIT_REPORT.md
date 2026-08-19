# Sokkary Medical AI System — Audit Report

Date: 19 August 2026

## Architecture review

Sokkary is a three-part system:

- **Frontend:** React + Vite + Tailwind (`sokkary_frontend`)
- **Backend:** FastAPI (`sokkary_backend`) with JWT auth, SQLAlchemy, and role-gated routers
- **AI:** Custom medical RAG (ChromaDB + BGE-M3 + LLM) used by `/chat/query`, with citations and confidence

Local default database is SQLite (`sqlite:///./sokkary.db`). PostgreSQL is supported via `DATABASE_URL`. Tables are created on startup (`Base.metadata.create_all`); there is no Alembic migration set.

## RBAC review

Roles in the database: `patient`, `doctor`, `caregiver`, `admin`, `super_admin`.

JWT includes `sub` (user id) and `role`. Authorization is enforced from the **database role** on every request, not from the JWT role claim alone.

Public registration always creates a **patient**. Doctor / caregiver / admin must be assigned by Super Admin (`PUT /admin/users/{id}/role`).

Admin no longer inherits patient/doctor/caregiver APIs. Super Admin remains break-glass on the backend.

Unauthorized frontend routes redirect to that user’s home dashboard, not to `/`.

## Permissions matrix

| Capability | Patient | Doctor | Caregiver | Admin | Super Admin |
|---|---|---|---|---|---|
| Own dashboard | Yes | Yes | Yes | Admin dashboard | Yes |
| Clinical chat `/chat/query` | Yes | No | No | No | Yes (break-glass) |
| AI assistant `/chat/simple` (auth required) | Yes | Yes | Yes | Yes | Yes |
| Glucose / meals / reminders / reports | Yes | No | No | No | Yes |
| Linked patients / escalations | No | Linked only | Emergency alerts for assigned patients | No | Yes |
| Admin users / analytics | No | No | No | Yes | Yes |
| Change roles / audit logs / system settings | No | No | No | No | Yes |
| Judge Mode traces | Own messages | Linked patients | No | No | Yes |

## Dashboard implementation

Role-specific dashboards:

- **Patient** (`/home`): welcome, AI shortcut, health overview, medications, appointments (appointment reminders), conversations, notifications
- **Doctor** (`/doctor`): stats, patient list, escalations, AI assistant shortcut, notifications
- **Caregiver** (`/caregiver`): assigned patients, status, alerts, AI assistant, notes panel
- **Admin** (`/admin`): user/doctor/patient/caregiver counts, API health, KB stats, recent audit activity (super_admin)

New APIs:

- `GET /dashboard/patient`
- `GET /dashboard/doctor`
- `GET /dashboard/caregiver`

## APIs verified (focused suite)

Covered in `test_dashboard_rbac.py` (in-memory SQLite, no RAG load):

- Login / JWT
- Register privilege-escalation block
- Dashboard isolation per role
- Admin analytics access
- Super-admin-only role change

Full `test_system_e2e_audit.py` was **not** re-run to completion: it deletes all users in the local DB and loads the RAG stack on startup (long-running).

## Files modified / added

Backend: `app/deps.py`, `app/schemas.py`, `app/main.py`, `app/routers/chat.py`, `app/routers/dashboard.py` (new)

Frontend: `App.jsx`, `ProtectedRoute.jsx`, `Sidebar.jsx`, `BottomNav.jsx`, `Login.jsx`, `Register.jsx`, `Home.jsx`, `DoctorDashboard.jsx`, `CaregiverView.jsx`, `AdminDashboard.jsx` (new), API client, i18n, shared UI components, `utils/roles.js`

Tests: `test_dashboard_rbac.py` (new)

## Bugs fixed

- Admin inherited patient/doctor/caregiver APIs
- Missing admin UI despite admin backend
- Dashboards were thin / incomplete
- Cross-role nav leakage (sidebar was patient-centric)
- Unauthorized users redirected to landing
- Register UI implied users could pick doctor/caregiver (backend ignored it)
- Unauthenticated `/chat/simple` and `/chat/stream`
- SQLAlchemy `ReminderOut(**__dict__)` and PostgreSQL-unsafe `GROUP BY`

## Remaining issues

- No dedicated appointments table; “upcoming appointments” maps to reminder type `Appointment`
- Caregiver notes are UI-only (no notes table)
- `/chat/simple` is authenticated but not patient-profile-grounded (demo assistant)
- Full e2e RAG audit should be run in an isolated DB, not against local data
- `create_all` is not a production migration strategy
- Default `SECRET_KEY` must be changed before any real deployment
- Password policy is still a 6-character minimum

## Security improvements

- Strict `require_role` (no admin role inheritance)
- Auth required on simple/stream chat
- Public registration always patient; UI no longer offers privileged roles
- Route guards redirect to role home
- Existing BOLA/IDOR checks on escalations and judge traces retained

## Performance

- Dashboard summaries use bounded queries (limit 5–10)
- Conversation counts avoid fragile grouped joins
- RAG still loads once at backend startup (unchanged)

## Scores

- **Production readiness: 68 / 100** — solid RBAC and API shape; needs migrations, stronger secrets, PostgreSQL hardening, and a full isolated e2e RAG run
- **Hackathon readiness: 88 / 100** — role dashboards, nav, JWT, and demo AI path are in place for judging

## What is required to run the full stack

1. Python backend deps (`sokkary_backend/requirements.txt`)
2. Frontend deps (`npm install` in `sokkary_frontend`)
3. `SECRET_KEY`, optional `GROQ_API_KEY` / `GEMINI_API_KEY` / `OPENAI_API_KEY`
4. Chroma path + BGE-M3 index (`SOKKARY_CHROMA_PATH`)
5. For PostgreSQL: a reachable `DATABASE_URL`
