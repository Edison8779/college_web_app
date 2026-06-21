# College Portal — Architecture (Portfolio & Learning Edition)

> Role-based college management API and React frontend for a fresher backend engineer portfolio.  
> Demonstrates FastAPI, async SQLAlchemy, JWT + OAuth2 (Google/Apple), Firebase FCM, RBAC, and free-tier deployment.  
> **Timeline:** Backend — 6 weeks · Frontend — 5 weeks · **Total:** ~11 weeks

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [What Was Over-Engineered (and Why It Was Removed)](#2-what-was-over-engineered-and-why-it-was-removed)
3. [High-Level Architecture](#3-high-level-architecture)
4. [Request Flow](#4-request-flow)
5. [Backend Design](#5-backend-design)
6. [Authentication & Authorization](#6-authentication--authorization)
7. [Notifications & Firebase FCM](#7-notifications--firebase-fcm)
8. [File Uploads](#8-file-uploads)
9. [Database Design](#9-database-design)
10. [API Surface](#10-api-surface)
11. [Frontend Design](#11-frontend-design)
12. [Deployment Architecture](#12-deployment-architecture)
13. [Docker Setup](#13-docker-setup)
14. [CI/CD Setup](#14-cicd-setup)
15. [Development Roadmap](#15-development-roadmap)
16. [Resume-Worthy Project Description](#16-resume-worthy-project-description)

---

## 1. Executive Summary

The College Portal is a **portfolio and learning project** — not an enterprise product. It gives three roles (Admin, Student, Professor) access to academic workflows: departments, courses, attendance, marks, profiles, and in-app notifications.

**Architectural pattern:** Router → Service → Database (no repository layer, no domain-driven folders).

```
Auth → Users → Departments → Courses → Attendance → Marks → Notifications → Frontend → Deploy
```

**Key decisions:**

| Decision | Rationale |
|----------|-----------|
| Router → Service → DB | Easy to explain in interviews; one place for business logic |
| Single PostgreSQL (Neon) | One connection string; no read/write routing |
| Stateless JWT | No Redis; refresh tokens stored in DB if needed |
| OAuth2 social login | Google + Apple ID tokens verified on backend; app issues own JWT |
| Cloudinary for files | Free tier; no S3 presigned URL complexity |
| In-app + push notifications | DB row for history; Firebase FCM for device push (no Celery) |
| Monorepo, two deployables | Backend on Render, frontend on Vercel — both free |

**Tech stack:**

| Layer | Technology |
|-------|------------|
| Backend | Python 3.12+, FastAPI, SQLAlchemy 2.0 Async, Alembic, Pydantic v2, PyJWT |
| Database | PostgreSQL (Neon) |
| Auth | Email/password JWT + OAuth2 (Google, Apple Sign In) |
| Push notifications | Firebase Cloud Messaging (FCM) via Firebase Admin SDK |
| Frontend | React 18, TypeScript, Vite, React Router, TanStack Query, Axios |
| Files | Cloudinary |
| Containers | Docker (local dev + Render deploy) |
| Hosting | Vercel (frontend) + Render (backend) + Neon (DB) + Firebase (free) |

---

## 2. What Was Over-Engineered (and Why It Was Removed)

Every item below appeared in the previous “enterprise” plan. For a single-developer portfolio project, they add ops cost and interview noise without proportional learning value.

| Removed Component | Why It Was Over-Engineered | Simpler Alternative |
|-------------------|---------------------------|---------------------|
| **Read replica + multi-DB routing** | Needs two Postgres instances, replication setup, and `GET`→read / `POST`→write logic. Traffic for a demo app never justifies this. | Single Neon database; mention read replicas conceptually in interviews |
| **PgBouncer** | Connection pooling at scale; Render + Neon handle pooling for small apps | SQLAlchemy pool settings (`pool_size=5`) |
| **Domain-Driven Design (`app/domains/`)** | Extra folder nesting per feature (models, repo, service, schemas × N domains) | Flat `models/`, `schemas/`, `services/` grouped by feature file |
| **Repository layer** | Thin wrapper over SQLAlchemy that duplicates queries; services can call the session directly | Service methods use `AsyncSession` directly |
| **Redis** | Used for cache, JWT blacklist, Celery broker — three reasons to run another service locally and in prod | JWT blacklist table or short-lived tokens; no cache until needed |
| **Celery + Beat + Flower** | 3+ extra containers, broker config, task retries, monitoring UI | Create notification rows synchronously; optional `asyncio.create_task` for email later |
| **Audit middleware** | Transparent logging of every write with JSONB metadata — great for compliance, heavy for a learning app | Standard application logging; admin can see `updated_at` on records |
| **Analytics service** | Dedicated read-DB queries + Redis caching for dashboards | Simple `COUNT`/`GROUP BY` in admin service methods if needed |
| **Event-driven architecture** | Domains “provide to” each other via async events | Direct service calls |
| **Google Calendar integration** | OAuth, API keys, sync jobs | Static `academic_events` table or hardcoded semester dates |
| **Razorpay / Fees module** | Payment webhooks, idempotency, PDF receipts, Celery tasks | Out of scope for core backend learning goals (can be a future sprint) |
| **AWS S3 presigned URLs** | IAM, bucket policies, CORS, separate upload flow | Cloudinary upload API from backend |
| **SlowAPI per-role rate limits** | Extra middleware and Redis-backed counters in some setups | Render/Vercel basic protection; optional simple in-memory limit in dev |
| **RFC 7807 Problem Details everywhere** | Nice standard; overkill for first portfolio version | FastAPI `HTTPException` + consistent JSON error shape |
| **structlog + Sentry + request-ID stack** | Production observability suite | Python `logging` + FastAPI access logs |
| **Terraform / Kubernetes (`infra/`)** | Enterprise IaC for a free-tier deploy | Render + Vercel dashboard + GitHub Actions |
| **Contract tests (Schemathesis)** | Valuable at scale; heavy for MVP | pytest + httpx integration tests |
| **Separate worker Dockerfile** | Celery worker image | Single API Dockerfile |
| **postgres-read init scripts** | Replica bootstrap SQL | Not needed |

**What we kept (strong learning value):**

- FastAPI with async endpoints
- SQLAlchemy 2.0 async + Alembic migrations
- JWT access + refresh tokens
- OAuth2 login (Google + Apple) alongside email/password
- Firebase FCM push notifications
- RBAC (Admin, Student, Professor)
- Pydantic v2 request/response validation
- Docker Compose for local Postgres
- Clean separation: routers thin, services fat
- React + TanStack Query for real frontend patterns
- Free deployment pipeline (CI/CD)

---

## 3. High-Level Architecture

```mermaid
flowchart TB
    subgraph Client["Client — React (Vercel)"]
        WEB["Single SPA<br/>Role-based routes"]
        FCM_SDK["Firebase JS SDK<br/>FCM token registration"]
    end

    subgraph IdP["Identity Providers"]
        GOOG["Google OAuth2"]
        APPL["Apple Sign In"]
    end

    subgraph API["Backend — FastAPI (Render)"]
        ROUTER["API Routers"]
        SVC["Services"]
        ROUTER --> SVC
    end

    subgraph Data["Data & Storage"]
        PG["Neon PostgreSQL"]
        CLD["Cloudinary"]
        FCM["Firebase FCM"]
    end

    WEB -->|ID token| ROUTER
    GOOG & APPL -.->|token from client| WEB
    WEB -->|HTTPS + JWT| ROUTER
    FCM_SDK -->|register token| ROUTER
    SVC --> PG
    SVC -->|Upload avatar/docs| CLD
    SVC -->|push on notify| FCM
    FCM -->|device push| WEB
```

### Layer Responsibilities

| Layer | Responsibility |
|-------|----------------|
| **React SPA** | Email + OAuth login, role guards, FCM token registration, TanStack Query |
| **Google / Apple** | Client-side OAuth; backend verifies ID tokens only |
| **API Routers** | HTTP, validation, auth dependencies, call services |
| **Services** | Business rules, DB queries, notification + FCM dispatch |
| **PostgreSQL** | Users, OAuth links, notifications, FCM device tokens |
| **Cloudinary** | Profile images and uploaded documents |
| **Firebase FCM** | Push delivery to web/mobile devices |

---

## 4. Request Flow

### 4.1 Standard Request Lifecycle

```mermaid
sequenceDiagram
    participant C as React Client
    participant R as API Router
    participant D as Dependencies
    participant S as Service
    participant DB as PostgreSQL

    C->>R: HTTP Request (Bearer token)
    R->>D: get_db(), get_current_user()
    D->>DB: Open async session
    D->>D: Decode JWT, load user + role
    R->>S: service.method(db, user, payload)
    S->>DB: SELECT / INSERT / UPDATE
    S->>S: Business validation
    S->>DB: commit (on writes)
    S-->>R: Result / Pydantic model
    R-->>C: JSON response
```

**Flow in words:**

1. **Router** receives the HTTP request and parses the body with Pydantic schemas.
2. **Dependencies** (`deps.py`) inject an `AsyncSession` and optionally `CurrentUser`.
3. **Service** runs business logic and talks to the database via SQLAlchemy.
4. **Router** returns the response; no logic beyond HTTP concerns.

### 4.2 Middleware (Minimal)

```
1. CORS (allow Vercel origin)
2. (Optional) Request logging
```

No audit capture, no rate-limit middleware, no read/write DB switching.

---

## 5. Backend Design

### 5.1 Folder Structure

```
college-portal/
├── README.md
├── docker-compose.yml          # Local: api + postgres
├── .env.example
├── .github/
│   └── workflows/
│       └── ci.yml
│
├── backend/
│   ├── Dockerfile
│   ├── render.yaml             # Render Blueprint (optional)
│   ├── pyproject.toml
│   ├── alembic.ini
│   ├── alembic/
│   │   ├── env.py
│   │   └── versions/
│   ├── app/
│   │   ├── main.py             # FastAPI app, router mounts, lifespan
│   │   ├── api/
│   │   │   ├── deps.py         # DB session, current user, role guards
│   │   │   └── v1/
│   │   │       ├── router.py   # Aggregates all v1 routes
│   │   │       ├── auth.py             # login, refresh, oauth/google, oauth/apple
│   │   │       ├── users.py
│   │   │       ├── departments.py
│   │   │       ├── courses.py
│   │   │       ├── attendance.py
│   │   │       ├── marks.py
│   │   │       ├── profiles.py
│   │   │       ├── notifications.py
│   │   │       └── uploads.py
│   │   ├── models/
│   │   │   ├── __init__.py     # Import all for Alembic
│   │   │   ├── user.py
│   │   │   ├── department.py
│   │   │   ├── course.py
│   │   │   ├── student.py
│   │   │   ├── professor.py
│   │   │   ├── attendance.py
│   │   │   ├── mark.py
│   │   │   └── notification.py
│   │   ├── schemas/
│   │   │   ├── auth.py
│   │   │   ├── user.py
│   │   │   ├── department.py
│   │   │   ├── course.py
│   │   │   ├── attendance.py
│   │   │   ├── mark.py
│   │   │   ├── profile.py
│   │   │   └── notification.py
│   │   ├── services/
│   │   │   ├── auth_service.py
│   │   │   ├── oauth_service.py        # Google + Apple token verify, account link
│   │   │   ├── user_service.py
│   │   │   ├── department_service.py
│   │   │   ├── course_service.py
│   │   │   ├── attendance_service.py
│   │   │   ├── mark_service.py
│   │   │   ├── profile_service.py
│   │   │   ├── notification_service.py # DB row + FCM push
│   │   │   └── upload_service.py
│   │   ├── integrations/
│   │   │   ├── google_oauth.py         # verify Google ID token
│   │   │   ├── apple_oauth.py          # verify Apple identity token
│   │   │   └── firebase_client.py      # FCM send via Admin SDK
│   │   ├── core/
│   │   │   ├── config.py       # pydantic-settings
│   │   │   ├── security.py     # JWT, password hashing
│   │   │   ├── constants.py    # UserRole enum
│   │   │   └── exceptions.py   # HTTP-friendly errors
│   │   └── db/
│   │       ├── base.py         # DeclarativeBase, mixins
│   │       └── session.py      # engine, get_db
│   └── tests/
│       ├── conftest.py
│       └── test_auth.py
│
└── frontend/
    ├── vercel.json
    ├── package.json
    ├── vite.config.ts
    └── src/                    # See §10
```

### 5.2 Why Each Folder Exists

| Folder | Purpose |
|--------|---------|
| **`api/`** | HTTP layer only. Defines routes, status codes, and which service to call. Keeps FastAPI-specific code out of business logic. |
| **`models/`** | SQLAlchemy ORM table definitions. Single source of truth for the database shape. |
| **`schemas/`** | Pydantic v2 models for request bodies and responses. Validates input before it hits services. |
| **`services/`** | All business logic and database operations. This is where you spend most of your time. |
| **`core/`** | App-wide config, JWT/password utilities, enums, shared exceptions. No feature-specific code. |
| **`db/`** | Database engine, session factory, and `get_db` dependency. One PostgreSQL URL. |
| **`main.py`** | Application entry: create app, CORS, include routers, startup/shutdown (e.g. dispose engine). |

### 5.3 Example Service Pattern

```python
# app/services/mark_service.py
async def create_mark(db: AsyncSession, professor: User, data: MarkCreate) -> Mark:
    # 1. Verify professor teaches this course
    # 2. Verify student is enrolled
    # 3. Insert mark, compute grade
    await db.commit()
    await db.refresh(mark)
    return mark
```

```python
# app/api/v1/marks.py
@router.post("/", response_model=MarkRead)
async def create_mark(
    data: MarkCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_role(UserRole.PROFESSOR)),
):
    return await mark_service.create_mark(db, user, data)
```

---

## 6. Authentication & Authorization

### 6.1 Authentication Flow

```mermaid
sequenceDiagram
    participant U as User
    participant API as FastAPI
    participant Auth as auth_service
    participant DB as PostgreSQL

    U->>API: POST /api/v1/auth/login { email, password }
    API->>Auth: authenticate(email, password)
    Auth->>DB: SELECT user WHERE email
    Auth->>Auth: verify bcrypt hash
    Auth->>Auth: create access JWT (15 min) + refresh JWT (7 days)
    Auth-->>API: tokens + user profile
    API-->>U: 200 { access_token, refresh_token, role }

    Note over U,DB: Authenticated requests
    U->>API: GET /api/v1/... Authorization: Bearer <access>
    API->>Auth: decode_access_token()
    Auth->>DB: load user by id from token sub
    Auth-->>API: User object
    API->>API: route handler runs

    U->>API: POST /api/v1/auth/refresh { refresh_token }
    Auth->>DB: optional: verify refresh not revoked
    Auth-->>U: new token pair
```

**Implementation notes:**

- Passwords hashed with **bcrypt** (`passlib` or `bcrypt` directly).
- JWT payload: `{ "sub": user_id, "role": "student", "exp": ... }`.
- Access token in `Authorization: Bearer` header.
- Refresh token in request body (stored in `localStorage` on frontend).
- **No Redis blacklist:** on logout, delete/invalidate refresh token row in `refresh_tokens` table, or use client-side token discard for portfolio scope.

### 6.2 Authorization (RBAC)

```mermaid
flowchart TD
    REQ["Incoming request"] --> AUTH{"Valid JWT?"}
    AUTH -->|No| E401["401 Unauthorized"]
    AUTH -->|Yes| ROLE{"Route requires role?"}
    ROLE -->|No| OK["Proceed"]
    ROLE -->|Yes| CHECK{"user.role in allowed?"}
    CHECK -->|No| E403["403 Forbidden"]
    CHECK -->|Yes| OK
```

**Roles:**

| Role | Access |
|------|--------|
| `admin` | User CRUD, departments, courses, view all attendance/marks |
| `professor` | Mark entry, attendance for assigned courses |
| `student` | Own profile, own marks, own attendance, notifications |

**FastAPI dependency pattern:**

```python
def require_role(*roles: UserRole):
    async def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return user
    return checker

# Usage
@router.get("/admin/users")
async def list_users(user: User = Depends(require_role(UserRole.ADMIN))): ...
```

**Resource-level checks** (in services, not just routes):

- Student endpoints filter by `user.id` — never trust client-sent `student_id`.
- Professor endpoints verify `course.professor_id == user.id`.

### 6.3 OAuth2 — Google Sign-In

**Pattern:** Frontend obtains a Google **ID token** (not access token for Google APIs). Backend verifies it and issues **app JWT** — same session model as email login.

```mermaid
sequenceDiagram
    participant U as User
    participant FE as React
    participant G as Google
    participant API as FastAPI
    participant OAuth as oauth_service
    participant DB as PostgreSQL

    U->>FE: Click "Sign in with Google"
    FE->>G: Google Identity Services popup
    G-->>FE: ID token (JWT)
    FE->>API: POST /auth/oauth/google { id_token }
    API->>OAuth: verify_google_token(id_token)
    OAuth->>G: Verify aud, iss, exp via google-auth library
    OAuth->>DB: find oauth_accounts OR users by email
    alt New user
        OAuth->>DB: INSERT user + oauth_account (role=student default)
    else Existing user
        OAuth->>DB: link oauth_account if missing
    end
    OAuth->>OAuth: issue app access + refresh JWT
    OAuth-->>FE: { access_token, refresh_token, role }
```

**Rules:**

- Verify `aud` matches `GOOGLE_CLIENT_ID`.
- Require verified email from Google payload.
- `password_hash` is **nullable** for OAuth-only accounts.
- One user can link Google **and** Apple if emails match (admin configurable later).

### 6.4 OAuth2 — Apple Sign-In

**Pattern:** Same as Google — frontend gets Apple **identity token**, backend verifies with Apple's JWKS, issues app JWT.

```mermaid
sequenceDiagram
    participant U as User
    participant FE as React
    participant A as Apple
    participant API as FastAPI
    participant OAuth as oauth_service
    participant DB as PostgreSQL

    U->>FE: Click "Sign in with Apple"
    FE->>A: Apple JS SDK / redirect
    A-->>FE: identity token + optional user name (first login only)
    FE->>API: POST /auth/oauth/apple { id_token, full_name? }
    API->>OAuth: verify_apple_token(id_token)
    OAuth->>A: Fetch JWKS, verify iss, aud, exp
    OAuth->>DB: find by apple sub or email
    OAuth->>OAuth: issue app JWT pair
    OAuth-->>FE: tokens + profile
```

**Apple-specific notes:**

- Apple may hide email (`privaterelay@icloud.com`) — store `provider_user_id` (Apple `sub`) as primary lookup.
- Name is only sent on **first** authorization; persist immediately.
- Requires Apple Developer account (free for Sign in with Apple on web).
- Configure Services ID + redirect URI in Apple Developer Console.

### 6.5 OAuth Account Linking (Database)

| Table | Purpose |
|-------|---------|
| `users` | Core account; `password_hash` nullable if OAuth-only |
| `oauth_accounts` | Links `user_id` to `provider` + `provider_user_id` |

See [§9.4](#94-oauth--fcm-tables) for schema.

---

## 7. Notifications & Firebase FCM

### 7.1 Overview

Notifications use a **dual delivery** model — simple enough for a portfolio, realistic for interviews:

| Channel | Purpose |
|---------|---------|
| **PostgreSQL `notifications` table** | In-app feed, read/unread, history |
| **Firebase FCM** | Browser push (and future mobile) |

No Celery or Redis queue. When a notification is created, the service inserts a DB row and calls FCM **synchronously** (or `asyncio.create_task` so the HTTP response is not blocked).

```mermaid
sequenceDiagram
    participant P as Professor Portal
    participant API as FastAPI
    participant NS as notification_service
    participant DB as PostgreSQL
    participant FCM as Firebase FCM
    participant ST as Student Browser

    P->>API: POST /marks (marks published)
    API->>NS: notify_user(student_id, title, body)
    NS->>DB: INSERT notification
    NS->>DB: SELECT fcm_device_tokens WHERE user_id
    NS->>FCM: send_multicast(tokens, payload)
    FCM-->>ST: Push notification
    ST->>API: GET /notifications (in-app list)
```

### 7.2 FCM Token Registration

1. Frontend initializes Firebase SDK with web config (`VITE_FIREBASE_*`).
2. User grants notification permission → FCM returns device token.
3. Frontend sends token to backend: `POST /notifications/devices { token, device_type: "web" }`.
4. Backend upserts into `fcm_device_tokens` (unique per user + token).
5. On logout, frontend calls `DELETE /notifications/devices/{token}`.

### 7.3 Backend — Firebase Admin SDK

- Use **firebase-admin** Python package.
- Credentials via `FIREBASE_CREDENTIALS_JSON` env var (JSON string) or path to service account file locally.
- **Never commit** service account JSON — add to `.gitignore`.
- Health check: skip FCM ping if credentials unset (local dev without Firebase).

```python
# app/integrations/firebase_client.py — conceptual
async def send_push(tokens: list[str], title: str, body: str, data: dict) -> None:
    if not settings.firebase_credentials_json:
        return  # dev mode: in-app only
    messaging.send_multicast(...)
```

### 7.4 Notification Triggers (MVP)

| Event | Recipient | Example message |
|-------|-----------|-----------------|
| Marks entered/updated | Student | "Your CS101 midterm score is published" |
| Attendance marked absent | Student | "Marked absent for CS101 on 2026-06-20" |
| Admin announcement | All / role | "Semester registration opens Monday" |

### 7.5 Frontend — Firebase Setup

```
frontend/src/
├── lib/
│   └── firebase.ts              # initializeApp, getMessaging
├── hooks/
│   └── useFcmToken.ts           # permission + register token with API
└── public/
    └── firebase-messaging-sw.js # service worker for background push
```

**Vercel:** FCM web push requires HTTPS — satisfied on Vercel preview/production.

---

## 8. File Uploads

### 8.1 Flow (Cloudinary)

```mermaid
sequenceDiagram
    participant C as React
    participant API as FastAPI
    participant UP as upload_service
    participant CLD as Cloudinary
    participant DB as PostgreSQL

    C->>API: POST /api/v1/uploads/avatar (multipart file)
    API->>API: Validate type (image/*) and size (e.g. 2MB)
    API->>UP: upload_avatar(user, file)
    UP->>CLD: cloudinary.uploader.upload()
    CLD-->>UP: { secure_url, public_id }
    UP->>DB: UPDATE student_profiles SET avatar_url
    UP-->>API: { url }
    API-->>C: 200 { avatar_url }
```

**Why backend upload (not direct browser → Cloudinary):**

- Keeps Cloudinary API secret on the server.
- Validates file type/size before upload.
- Easier to explain in interviews: “signed uploads through API.”

**Alternative (also fine for portfolio):** backend returns a short-lived signed upload preset; frontend uploads directly to Cloudinary — slightly more complex UX, less server bandwidth.

**Stored fields:**

- `student_profiles.avatar_url` — Cloudinary HTTPS URL
- `student_profiles.avatar_public_id` — for deletion/replace

---

## 9. Database Design

### 9.1 Entity Relationship Diagram

```mermaid
erDiagram
    ROLES ||--o{ USERS : assigns
    DEPARTMENTS ||--o{ USERS : employs
    DEPARTMENTS ||--o{ COURSES : offers
    USERS ||--o| STUDENT_PROFILES : has
    USERS ||--o| PROFESSOR_PROFILES : has
    PROFESSOR_PROFILES ||--o{ COURSES : teaches
    COURSES ||--o{ ENROLLMENTS : has
    STUDENT_PROFILES ||--o{ ENROLLMENTS : enrolled_in
    ENROLLMENTS ||--o{ ATTENDANCE : tracked
    ENROLLMENTS ||--o{ MARKS : graded
    USERS ||--o{ OAUTH_ACCOUNTS : linked_via
    USERS ||--o{ FCM_DEVICE_TOKENS : registers
    USERS ||--o{ NOTIFICATIONS : receives

    ROLES {
        int id PK
        string name UK
    }
    USERS {
        uuid id PK
        string email UK
        string password_hash
        int role_id FK
        uuid department_id FK
        boolean is_active
        timestamp created_at
    }
    OAUTH_ACCOUNTS {
        uuid id PK
        uuid user_id FK
        enum provider
        string provider_user_id
        timestamp created_at
    }
    FCM_DEVICE_TOKENS {
        uuid id PK
        uuid user_id FK
        string token UK
        string device_type
        timestamp last_used_at
    }
    DEPARTMENTS {
        uuid id PK
        string name
        string code UK
    }
    STUDENT_PROFILES {
        uuid id PK
        uuid user_id FK UK
        string roll_number UK
        int semester
        string avatar_url
    }
    PROFESSOR_PROFILES {
        uuid id PK
        uuid user_id FK UK
        string employee_id UK
    }
    COURSES {
        uuid id PK
        uuid department_id FK
        uuid professor_id FK
        string name
        string code
        int semester
    }
    ENROLLMENTS {
        uuid id PK
        uuid student_id FK
        uuid course_id FK
        string academic_year
    }
    ATTENDANCE {
        uuid id PK
        uuid enrollment_id FK
        date date
        enum status
    }
    MARKS {
        uuid id PK
        uuid enrollment_id FK
        string exam_type
        float score
        float max_score
        string grade
    }
    NOTIFICATIONS {
        uuid id PK
        uuid user_id FK
        string title
        string message
        boolean is_read
        string type
        timestamp created_at
    }
```

### 9.2 Table Relationships

| Relationship | Type | Notes |
|--------------|------|-------|
| `roles` → `users:users` | 1:N | `admin`, `student`, `professor` seeded in migration |
| `departments` → `users` | 1:N | Optional FK; professors/students belong to a department |
| `users` → `student_profiles` | 1:1 | Only when `role = student` |
| `users` → `professor_profiles` | 1:1 | Only when `role = professor` |
| `departments` → `courses` | 1:N | Course belongs to one department |
| `professor_profiles` → `courses` | 1:N | Professor assigned to course |
| `student_profiles` + `courses` → `enrollments` | N:M via join | Unique `(student_id, course_id, academic_year)` |
| `enrollments` → `attendance` | 1:N | Unique `(enrollment_id, date)` |
| `enrollments` → `marks` | 1:N | Multiple exam types per enrollment |
| `users` → `notifications` | 1:N | In-app notification feed |
| `users` → `oauth_accounts` | 1:N | Google and/or Apple links |
| `users` → `fcm_device_tokens` | 1:N | Multiple devices per user |

### 9.3 Recommended Indexes

| Table | Index | Reason |
|-------|-------|--------|
| `users` | `UNIQUE (email)` | Login lookup |
| `users` | `(role_id)` | Admin user listing filters |
| `users` | `(department_id)` | Department-scoped queries |
| `student_profiles` | `UNIQUE (roll_number)` | Student lookup |
| `student_profiles` | `(user_id)` | Profile join |
| `courses` | `(department_id, semester)` | Course catalog filters |
| `courses` | `(professor_id)` | Professor dashboard |
| `enrollments` | `UNIQUE (student_id, course_id, academic_year)` | Prevent duplicate enrollment |
| `enrollments` | `(course_id)` | Class roster |
| `attendance` | `UNIQUE (enrollment_id, date)` | One record per day |
| `attendance` | `(enrollment_id, date)` | Date-range reports |
| `marks` | `(enrollment_id)` | Student result sheet |
| `notifications` | `(user_id, is_read, created_at DESC)` | Unread feed |
| `oauth_accounts` | `UNIQUE (provider, provider_user_id)` | OAuth lookup |
| `oauth_accounts` | `(user_id)` | List linked providers |
| `fcm_device_tokens` | `UNIQUE (token)` | Upsert on register |
| `fcm_device_tokens` | `(user_id)` | Send push to all devices |

### 9.4 OAuth & FCM Tables

```sql
CREATE TYPE oauth_provider AS ENUM ('google', 'apple');

CREATE TABLE oauth_accounts (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id           UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    provider          oauth_provider NOT NULL,
    provider_user_id  VARCHAR(255) NOT NULL,
    created_at        TIMESTAMPTZ DEFAULT now(),
    UNIQUE (provider, provider_user_id)
);

CREATE TABLE fcm_device_tokens (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id       UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token         VARCHAR(512) NOT NULL UNIQUE,
    device_type   VARCHAR(32) DEFAULT 'web',
    last_used_at  TIMESTAMPTZ DEFAULT now(),
    created_at    TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX idx_fcm_tokens_user ON fcm_device_tokens(user_id);
```

### 9.5 Supporting Tables

```sql
-- Optional: refresh token storage (no Redis)
CREATE TABLE refresh_tokens (
    id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id    UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash VARCHAR(255) NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    revoked_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX idx_refresh_tokens_user ON refresh_tokens(user_id);
```

---

## 10. API Surface

### 10.1 URL Convention

```
/api/v1/auth/...              # Login, refresh, OAuth (public)
/api/v1/auth/oauth/google     # Google ID token exchange
/api/v1/auth/oauth/apple      # Apple identity token exchange
/api/v1/users/...             # Admin user management
/api/v1/departments/...       # Admin
/api/v1/courses/...           # Admin CRUD; professor/student read
/api/v1/attendance/...        # Professor write; student/admin read
/api/v1/marks/...             # Professor write; student read own
/api/v1/profile/...           # Student self-service
/api/v1/notifications/...     # In-app feed + read status
/api/v1/notifications/devices # FCM token register / unregister
/api/v1/uploads/...           # Avatar upload
/api/v1/health                # Public health check
```

### 10.2 Endpoint Map

| Module | Method | Path | Role |
|--------|--------|------|------|
| Auth | POST | `/auth/login` | Public |
| Auth | POST | `/auth/oauth/google` | Public |
| Auth | POST | `/auth/oauth/apple` | Public |
| Auth | POST | `/auth/refresh` | Public |
| Auth | POST | `/auth/logout` | Auth |
| Users | GET/POST/PATCH/DELETE | `/users` | Admin |
| Departments | CRUD | `/departments` | Admin |
| Courses | CRUD | `/courses` | Admin |
| Courses | GET | `/courses/my` | Professor |
| Courses | GET | `/courses/enrolled` | Student |
| Enrollments | POST/DELETE | `/courses/{id}/enrollments` | Admin |
| Attendance | POST | `/attendance` | Professor |
| Attendance | GET | `/attendance/me` | Student |
| Attendance | GET | `/attendance/course/{id}` | Admin, Professor |
| Marks | POST | `/marks` | Professor |
| Marks | GET | `/marks/me` | Student |
| Profile | GET/PATCH | `/profile` | Student |
| Uploads | POST | `/uploads/avatar` | Student |
| Notifications | GET/PATCH | `/notifications` | Auth |
| Notifications | POST | `/notifications/devices` | Auth |
| Notifications | DELETE | `/notifications/devices/{token}` | Auth |
| Health | GET | `/health` | Public |

---

## 11. Frontend Design

### 11.1 Folder Structure

```
frontend/src/
├── main.tsx
├── App.tsx
├── api/
│   ├── client.ts             # Axios instance + interceptors
│   ├── auth.ts               # login + oauth/google + oauth/apple
│   ├── users.ts
│   ├── departments.ts
│   ├── courses.ts
│   ├── attendance.ts
│   ├── marks.ts
│   ├── profile.ts
│   └── notifications.ts      # feed + FCM device register
├── components/
│   ├── Layout.tsx
│   ├── Sidebar.tsx
│   ├── ProtectedRoute.tsx
│   ├── DataTable.tsx
│   ├── FileUpload.tsx
│   ├── GoogleSignInButton.tsx
│   └── AppleSignInButton.tsx
├── lib/
│   └── firebase.ts           # Firebase app + messaging init
├── pages/
│   ├── LoginPage.tsx         # email + Google + Apple buttons
│   ├── admin/
│   │   ├── UsersPage.tsx
│   │   ├── DepartmentsPage.tsx
│   │   └── CoursesPage.tsx
│   ├── student/
│   │   ├── DashboardPage.tsx
│   │   ├── ProfilePage.tsx
│   │   ├── MarksPage.tsx
│   │   └── AttendancePage.tsx
│   └── professor/
│       ├── CoursesPage.tsx
│       ├── MarkEntryPage.tsx
│       └── AttendancePage.tsx
├── hooks/
│   ├── useAuth.ts
│   └── useFcmToken.ts        # permission, token, register with API
├── context/
│   └── AuthContext.tsx
├── types/
│   └── index.ts                # Shared TS interfaces
├── routes/
│   └── index.tsx
└── utils/
    └── format.ts

frontend/public/
└── firebase-messaging-sw.js    # FCM background handler
```

### 11.2 Conventions

| Choice | Why |
|--------|-----|
| **TanStack Query** | Server state, caching, loading/error states — industry standard |
| **Axios interceptors** | Attach JWT; on 401 try refresh once |
| **`pages/` by role** | Simple; no micro-frontends |
| **`ProtectedRoute`** | Redirect to login; check `user.role` |
| **No Redux/Zustand** | Auth in Context; everything else from Query |
| **Firebase messaging SW** | Required for web push when tab is in background |

### 11.3 Auth on Frontend

```typescript
// api/client.ts — simplified
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});
```

Role-based routing:

```tsx
<Route element={<ProtectedRoute roles={['admin']} />}>
  <Route path="/admin/users" element={<UsersPage />} />
</Route>
```

### 11.4 OAuth on Frontend

```typescript
// Google — @react-oauth/google or GIS script
const loginWithGoogle = async (credentialResponse) => {
  const { data } = await api.post('/auth/oauth/google', {
    id_token: credentialResponse.credential,
  });
  saveTokens(data);
};

// Apple — Apple JS SDK
const loginWithApple = async (response) => {
  const { data } = await api.post('/auth/oauth/apple', {
    id_token: response.authorization.id_token,
    full_name: response.user?.name, // first login only
  });
  saveTokens(data);
};
```

After any login path (email, Google, Apple), call `useFcmToken()` to register device for push.

---

## 12. Deployment Architecture

### 12.1 Deployment Diagram

```mermaid
flowchart LR
    DEV["Developer"] -->|git push| GH["GitHub"]
    GH -->|GitHub Actions| TEST["pytest + lint"]
    GH -->|auto deploy| VERCEL["Vercel — React SPA"]
    GH -->|auto deploy| RENDER["Render — FastAPI"]
    RENDER --> NEON["Neon PostgreSQL"]
    RENDER --> CLD["Cloudinary"]
    RENDER --> FCM["Firebase FCM"]
    VERCEL -->|API calls| RENDER
    FCM -->|push| USER
    USER["Browser"] --> VERCEL
```

| Service | Free Tier | Purpose |
|---------|-----------|---------|
| **Vercel** | Hobby | Static React build, CDN, HTTPS |
| **Render** | Free web service | FastAPI container (sleeps after inactivity) |
| **Neon** | Free | Managed Postgres, connection string for asyncpg |
| **Cloudinary** | Free | Image storage (~25 credits/month) |
| **Firebase** | Spark (free) | FCM push notifications |
| **Google Cloud Console** | Free | OAuth 2.0 Client ID for Google Sign-In |
| **Apple Developer** | Free tier for Sign in with Apple | Apple Services ID + key |
| **GitHub Actions** | Free for public repos | CI on every PR |

### 12.2 Environment Variables

**Backend (Render):**

```bash
# App
ENVIRONMENT=production
DEBUG=false
API_PREFIX=/api/v1
ALLOWED_ORIGINS=["https://your-app.vercel.app"]

# Database (Neon — use pooled connection string)
DATABASE_URL=postgresql+asyncpg://user:pass@ep-xxx.region.aws.neon.tech/neondb?sslmode=require

# JWT
JWT_SECRET_KEY=your-32-char-minimum-secret-key-here
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=15
JWT_REFRESH_TOKEN_EXPIRE_DAYS=7

# Cloudinary
CLOUDINARY_CLOUD_NAME=xxx
CLOUDINARY_API_KEY=xxx
CLOUDINARY_API_SECRET=xxx

# OAuth2 — Google
GOOGLE_CLIENT_ID=xxx.apps.googleusercontent.com

# OAuth2 — Apple
APPLE_CLIENT_ID=com.yourapp.service
APPLE_TEAM_ID=XXXXXXXXXX
APPLE_KEY_ID=XXXXXXXXXX
APPLE_PRIVATE_KEY=-----BEGIN PRIVATE KEY-----\n...\n-----END PRIVATE KEY-----

# Firebase Admin (FCM) — paste full service account JSON as single line or use Render secret file
FIREBASE_CREDENTIALS_JSON={"type":"service_account",...}
```

**Frontend (Vercel):**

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

**Local (`.env.example`):**

```bash
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/college_portal
JWT_SECRET_KEY=dev-secret-key-change-in-production-min-32-chars
ALLOWED_ORIGINS=["http://localhost:5173"]
CLOUDINARY_CLOUD_NAME=
CLOUDINARY_API_KEY=
CLOUDINARY_API_SECRET=
GOOGLE_CLIENT_ID=
APPLE_CLIENT_ID=
APPLE_TEAM_ID=
APPLE_KEY_ID=
APPLE_PRIVATE_KEY=
FIREBASE_CREDENTIALS_JSON=
```

---

## 13. Docker Setup

### 13.1 Dockerfile (Backend)

```dockerfile
# backend/Dockerfile
FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libpq-dev && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml ./
RUN pip install --no-cache-dir .

COPY . .

ENV PYTHONUNBUFFERED=1
EXPOSE 8000

CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
```

### 13.2 docker-compose.yml (Local Dev)

```yaml
services:
  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
      POSTGRES_DB: college_portal
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data

  api:
    build: ./backend
    ports:
      - "8000:8000"
    env_file: .env
    environment:
      DATABASE_URL: postgresql+asyncpg://postgres:postgres@db:5432/college_portal
    depends_on:
      - db
    volumes:
      - ./backend:/app
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

volumes:
  pgdata:
```

### 13.3 Render Configuration

**`backend/render.yaml`** (Blueprint — optional):

```yaml
services:
  - type: web
    name: college-portal-api
    runtime: docker
    dockerfilePath: ./backend/Dockerfile
    dockerContext: ./backend
    plan: free
    healthCheckPath: /api/v1/health
    envVars:
      - key: DATABASE_URL
        sync: false  # Set manually — link Neon in Render dashboard
      - key: JWT_SECRET_KEY
        generateValue: true
      - key: ALLOWED_ORIGINS
        value: '["https://your-app.vercel.app"]'
      - key: CLOUDINARY_CLOUD_NAME
        sync: false
      - key: CLOUDINARY_API_KEY
        sync: false
      - key: CLOUDINARY_API_SECRET
        sync: false
      - key: GOOGLE_CLIENT_ID
        sync: false
      - key: APPLE_CLIENT_ID
        sync: false
      - key: FIREBASE_CREDENTIALS_JSON
        sync: false
```

**Manual Render setup:**

1. New **Web Service** → Connect GitHub repo → Root directory: `backend`
2. Runtime: **Docker**
3. Add env vars from §12.2
4. Health check path: `/api/v1/health`

### 13.4 Vercel Configuration

**`frontend/vercel.json`:**

```json
{
  "rewrites": [
    { "source": "/(.*)", "destination": "/index.html" }
  ],
  "headers": [
    {
      "source": "/(.*)",
      "headers": [
        { "key": "X-Content-Type-Options", "value": "nosniff" }
      ]
    }
  ]
}
```

**Vercel project settings:**

- Framework preset: **Vite**
- Root directory: `frontend`
- Build command: `npm run build`
- Output directory: `dist`
- Environment: `VITE_API_BASE_URL`

---

## 14. CI/CD Setup

**`.github/workflows/ci.yml`:**

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  backend:
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: backend

    services:
      postgres:
        image: postgres:16-alpine
        env:
          POSTGRES_USER: postgres
          POSTGRES_PASSWORD: postgres
          POSTGRES_DB: test_db
        ports:
          - 5432:5432
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5

    steps:
      - uses: actions/checkout@v4

      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"

      - name: Install dependencies
        run: pip install ".[dev]"

      - name: Lint
        run: ruff check .

      - name: Test
        env:
          DATABASE_URL: postgresql+asyncpg://postgres:postgres@localhost:5432/test_db
          JWT_SECRET_KEY: test-secret-key-for-ci-minimum-32-chars
        run: pytest -v

  frontend:
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: frontend

    steps:
      - uses: actions/checkout@v4

      - uses: actions/setup-node@v4
        with:
          node-version: "20"
          cache: npm
          cache-dependency-path: frontend/package-lock.json

      - run: npm ci
      - run: npm run lint
      - run: npm run build
```

**Deploy flow:**

- **Vercel:** Connect repo → auto-deploy `frontend/` on push to `main`
- **Render:** Connect repo → auto-deploy `backend/` on push to `main`
- **Neon:** Create project → copy connection string → paste in Render env

No separate deploy job needed if both platforms watch GitHub directly.

---

## 15. Development Roadmap

### Sprint 0 — Base Setup (see [backend-base-setup.md](docs/backend-base-setup.md))

| Deliverable | Notes |
|-------------|-------|
| Docker Compose | postgres, redis, localstack |
| FastAPI skeleton | health endpoint, config, Alembic |
| Integration stubs | `google_oauth.py`, `apple_oauth.py`, `firebase_client.py` |
| Env placeholders | OAuth + Firebase vars in `.env.example` |
| justfile | `just up`, `just down`, `just db-upgrade`, etc. |

### Phase 1 — Backend (6 weeks)

| Week | Focus | Deliverables |
|------|-------|--------------|
| **1** | Foundation | Base setup commit, `users` + `roles` + `oauth_accounts`, health endpoint |
| **2** | Auth | Email login, Google/Apple OAuth, JWT deps, RBAC, pytest auth tests |
| **3** | Admin core | Departments, courses, admin user CRUD, enrollments |
| **4** | Academic ops | Attendance + marks services, professor guards, grade helper |
| **5** | Notifications | Notification model, FCM token register, push on mark/attendance events |
| **6** | Polish + deploy | Profile + Cloudinary upload, deploy Render + Neon + Firebase |

### Phase 2 — Frontend (5 weeks)

| Week | Focus | Deliverables |
|------|-------|--------------|
| **7** | Shell | Vite + TS, AuthContext, email + OAuth login buttons, layout |
| **8** | Admin UI | Users, departments, courses tables (TanStack Query) |
| **9** | Student UI | Profile, marks, attendance, FCM + notification bell |
| **10** | Professor UI | Course list, mark entry, attendance forms |
| **11** | Deploy + polish | Vercel deploy, Firebase SW, responsive layout, README demo |

### Optional Future Enhancements (post-MVP)

- Email notifications via Resend free tier (sync HTTP call, no Celery)
- PDF marksheet export (WeasyPrint, generated on-demand in request)
- Simple admin dashboard counts (total students, avg attendance — one SQL query)

---

## 16. Resume-Worthy Project Description

### One-liner

**College Portal** — Full-stack academic management system with FastAPI, PostgreSQL, JWT + OAuth2 (Google/Apple), Firebase FCM, and React; deployed free on Render, Neon, Vercel, and Firebase.

### Bullet points (resume)

- Built a **REST API with FastAPI** using **async SQLAlchemy 2.0** and **Alembic** migrations on **PostgreSQL (Neon)**.
- Implemented **JWT authentication** with email/password plus **OAuth2 (Google & Apple Sign In)** and **role-based access control**.
- Integrated **Firebase Cloud Messaging** for push notifications alongside an in-app notification feed.
- Designed a normalized schema for **departments, courses, enrollments, attendance, and marks** with appropriate indexes and foreign keys.
- Structured backend as **Router → Service → Database** with **Pydantic v2** validation and dependency injection.
- Integrated **Cloudinary** for secure profile image uploads via backend-validated multipart endpoints.
- Developed a **React + TypeScript** SPA with **TanStack Query**, **React Router**, and role-protected routes.
- Containerized the API with **Docker** and set up **GitHub Actions CI** (pytest, ruff, frontend build).
- Deployed full stack on **free tiers**: Render (API), Vercel (frontend), Neon (database), Firebase (FCM).

### Interview talking points

1. **Why Router → Service → DB?** Thin controllers, testable business logic, clear data flow.
2. **How does RBAC work?** JWT carries role; FastAPI dependencies enforce route-level access; services enforce resource ownership.
3. **Why async SQLAlchemy?** Non-blocking I/O under concurrent requests; FastAPI native async.
4. **How would you scale this?** Read replicas for reporting, Redis cache for hot reads, background queue for emails — you know the patterns but chose simplicity for MVP.
5. **Trade-offs you made:** No Celery (sync FCM send), single DB (no replica), OAuth tokens verified server-side then exchanged for app JWT.
6. **How does OAuth work?** Client gets provider ID token → backend verifies with Google/Apple public keys → upserts user → issues own JWT.
7. **How does FCM work?** Device token stored in DB → notification service writes row + calls Firebase Admin SDK multicast.

---

## Quick Reference

```
HTTP endpoint     → app/api/v1/<feature>.py
SQLAlchemy model  → app/models/<feature>.py
Pydantic schema   → app/schemas/<feature>.py
Business logic    → app/services/<feature>_service.py
OAuth / FCM       → app/integrations/
Config / JWT      → app/core/
DB session        → app/db/session.py
Frontend page     → src/pages/<role>/
API call          → src/api/<feature>.ts
Firebase / FCM    → src/lib/firebase.ts + public/firebase-messaging-sw.js
Base setup plan   → docs/backend-base-setup.md
```

---

*Last updated: June 2026 — Portfolio & Learning Edition*
