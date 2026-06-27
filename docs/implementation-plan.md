# College Portal — Complete Implementation Plan

> Step-by-step build guide derived from [college_portel.md](../college_portel.md).  
> **Stack:** React → Vercel · FastAPI → Render · PostgreSQL → Neon · Images → Cloudinary · Push → Firebase FCM  
> **Timeline:** ~11 weeks (Backend 6 · Frontend 5)  
> **Pattern:** Router → Service → Database

---

## Table of Contents

1. [Architecture Overview](#1-architecture-overview)
2. [Prerequisites — One-Time Account Setup](#2-prerequisites--one-time-account-setup)
3. [Phase 0 — Base Setup (Sprint 0)](#3-phase-0--base-setup-sprint-0)
4. [Phase 1 — Backend (Weeks 1–6)](#4-phase-1--backend-weeks-16)
5. [Phase 2 — Frontend (Weeks 7–11)](#5-phase-2--frontend-weeks-711)
6. [Phase 3 — Production Deployment](#6-phase-3--production-deployment)
7. [Phase 4 — CI/CD & Quality Gates](#7-phase-4--cicd--quality-gates)
8. [End-to-End Verification Checklist](#8-end-to-end-verification-checklist)
9. [Weekly Milestone Summary](#9-weekly-milestone-summary)
10. [Quick Reference](#10-quick-reference)

---

## 1. Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                     Browser (HTTPS)                              │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│  Frontend — React 18 + TypeScript + Vite                        │
│  Hosted on: Vercel (Free Hobby tier)                            │
│  • Role-based SPA routes                                         │
│  • TanStack Query + Axios                                        │
│  • Google / Apple OAuth (client-side ID tokens)                  │
│  • Firebase JS SDK (FCM web push)                                │
└───────────────────────────┬─────────────────────────────────────┘
                            │ HTTPS + JWT Bearer
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│  Backend — FastAPI + SQLAlchemy 2.0 Async                       │
│  Hosted on: Render (Free web service, Docker)                   │
│  • Router → Service → DB                                         │
│  • JWT auth + RBAC (admin, professor, student)                   │
│  • OAuth token verify (Google + Apple)                           │
│  • Cloudinary uploads · Firebase Admin push                      │
└───────┬─────────────────┬──────────────────┬────────────────────┘
        │                 │                  │
        ▼                 ▼                  ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────────┐
│ Neon         │  │ Cloudinary   │  │ Firebase FCM     │
│ PostgreSQL   │  │ (avatars)    │  │ (push notify)    │
│ (Free tier)  │  │ (Free tier)  │  │ (Spark free)     │
└──────────────┘  └──────────────┘  └──────────────────┘
```

### Roles & Features

| Role | Capabilities |
|------|--------------|
| **Admin** | User CRUD, departments, courses, enrollments, view all attendance/marks |
| **Professor** | Mark entry, attendance for assigned courses |
| **Student** | Own profile, marks, attendance, notifications, avatar upload |

### What Is Out of Scope (MVP)

Redis, Celery, read replicas, payment/fees, Google Calendar sync, S3 presigned URLs, Terraform/Kubernetes.

---

## 2. Prerequisites — One-Time Account Setup

Complete these **before Week 2** (auth) and **before Week 5** (notifications). Local dev works without them initially.

### Step 2.1 — Development Tools

| Tool | Version | Purpose |
|------|---------|---------|
| Python | 3.12+ | Backend |
| Node.js | 20 LTS | Frontend |
| Docker Desktop | Latest | Local Postgres, Redis, LocalStack |
| [just](https://github.com/casey/just) | Latest | Dev commands |
| [uv](https://docs.astral.sh/uv/) | Latest | Python package manager |
| Git | Latest | Version control |

### Step 2.2 — GitHub Repository

1. Create a GitHub repo (public recommended for free CI minutes).
2. Push the monorepo with `backend/` and (later) `frontend/` folders.
3. Enable branch protection on `main` (optional but recommended).

### Step 2.3 — Neon PostgreSQL (Production Database)

1. Sign up at [neon.tech](https://neon.tech).
2. Create project: `college-portal`.
3. Create database: `college_portal`.
4. Copy **pooled connection string** (for Render + asyncpg):
   ```
   postgresql+asyncpg://user:pass@ep-xxx.region.aws.neon.tech/neondb?sslmode=require
   ```
5. Save for Render env vars (Phase 3). **Do not commit.**

### Step 2.4 — Cloudinary (Production Images)

1. Sign up at [cloudinary.com](https://cloudinary.com).
2. Dashboard → copy:
   - `CLOUDINARY_CLOUD_NAME`
   - `CLOUDINARY_API_KEY`
   - `CLOUDINARY_API_SECRET`
3. Free tier: ~25 credits/month — sufficient for profile avatars.

### Step 2.5 — Google OAuth (Sign-In)

1. [Google Cloud Console](https://console.cloud.google.com/) → New project.
2. APIs & Services → OAuth consent screen → External → configure.
3. Credentials → Create OAuth 2.0 Client ID → **Web application**.
4. Authorized JavaScript origins:
   - `http://localhost:5173`
   - `https://your-app.vercel.app` (add after Vercel deploy)
5. Copy `GOOGLE_CLIENT_ID` → backend + frontend env.

### Step 2.6 — Apple Sign In (Optional but in spec)

1. [Apple Developer](https://developer.apple.com/) account.
2. Identifiers → Services ID for web Sign in with Apple.
3. Create Sign in with Apple key (.p8) → note Key ID, Team ID.
4. Configure redirect URI matching your frontend login page.
5. Env vars: `APPLE_CLIENT_ID`, `APPLE_TEAM_ID`, `APPLE_KEY_ID`, `APPLE_PRIVATE_KEY`.

### Step 2.7 — Firebase FCM (Push Notifications)

1. [Firebase Console](https://console.firebase.google.com/) → New project.
2. Add **Web app** → copy config (`apiKey`, `authDomain`, `projectId`, etc.).
3. Project Settings → Cloud Messaging → Web Push certificates → generate **VAPID key**.
4. Project Settings → Service Accounts → Generate new private key (JSON).
5. Backend: paste JSON as `FIREBASE_CREDENTIALS_JSON` (single line on Render).
6. Frontend: `VITE_FIREBASE_*` vars + `firebase-messaging-sw.js`.

### Step 2.8 — Render (Backend Hosting)

1. Sign up at [render.com](https://render.com) with GitHub.
2. Do not create service yet — wait until backend is deploy-ready (Week 6).

### Step 2.9 — Vercel (Frontend Hosting)

1. Sign up at [vercel.com](https://vercel.com) with GitHub.
2. Do not create project yet — wait until frontend shell exists (Week 7).

---

## 3. Phase 0 — Base Setup (Sprint 0)

**Status:** Already scaffolded in this repo. Verify before starting Week 1.

**Reference:** [backend-base-setup.md](./backend-base-setup.md)

### Step 3.1 — Verify Local Environment

```bash
just setup          # first time: .env + infra + venv + migrate
just up-infra       # postgres + redis + localstack
just dev            # API on http://localhost:8000
just health         # expect status: ok
just test           # pytest passes
just lint           # ruff passes
```

### Step 3.2 — Confirm Deliverables Exist

- [ ] `docker-compose.yml` — Postgres, Redis, LocalStack, optional API container
- [ ] `backend/app/main.py` — FastAPI app, CORS, router mount
- [ ] `backend/app/api/v1/health.py` — health endpoint
- [ ] `backend/app/core/config.py` — pydantic-settings (JWT, Cloudinary, OAuth, Firebase)
- [ ] `backend/alembic/` — migration tooling wired
- [ ] `backend/app/integrations/` — stubs for Google, Apple, Firebase, S3, Redis
- [ ] `.github/workflows/ci.yml` — lint job
- [ ] `.env.example` — all env var placeholders

### Step 3.3 — Local vs Production Storage Note

| Environment | File uploads |
|-------------|--------------|
| **Local dev** | LocalStack S3 (`s3_client.py`) — optional for early dev |
| **Production** | Cloudinary (`upload_service.py`) — implement in Week 6 |

When implementing uploads (Week 6), use Cloudinary in production and optionally keep LocalStack for local dev only.

---

## 4. Phase 1 — Backend (Weeks 1–6)

Each week ends with: migration applied, routes testable in Swagger (`/docs`), pytest for critical paths.

---

### Week 1 — Foundation: Users, Roles, Database Core

**Goal:** First real migration; user model; auth dependencies skeleton.

#### Step 1.1 — Core Constants & Security

**Files to create/edit:**

| File | Action |
|------|--------|
| `backend/app/core/constants.py` | Add `UserRole` enum: `admin`, `professor`, `student` |
| `backend/app/core/security.py` | JWT encode/decode, bcrypt hash/verify |
| `backend/app/core/exceptions.py` | HTTP-friendly error helpers |

**Security implementation checklist:**

- [ ] `hash_password(plain: str) -> str` using bcrypt
- [ ] `verify_password(plain, hashed) -> bool`
- [ ] `create_access_token(user_id, role, expires_minutes=15) -> str`
- [ ] `create_refresh_token(user_id, expires_days=7) -> str`
- [ ] `decode_token(token: str) -> dict` with expiry validation

#### Step 1.2 — SQLAlchemy Models

**Files to create:**

| File | Tables |
|------|--------|
| `backend/app/models/user.py` | `roles`, `users` |
| `backend/app/models/__init__.py` | Import all models for Alembic |

**`roles` table:**

- `id` (PK), `name` (unique: admin, student, professor)

**`users` table:**

- `id` (UUID PK), `email` (unique), `password_hash` (nullable for OAuth-only)
- `role_id` (FK → roles), `department_id` (FK, nullable until Week 3)
- `is_active`, `created_at`, `updated_at`

#### Step 1.3 — Pydantic Schemas

| File | Schemas |
|------|---------|
| `backend/app/schemas/user.py` | `UserRead`, `UserCreate`, `UserUpdate` |
| `backend/app/schemas/auth.py` | `LoginRequest`, `TokenResponse`, `RefreshRequest` |

#### Step 1.4 — Auth Dependencies

**File:** `backend/app/api/deps.py`

- [ ] `get_current_user(db, token) -> User` — decode JWT, load user from DB
- [ ] `require_role(*roles: UserRole)` — factory returning FastAPI dependency
- [ ] Handle 401 (invalid/expired token), 403 (wrong role)

#### Step 1.5 — First Migration & Seed

```bash
just db-migrate "add roles and users"
just db-upgrade
```

**Seed script** (CLI or Alembic data migration):

- Insert 3 roles: admin, professor, student
- Insert default admin: `admin@college.edu` / known dev password

#### Step 1.6 — Stub Route Files (Empty Routers)

Create and mount in `backend/app/api/v1/router.py`:

- `auth.py`, `users.py`, `departments.py`, `courses.py`, `attendance.py`, `marks.py`, `profiles.py`, `notifications.py`, `uploads.py`

#### Week 1 Verification

- [ ] `just db-current` shows migration applied
- [ ] Admin user exists in DB
- [ ] `/docs` loads with all router tags (even if empty)
- [ ] `require_role` unit test or integration stub passes

---

### Week 2 — Authentication (Email + OAuth + JWT)

**Goal:** Full login flows; refresh; logout; RBAC working.

#### Step 2.1 — OAuth Models & Migration

**File:** `backend/app/models/user.py` (or separate `oauth.py`)

**`oauth_accounts` table:**

- `id`, `user_id` (FK), `provider` (enum: google, apple)
- `provider_user_id`, `created_at`
- Unique `(provider, provider_user_id)`

**`refresh_tokens` table (optional but recommended):**

- `id`, `user_id`, `token_hash`, `expires_at`, `revoked_at`, `created_at`

```bash
just db-migrate "add oauth accounts and refresh tokens"
just db-upgrade
```

#### Step 2.2 — OAuth Integrations (Replace Stubs)

| File | Implementation |
|------|----------------|
| `backend/app/integrations/google_oauth.py` | `verify_id_token()` via `google-auth` — verify `aud`, `iss`, `exp`, email |
| `backend/app/integrations/apple_oauth.py` | Fetch Apple JWKS, verify identity token |

#### Step 2.3 — Auth Service

**File:** `backend/app/services/auth_service.py`

| Function | Behavior |
|----------|----------|
| `authenticate(db, email, password)` | Lookup user, verify bcrypt, return user or raise 401 |
| `issue_tokens(db, user)` | Create access + refresh JWT; store refresh hash in DB |
| `refresh_tokens(db, refresh_token)` | Validate, rotate, return new pair |
| `logout(db, user, refresh_token)` | Revoke refresh token row |
| `get_user_from_token(db, token)` | Used by `get_current_user` dependency |

**File:** `backend/app/services/oauth_service.py`

| Function | Behavior |
|----------|----------|
| `login_with_google(db, id_token)` | Verify token → find/create user + oauth_account → issue JWT |
| `login_with_apple(db, id_token, full_name?)` | Verify token → lookup by Apple `sub` or email → issue JWT |

**OAuth rules:**

- Google: require verified email; `aud` must match `GOOGLE_CLIENT_ID`
- Apple: store `provider_user_id` (sub); persist name on first login only
- New OAuth users default to `student` role
- `password_hash` nullable for OAuth-only accounts

#### Step 2.4 — Auth Routes

**File:** `backend/app/api/v1/auth.py`

| Method | Path | Auth | Body |
|--------|------|------|------|
| POST | `/auth/login` | Public | `{ email, password }` |
| POST | `/auth/oauth/google` | Public | `{ id_token }` |
| POST | `/auth/oauth/apple` | Public | `{ id_token, full_name? }` |
| POST | `/auth/refresh` | Public | `{ refresh_token }` |
| POST | `/auth/logout` | Bearer | `{ refresh_token }` |

**Response shape:** `{ access_token, refresh_token, token_type, role, user }`

#### Step 2.5 — Tests

**File:** `backend/tests/test_auth.py`

- [ ] Login with valid credentials → 200 + tokens
- [ ] Login with wrong password → 401
- [ ] Protected route without token → 401
- [ ] Protected route with wrong role → 403
- [ ] Refresh token flow → new access token
- [ ] OAuth routes return 501 or mock verify in CI (google/apple skipped without creds)

#### Week 2 Verification

```bash
just test
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@college.edu","password":"..."}'
```

- [ ] Swagger login flow works
- [ ] JWT attached to subsequent requests via Authorize button

---

### Week 3 — Admin Core: Departments, Courses, Users, Enrollments

**Goal:** Admin can manage organizational structure and enroll students.

#### Step 3.1 — Models & Migration

| Model file | Tables |
|------------|--------|
| `backend/app/models/department.py` | `departments` |
| `backend/app/models/course.py` | `courses`, `enrollments` |
| `backend/app/models/student.py` | `student_profiles` |
| `backend/app/models/professor.py` | `professor_profiles` |

**Key fields:**

- `departments`: `id`, `name`, `code` (unique)
- `courses`: `id`, `department_id`, `professor_id`, `name`, `code`, `semester`
- `student_profiles`: `id`, `user_id`, `roll_number`, `semester`, `avatar_url`, `avatar_public_id`
- `professor_profiles`: `id`, `user_id`, `employee_id`
- `enrollments`: `id`, `student_id`, `course_id`, `academic_year` — unique `(student_id, course_id, academic_year)`

```bash
just db-migrate "add departments courses profiles enrollments"
just db-upgrade
```

#### Step 3.2 — Services

| Service file | Key methods |
|--------------|-------------|
| `department_service.py` | CRUD departments |
| `course_service.py` | CRUD courses; list by professor; list enrolled for student |
| `user_service.py` | Admin CRUD users; create user + profile by role |
| | Enroll / unenroll student in course |

#### Step 3.3 — Schemas

Create matching Pydantic schemas in `backend/app/schemas/` for each entity (Create, Update, Read variants).

#### Step 3.4 — Routes

| Router | Endpoints | Role |
|--------|-----------|------|
| `departments.py` | CRUD `/departments` | Admin |
| `courses.py` | CRUD `/courses` | Admin |
| `courses.py` | GET `/courses/my` | Professor |
| `courses.py` | GET `/courses/enrolled` | Student |
| `courses.py` | POST/DELETE `/courses/{id}/enrollments` | Admin |
| `users.py` | GET/POST/PATCH/DELETE `/users` | Admin |

#### Step 3.5 — Business Rules

- [ ] Creating student user also creates `student_profiles` row
- [ ] Creating professor user also creates `professor_profiles` row
- [ ] Course must reference valid department and professor
- [ ] Enrollment validates student profile exists

#### Week 3 Verification

- [ ] Admin can create department → course → student user → enrollment via Swagger
- [ ] Professor sees only assigned courses at `/courses/my`
- [ ] Student sees enrolled courses at `/courses/enrolled`

---

### Week 4 — Academic Operations: Attendance & Marks

**Goal:** Professors record attendance and marks; students view their own data.

#### Step 4.1 — Models & Migration

| Model file | Tables |
|------------|--------|
| `backend/app/models/attendance.py` | `attendance` |
| `backend/app/models/mark.py` | `marks` |

**`attendance`:**

- `id`, `enrollment_id`, `date`, `status` (present/absent/late)
- Unique `(enrollment_id, date)`

**`marks`:**

- `id`, `enrollment_id`, `exam_type`, `score`, `max_score`, `grade`

```bash
just db-migrate "add attendance and marks"
just db-upgrade
```

#### Step 4.2 — Services

**File:** `backend/app/services/attendance_service.py`

- [ ] `mark_attendance(db, professor, data)` — verify professor owns course
- [ ] `get_attendance_for_course(db, course_id, professor/admin)`
- [ ] `get_my_attendance(db, student)` — filter by student's enrollments

**File:** `backend/app/services/mark_service.py`

- [ ] `create_mark(db, professor, data)` — verify professor teaches course; student enrolled
- [ ] `compute_grade(score, max_score)` — simple letter grade helper
- [ ] `get_marks_for_course(db, course_id)` — professor/admin
- [ ] `get_my_marks(db, student)` — own marks only

**Resource-level security (critical):**

- Never trust client-sent `student_id` on student routes — use `current_user.id`
- Professor routes: verify `course.professor_id == current_user.professor_profile.id`

#### Step 4.3 — Routes

| Method | Path | Role |
|--------|------|------|
| POST | `/attendance` | Professor |
| GET | `/attendance/me` | Student |
| GET | `/attendance/course/{id}` | Admin, Professor |
| POST | `/marks` | Professor |
| GET | `/marks/me` | Student |

#### Step 4.4 — Tests

- [ ] Professor cannot mark attendance for another professor's course (403)
- [ ] Student cannot POST marks (403)
- [ ] Student GET `/marks/me` returns only own marks

#### Week 4 Verification

- [ ] Professor marks attendance → student sees it at `/attendance/me`
- [ ] Professor enters mark → grade computed correctly

---

### Week 5 — Notifications & Firebase FCM

**Goal:** In-app notification feed + push on mark/attendance events.

#### Step 5.1 — Models & Migration

**File:** `backend/app/models/notification.py`

**`notifications` table:**

- `id`, `user_id`, `title`, `message`, `is_read`, `type`, `created_at`

**`fcm_device_tokens` table:**

- `id`, `user_id`, `token` (unique), `device_type`, `last_used_at`, `created_at`

```bash
just db-migrate "add notifications and fcm device tokens"
just db-upgrade
```

#### Step 5.2 — Firebase Integration (Replace Stub)

**File:** `backend/app/integrations/firebase_client.py`

- [ ] `get_firebase_app()` — initialize from `FIREBASE_CREDENTIALS_JSON`
- [ ] `send_push(tokens, title, body, data?)` — `messaging.send_multicast`
- [ ] Skip silently if credentials unset (local dev)

#### Step 5.3 — Notification Service

**File:** `backend/app/services/notification_service.py`

| Function | Behavior |
|----------|----------|
| `notify_user(db, user_id, title, message, type)` | INSERT notification row |
| | SELECT fcm tokens for user |
| | Call `send_push()` (use `asyncio.create_task` to avoid blocking response) |
| `list_notifications(db, user, unread_only?)` | Paginated feed |
| `mark_read(db, user, notification_id)` | Set `is_read = true` |
| `register_device(db, user, token, device_type)` | Upsert token |
| `unregister_device(db, user, token)` | Delete token |

#### Step 5.4 — Notification Triggers

Wire into existing services:

| Event | Call in | Recipient | Example message |
|-------|---------|-----------|-----------------|
| Mark created/updated | `mark_service.create_mark` | Student | "Your CS101 midterm score is published" |
| Marked absent | `attendance_service.mark_attendance` | Student | "Marked absent for CS101 on 2026-06-20" |
| Admin announcement | New admin endpoint (optional) | All / role filter | "Semester registration opens Monday" |

#### Step 5.5 — Routes

| Method | Path | Role |
|--------|------|------|
| GET | `/notifications` | Auth |
| PATCH | `/notifications/{id}/read` | Auth |
| POST | `/notifications/devices` | Auth |
| DELETE | `/notifications/devices/{token}` | Auth |

#### Week 5 Verification

- [ ] Create mark → notification row appears for student
- [ ] With Firebase configured → push received in browser (test after frontend Week 9)
- [ ] Device token register/unregister works

---

### Week 6 — Profiles, Cloudinary Uploads, Backend Deploy Prep

**Goal:** Student profile CRUD, avatar upload via Cloudinary, production-ready backend.

#### Step 6.1 — Profile Service & Routes

**File:** `backend/app/services/profile_service.py`

- [ ] `get_profile(db, student)` — return profile + user email
- [ ] `update_profile(db, student, data)` — update roll_number, semester, etc.

**File:** `backend/app/api/v1/profiles.py`

| Method | Path | Role |
|--------|------|------|
| GET | `/profile` | Student |
| PATCH | `/profile` | Student |

#### Step 6.2 — Cloudinary Upload Service

**Add dependency:** `cloudinary` Python package in `pyproject.toml`

**File:** `backend/app/services/upload_service.py`

```
Flow:
1. Validate file type (image/*) and size (max 2MB)
2. cloudinary.uploader.upload(file, folder="avatars")
3. If existing avatar_public_id → cloudinary.uploader.destroy(old_id)
4. UPDATE student_profiles SET avatar_url, avatar_public_id
5. Return { avatar_url }
```

**File:** `backend/app/api/v1/uploads.py`

| Method | Path | Role |
|--------|------|------|
| POST | `/uploads/avatar` | Student (multipart/form-data) |

**Why backend upload (not browser → Cloudinary direct):**

- Keeps API secret on server
- Validates before upload
- Easier to explain in interviews

#### Step 6.3 — Production Dockerfile Update

**File:** `backend/Dockerfile`

Ensure CMD runs migrations before start:

```dockerfile
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
```

#### Step 6.4 — Render Blueprint (Optional)

**File:** `backend/render.yaml`

- Web service, Docker runtime, free plan
- Health check: `/api/v1/health`
- Env vars documented (sync: false for secrets)

#### Step 6.5 — Backend Polish

- [ ] Consistent JSON error responses via `HTTPException`
- [ ] Health endpoint reports Cloudinary config status
- [ ] Expand CI: pytest with Postgres service (see Phase 4)
- [ ] README: API overview + env var table

#### Week 6 Verification

- [ ] Avatar upload returns Cloudinary HTTPS URL
- [ ] Profile shows updated avatar
- [ ] All backend tests pass: `just test`
- [ ] Docker build succeeds: `docker compose build api`

---

## 5. Phase 2 — Frontend (Weeks 7–11)

**Root folder:** `frontend/` (create at repo root alongside `backend/`)

### Step 5.0 — Frontend Scaffold (Start of Week 7)

```bash
npm create vite@latest frontend -- --template react-ts
cd frontend
npm install react-router-dom @tanstack/react-query axios
npm install @react-oauth/google
npm install firebase
npm install -D eslint @typescript-eslint/eslint-plugin
```

**Files to create:**

| File | Purpose |
|------|---------|
| `frontend/vercel.json` | SPA rewrites to `index.html` |
| `frontend/.env.example` | All `VITE_*` vars |
| `frontend/src/api/client.ts` | Axios instance + JWT interceptors |
| `frontend/src/context/AuthContext.tsx` | User state, login/logout |
| `frontend/src/routes/index.tsx` | Role-based route definitions |
| `frontend/src/components/ProtectedRoute.tsx` | Auth + role guard |
| `frontend/src/components/Layout.tsx` | Sidebar + header shell |

---

### Week 7 — App Shell & Authentication UI

**Goal:** Login page, token storage, protected routing, layout.

#### Step 7.1 — API Client

**File:** `frontend/src/api/client.ts`

- [ ] Base URL from `VITE_API_BASE_URL`
- [ ] Request interceptor: attach `Authorization: Bearer {access_token}`
- [ ] Response interceptor: on 401 → try refresh once → retry or redirect to login

#### Step 7.2 — Auth API Module

**File:** `frontend/src/api/auth.ts`

- [ ] `login(email, password)`
- [ ] `loginWithGoogle(idToken)`
- [ ] `loginWithApple(idToken, fullName?)`
- [ ] `refresh(refreshToken)`
- [ ] `logout(refreshToken)`

#### Step 7.3 — Auth Context & Hook

**File:** `frontend/src/context/AuthContext.tsx`

- [ ] Store `access_token`, `refresh_token`, `user`, `role` in state
- [ ] Persist tokens in `localStorage`
- [ ] Provide `login`, `logout`, `isAuthenticated`

**File:** `frontend/src/hooks/useAuth.ts`

#### Step 7.4 — Login Page

**File:** `frontend/src/pages/LoginPage.tsx`

- [ ] Email/password form
- [ ] `GoogleSignInButton` — `@react-oauth/google` → POST id_token to backend
- [ ] `AppleSignInButton` — Apple JS SDK → POST identity token
- [ ] Redirect to role dashboard on success

#### Step 7.5 — Routing

**File:** `frontend/src/routes/index.tsx`

```
/login                          → LoginPage (public)
/admin/*                        → ProtectedRoute roles=[admin]
/student/*                      → ProtectedRoute roles=[student]
/professor/*                    → ProtectedRoute roles=[professor]
/                               → redirect based on role
```

#### Week 7 Verification

- [ ] Email login works against local API
- [ ] Wrong credentials show error
- [ ] Unauthenticated access to `/admin/users` redirects to login
- [ ] Each role lands on correct dashboard stub page

---

### Week 8 — Admin UI

**Goal:** CRUD tables for users, departments, courses.

#### Step 8.1 — Shared Components

| Component | Purpose |
|-----------|---------|
| `DataTable.tsx` | Reusable table with loading/error states |
| `Sidebar.tsx` | Role-aware navigation links |
| `Layout.tsx` | Wrap pages with sidebar + outlet |

#### Step 8.2 — API Modules

- [ ] `frontend/src/api/users.ts`
- [ ] `frontend/src/api/departments.ts`
- [ ] `frontend/src/api/courses.ts`

Each uses TanStack Query hooks pattern:

```typescript
// example pattern
export function useDepartments() {
  return useQuery({ queryKey: ['departments'], queryFn: fetchDepartments });
}
```

#### Step 8.3 — Admin Pages

| Page | Features |
|------|----------|
| `admin/UsersPage.tsx` | List users, create user (role selector), deactivate |
| `admin/DepartmentsPage.tsx` | CRUD departments |
| `admin/CoursesPage.tsx` | CRUD courses, assign professor, manage enrollments |

#### Step 8.4 — UX Details

- [ ] Loading skeletons while queries fetch
- [ ] Toast or inline error on mutation failure
- [ ] Confirm dialog before delete
- [ ] Form validation before submit

#### Week 8 Verification

- [ ] Admin creates department → course → student → enrollment end-to-end in UI
- [ ] Data persists after page refresh (TanStack Query cache + refetch)

---

### Week 9 — Student UI & Notifications

**Goal:** Student dashboard, profile, marks, attendance, FCM setup.

#### Step 9.1 — Firebase Setup

| File | Purpose |
|------|---------|
| `frontend/src/lib/firebase.ts` | `initializeApp`, `getMessaging` |
| `frontend/public/firebase-messaging-sw.js` | Background push handler |
| `frontend/src/hooks/useFcmToken.ts` | Request permission → register token with API |

**Flow:**

1. After login, call `useFcmToken()`
2. Request notification permission
3. Get FCM token → `POST /notifications/devices`
4. On logout → `DELETE /notifications/devices/{token}`

#### Step 9.2 — Notification UI

- [ ] Notification bell in header with unread count
- [ ] Dropdown list from `GET /notifications`
- [ ] Mark as read on click

#### Step 9.3 — Student Pages

| Page | Features |
|------|----------|
| `student/DashboardPage.tsx` | Summary: recent marks, attendance % |
| `student/ProfilePage.tsx` | View/edit profile, avatar upload |
| `student/MarksPage.tsx` | Table of marks by course |
| `student/AttendancePage.tsx` | Attendance history by course |

#### Step 9.4 — File Upload Component

**File:** `frontend/src/components/FileUpload.tsx`

- [ ] Image preview before upload
- [ ] POST multipart to `/uploads/avatar`
- [ ] Update profile query cache on success

#### Week 9 Verification

- [ ] Student sees only own marks and attendance
- [ ] Avatar upload updates profile image
- [ ] FCM token registered (check backend DB or logs)
- [ ] In-app notification appears when professor adds mark

---

### Week 10 — Professor UI

**Goal:** Course management, mark entry, attendance marking.

#### Step 10.1 — API Modules

- [ ] `frontend/src/api/attendance.ts`
- [ ] `frontend/src/api/marks.ts`

#### Step 10.2 — Professor Pages

| Page | Features |
|------|----------|
| `professor/CoursesPage.tsx` | List assigned courses (`GET /courses/my`) |
| `professor/MarkEntryPage.tsx` | Select course → student → enter score/exam type |
| `professor/AttendancePage.tsx` | Select course → date → mark present/absent per student |

#### Step 10.3 — Forms

- [ ] Mark entry form with validation (score ≤ max_score)
- [ ] Bulk attendance: roster checklist for a date
- [ ] Success feedback triggers notification for student

#### Week 10 Verification

- [ ] Professor cannot access admin routes
- [ ] Mark entry creates student notification
- [ ] Attendance entry reflects on student attendance page

---

### Week 11 — Frontend Polish & Vercel Deploy Prep

#### Step 11.1 — Responsive Layout

- [ ] Mobile-friendly sidebar (collapsible)
- [ ] Tables scroll horizontally on small screens
- [ ] Consistent spacing and typography

#### Step 11.2 — Error & Loading States

- [ ] Global error boundary
- [ ] 404 page for unknown routes
- [ ] Empty states ("No marks yet")

#### Step 11.3 — Environment & Build

**File:** `frontend/.env.example`

```bash
VITE_API_BASE_URL=http://localhost:8000/api/v1
VITE_GOOGLE_CLIENT_ID=
VITE_APPLE_CLIENT_ID=
VITE_FIREBASE_API_KEY=
VITE_FIREBASE_AUTH_DOMAIN=
VITE_FIREBASE_PROJECT_ID=
VITE_FIREBASE_MESSAGING_SENDER_ID=
VITE_FIREBASE_APP_ID=
VITE_FIREBASE_VAPID_KEY=
```

```bash
npm run build    # must succeed with no errors
npm run lint     # must pass
```

#### Step 11.4 — README Demo Section

- [ ] Screenshots or Loom link
- [ ] Demo credentials (seed admin + sample users)
- [ ] Live URLs (after deploy)

#### Week 11 Verification

- [ ] Production build succeeds
- [ ] All three roles navigable without console errors
- [ ] OAuth buttons present (work once Vercel URL added to Google/Apple consoles)

---

## 6. Phase 3 — Production Deployment

Deploy in this order: **Neon → Render (backend) → Vercel (frontend) → update OAuth origins**.

---

### Step 6.1 — Neon Database (Production)

1. Neon dashboard → project already created (Prerequisites §2.3).
2. Run migrations against Neon **once** before or during first Render deploy:
   ```bash
   DATABASE_URL="postgresql+asyncpg://..." alembic upgrade head
   ```
   Or let Render Dockerfile CMD run `alembic upgrade head` on startup.
3. Seed production admin user (one-time script or manual SQL).
4. Verify: connect with psql or Neon SQL editor → tables exist.

---

### Step 6.2 — Render Backend Deployment

1. Render dashboard → **New → Web Service**.
2. Connect GitHub repo.
3. Settings:
   | Setting | Value |
   |---------|-------|
   | Root directory | `backend` |
   | Runtime | Docker |
   | Plan | Free |
   | Health check path | `/api/v1/health` |
   | Branch | `main` |
4. Environment variables:

```bash
ENVIRONMENT=production
DEBUG=false
API_PREFIX=/api/v1
ALLOWED_ORIGINS=["https://your-app.vercel.app"]

DATABASE_URL=postgresql+asyncpg://...@ep-xxx.neon.tech/neondb?sslmode=require

JWT_SECRET_KEY=<generate-32+-char-random-string>
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=15
JWT_REFRESH_TOKEN_EXPIRE_DAYS=7

CLOUDINARY_CLOUD_NAME=xxx
CLOUDINARY_API_KEY=xxx
CLOUDINARY_API_SECRET=xxx

GOOGLE_CLIENT_ID=xxx.apps.googleusercontent.com
APPLE_CLIENT_ID=com.yourapp.service
APPLE_TEAM_ID=XXXXXXXXXX
APPLE_KEY_ID=XXXXXXXXXX
APPLE_PRIVATE_KEY=-----BEGIN PRIVATE KEY-----\n...\n-----END PRIVATE KEY-----

FIREBASE_CREDENTIALS_JSON={"type":"service_account",...}
```

5. Deploy → wait for healthy status.
6. Test: `curl https://your-api.onrender.com/api/v1/health`
7. Open `https://your-api.onrender.com/docs` — Swagger loads.

**Render free tier notes:**

- Service sleeps after ~15 min inactivity — first request may take 30–60s (cold start).
- Acceptable for portfolio; mention in README.

---

### Step 6.3 — Vercel Frontend Deployment

1. Vercel dashboard → **Add New Project** → import GitHub repo.
2. Settings:
   | Setting | Value |
   |---------|-------|
   | Framework | Vite |
   | Root directory | `frontend` |
   | Build command | `npm run build` |
   | Output directory | `dist` |
3. Environment variables (Production):

```bash
VITE_API_BASE_URL=https://your-api.onrender.com/api/v1
VITE_GOOGLE_CLIENT_ID=xxx.apps.googleusercontent.com
VITE_APPLE_CLIENT_ID=com.yourapp.service
VITE_FIREBASE_API_KEY=xxx
VITE_FIREBASE_AUTH_DOMAIN=your-project.firebaseapp.com
VITE_FIREBASE_PROJECT_ID=your-project
VITE_FIREBASE_MESSAGING_SENDER_ID=xxx
VITE_FIREBASE_APP_ID=xxx
VITE_FIREBASE_VAPID_KEY=xxx
```

4. Deploy → note production URL: `https://your-app.vercel.app`.

**File:** `frontend/vercel.json`

```json
{
  "rewrites": [{ "source": "/(.*)", "destination": "/index.html" }],
  "headers": [
    {
      "source": "/(.*)",
      "headers": [{ "key": "X-Content-Type-Options", "value": "nosniff" }]
    }
  ]
}
```

---

### Step 6.4 — Post-Deploy Cross-Service Configuration

#### Update Render CORS

```bash
ALLOWED_ORIGINS=["https://your-app.vercel.app","https://your-app-*.vercel.app"]
```

Include Vercel preview URL pattern if testing PRs.

#### Update Google OAuth Origins

Google Cloud Console → Credentials → add:

- `https://your-app.vercel.app`

#### Update Apple Redirect URI

Apple Developer → Services ID → add production redirect URI.

#### Update Firebase Authorized Domains

Firebase Console → Authentication → Settings → Authorized domains → add `your-app.vercel.app`.

#### Redeploy

- Render: manual redeploy after env change (or auto on push).
- Vercel: redeploy if env vars changed.

---

### Step 6.5 — Cloudinary Production Check

1. Upload avatar via production frontend.
2. Cloudinary dashboard → Media Library → verify image in `avatars/` folder.
3. Confirm HTTPS URL stored in Neon `student_profiles.avatar_url`.

---

### Step 6.6 — End-to-End Production Smoke Test

| # | Action | Expected |
|---|--------|----------|
| 1 | Open Vercel URL | Login page loads |
| 2 | Login as admin | Admin dashboard |
| 3 | Create department + course | Success |
| 4 | Login as professor | See assigned course |
| 5 | Enter mark for student | Success |
| 6 | Login as student | See mark + notification |
| 7 | Upload avatar | Cloudinary URL in profile |
| 8 | Allow notifications | FCM token registered; push on new mark |

---

## 7. Phase 4 — CI/CD & Quality Gates

### Step 7.1 — GitHub Actions CI

**File:** `.github/workflows/ci.yml`

**Backend job:**

- [ ] Postgres 16 service container
- [ ] `pip install -e ".[dev]"`
- [ ] `ruff check .`
- [ ] `pytest -v` with test `DATABASE_URL`

**Frontend job (after Week 7):**

- [ ] Node 20
- [ ] `npm ci`
- [ ] `npm run lint`
- [ ] `npm run build`

### Step 7.2 — Deploy Flow (No Extra CI Job Needed)

| Platform | Trigger |
|----------|---------|
| Vercel | Auto-deploy `frontend/` on push to `main` |
| Render | Auto-deploy `backend/` on push to `main` |
| Neon | Migrations via Render startup CMD |

### Step 7.3 — Pre-Push Checklist (Developer)

```bash
just lint
just test
cd frontend && npm run lint && npm run build
```

---

## 8. End-to-End Verification Checklist

### Backend API

- [ ] All endpoints in [API Surface](../college_portel.md#10-api-surface) implemented
- [ ] RBAC enforced on every protected route
- [ ] Resource ownership checked in services (not just routes)
- [ ] OAuth login creates/links accounts correctly
- [ ] Refresh token rotation works
- [ ] Notifications created on mark/attendance events
- [ ] FCM push sends when credentials configured
- [ ] Avatar upload validates type/size and stores Cloudinary URL

### Frontend

- [ ] All three roles have functional dashboards
- [ ] JWT refresh on 401 works transparently
- [ ] OAuth buttons work in production
- [ ] FCM permission + token registration after login
- [ ] Notification bell shows unread count
- [ ] No secrets in frontend bundle (only `VITE_*` public keys)

### Infrastructure

- [ ] Neon database reachable from Render
- [ ] Render health check passes
- [ ] Vercel SPA routing works (direct URL refresh)
- [ ] CORS allows Vercel origin
- [ ] Cloudinary uploads work from production
- [ ] `.env` and secrets never committed

---

## 9. Weekly Milestone Summary

| Week | Phase | Milestone | Demo-able Outcome |
|------|-------|-----------|-------------------|
| 0 | Setup | Base scaffold verified | Health endpoint OK |
| 1 | Backend | Users + roles + deps | Admin user in DB; JWT deps ready |
| 2 | Backend | Auth complete | Login via email + OAuth in Swagger |
| 3 | Backend | Admin core | CRUD departments, courses, enrollments |
| 4 | Backend | Academic ops | Attendance + marks with RBAC |
| 5 | Backend | Notifications | In-app feed + FCM push |
| 6 | Backend | Profiles + Cloudinary | Avatar upload; Docker deploy-ready |
| 7 | Frontend | Auth shell | Login page + role routing |
| 8 | Frontend | Admin UI | Full admin CRUD in browser |
| 9 | Frontend | Student UI | Profile, marks, attendance, FCM |
| 10 | Frontend | Professor UI | Mark entry + attendance forms |
| 11 | Frontend | Polish | Production build; README demo |
| 12* | Deploy | Go live | Vercel + Render + Neon + Cloudinary connected |

*Week 12 is deployment week — can overlap with Week 11 polish.

---

## 10. Quick Reference

### Where to Put New Code

| Concern | Location |
|---------|----------|
| HTTP endpoint | `backend/app/api/v1/<feature>.py` |
| SQLAlchemy model | `backend/app/models/<feature>.py` |
| Pydantic schema | `backend/app/schemas/<feature>.py` |
| Business logic | `backend/app/services/<feature>_service.py` |
| OAuth / FCM / Cloudinary | `backend/app/integrations/` |
| Config / JWT | `backend/app/core/` |
| DB session | `backend/app/db/session.py` |
| Frontend page | `frontend/src/pages/<role>/` |
| API call | `frontend/src/api/<feature>.ts` |
| Firebase / FCM | `frontend/src/lib/firebase.ts` + `public/firebase-messaging-sw.js` |

### Key Commands

```bash
# Backend
just up-infra
just dev
just db-migrate "description"
just db-upgrade
just test
just lint

# Frontend
cd frontend && npm run dev
npm run build
npm run lint
```

### Environment Summary

| Service | Local | Production |
|---------|-------|------------|
| Database | Docker Postgres `:5432` | Neon PostgreSQL |
| API | `localhost:8000` | Render `.onrender.com` |
| Frontend | `localhost:5173` | Vercel `.vercel.app` |
| Images | LocalStack S3 (optional) | Cloudinary |
| Push | Firebase (optional locally) | Firebase FCM |

### Related Docs

- [Architecture spec](../college_portel.md) — full design reference
- [Backend base setup](./backend-base-setup.md) — Sprint 0 detail

---

*Last updated: June 2026 — Complete Implementation Plan*
