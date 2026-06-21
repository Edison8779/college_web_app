# College Portal — Architecture (Portfolio & Learning Edition)

> Role-based college management API and React frontend for a fresher backend engineer portfolio.  
> Demonstrates FastAPI, async SQLAlchemy, JWT + RBAC, and free-tier deployment — without enterprise infrastructure.  
> **Timeline:** Backend — 6 weeks · Frontend — 5 weeks · **Total:** ~11 weeks

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [What Was Over-Engineered (and Why It Was Removed)](#2-what-was-over-engineered-and-why-it-was-removed)
3. [High-Level Architecture](#3-high-level-architecture)
4. [Request Flow](#4-request-flow)
5. [Backend Design](#5-backend-design)
6. [Authentication & Authorization](#6-authentication--authorization)
7. [File Uploads](#7-file-uploads)
8. [Database Design](#8-database-design)
9. [API Surface](#9-api-surface)
10. [Frontend Design](#10-frontend-design)
11. [Deployment Architecture](#11-deployment-architecture)
12. [Docker Setup](#12-docker-setup)
13. [CI/CD Setup](#13-cicd-setup)
14. [Development Roadmap](#14-development-roadmap)
15. [Resume-Worthy Project Description](#15-resume-worthy-project-description)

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
| Cloudinary for files | Free tier; no S3 presigned URL complexity |
| Sync notifications | Create DB rows on write; no Celery/Redis |
| Monorepo, two deployables | Backend on Render, frontend on Vercel — both free |

**Tech stack:**

| Layer | Technology |
|-------|------------|
| Backend | Python 3.12+, FastAPI, SQLAlchemy 2.0 Async, Alembic, Pydantic v2, PyJWT |
| Database | PostgreSQL (Neon) |
| Frontend | React 18, TypeScript, Vite, React Router, TanStack Query, Axios |
| Files | Cloudinary |
| Containers | Docker (local dev + Render deploy) |
| Hosting | Vercel (frontend) + Render (backend) + Neon (DB) |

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
    end

    subgraph API["Backend — FastAPI (Render)"]
        ROUTER["API Routers"]
        SVC["Services"]
        ROUTER --> SVC
    end

    subgraph Data["Data & Storage"]
        PG["Neon PostgreSQL"]
        CLD["Cloudinary"]
    end

    WEB -->|HTTPS + JWT| ROUTER
    SVC --> PG
    SVC -->|Upload avatar/docs| CLD
```

### Layer Responsibilities

| Layer | Responsibility |
|-------|----------------|
| **React SPA** | Login, role guards, forms, tables, TanStack Query caching |
| **API Routers** | HTTP, validation, auth dependencies, call services |
| **Services** | Business rules, DB queries, commits |
| **PostgreSQL** | All persistent data |
| **Cloudinary** | Profile images and uploaded documents |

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
│   │   │       ├── auth.py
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
│   │   │   ├── user_service.py
│   │   │   ├── department_service.py
│   │   │   ├── course_service.py
│   │   │   ├── attendance_service.py
│   │   │   ├── mark_service.py
│   │   │   ├── profile_service.py
│   │   │   ├── notification_service.py
│   │   │   └── upload_service.py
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

---

## 7. File Uploads

### 7.1 Flow (Cloudinary)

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

## 8. Database Design

### 8.1 Entity Relationship Diagram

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
        timestamp created_at
    }
```

### 8.2 Table Relationships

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
| `users` → `notifications` | 1:N | In-app notifications only |

### 8.3 Recommended Indexes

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

### 8.4 Supporting Tables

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

## 9. API Surface

### 9.1 URL Convention

```
/api/v1/auth/...           # Login, refresh (public)
/api/v1/users/...          # Admin user management
/api/v1/departments/...    # Admin
/api/v1/courses/...        # Admin CRUD; professor/student read
/api/v1/attendance/...     # Professor write; student/admin read
/api/v1/marks/...          # Professor write; student read own
/api/v1/profile/...        # Student self-service
/api/v1/notifications/...  # Authenticated users
/api/v1/uploads/...        # Avatar upload
/api/v1/health             # Public health check
```

### 9.2 Endpoint Map

| Module | Method | Path | Role |
|--------|--------|------|------|
| Auth | POST | `/auth/login` | Public |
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
| Health | GET | `/health` | Public |

---

## 10. Frontend Design

### 10.1 Folder Structure

```
frontend/src/
├── main.tsx
├── App.tsx
├── api/
│   ├── client.ts             # Axios instance + interceptors
│   ├── auth.ts
│   ├── users.ts
│   ├── departments.ts
│   ├── courses.ts
│   ├── attendance.ts
│   ├── marks.ts
│   ├── profile.ts
│   └── notifications.ts
├── components/
│   ├── Layout.tsx
│   ├── Sidebar.tsx
│   ├── ProtectedRoute.tsx
│   ├── DataTable.tsx
│   └── FileUpload.tsx
├── pages/
│   ├── LoginPage.tsx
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
│   └── useAuth.ts
├── context/
│   └── AuthContext.tsx
├── types/
│   └── index.ts                # Shared TS interfaces
├── routes/
│   └── index.tsx
└── utils/
    └── format.ts
```

### 10.2 Conventions

| Choice | Why |
|--------|-----|
| **TanStack Query** | Server state, caching, loading/error states — industry standard |
| **Axios interceptors** | Attach JWT; on 401 try refresh once |
| **`pages/` by role** | Simple; no micro-frontends |
| **`ProtectedRoute`** | Redirect to login; check `user.role` |
| **No Redux/Zustand** | Auth in Context; everything else from Query |

### 10.3 Auth on Frontend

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

---

## 11. Deployment Architecture

### 11.1 Deployment Diagram

```mermaid
flowchart LR
    DEV["Developer"] -->|git push| GH["GitHub"]
    GH -->|GitHub Actions| TEST["pytest + lint"]
    GH -->|auto deploy| VERCEL["Vercel — React SPA"]
    GH -->|auto deploy| RENDER["Render — FastAPI"]
    RENDER --> NEON["Neon PostgreSQL"]
    RENDER --> CLD["Cloudinary"]
    VERCEL -->|API calls| RENDER
    USER["Browser"] --> VERCEL
```

| Service | Free Tier | Purpose |
|---------|-----------|---------|
| **Vercel** | Hobby | Static React build, CDN, HTTPS |
| **Render** | Free web service | FastAPI container (sleeps after inactivity) |
| **Neon** | Free | Managed Postgres, connection string for asyncpg |
| **Cloudinary** | Free | Image storage (~25 credits/month) |
| **GitHub Actions** | Free for public repos | CI on every PR |

### 11.2 Environment Variables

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
```

**Frontend (Vercel):**

```bash
VITE_API_BASE_URL=https://your-api.onrender.com/api/v1
```

**Local (`.env.example`):**

```bash
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/college_portal
JWT_SECRET_KEY=dev-secret-key-change-in-production-min-32-chars
ALLOWED_ORIGINS=["http://localhost:5173"]
CLOUDINARY_CLOUD_NAME=
CLOUDINARY_API_KEY=
CLOUDINARY_API_SECRET=
```

---

## 12. Docker Setup

### 12.1 Dockerfile (Backend)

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

### 12.2 docker-compose.yml (Local Dev)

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

### 12.3 Render Configuration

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
```

**Manual Render setup:**

1. New **Web Service** → Connect GitHub repo → Root directory: `backend`
2. Runtime: **Docker**
3. Add env vars from §11.2
4. Health check path: `/api/v1/health`

### 12.4 Vercel Configuration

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

## 13. CI/CD Setup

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

## 14. Development Roadmap

### Phase 1 — Backend (6 weeks)

| Week | Focus | Deliverables |
|------|-------|--------------|
| **1** | Foundation | FastAPI project, Docker Compose, Alembic, `users` + `roles`, health endpoint |
| **2** | Auth | Login, refresh, logout, JWT deps, RBAC helpers, pytest auth tests |
| **3** | Admin core | Departments, courses, admin user CRUD, enrollments |
| **4** | Academic ops | Attendance + marks services, professor guards, grade helper |
| **5** | Student features | Profile, Cloudinary avatar upload, notifications model |
| **6** | Polish + deploy | Error handling, OpenAPI docs, deploy to Render + Neon |

### Phase 2 — Frontend (5 weeks)

| Week | Focus | Deliverables |
|------|-------|--------------|
| **7** | Shell | Vite + TS, AuthContext, Axios client, login, layout |
| **8** | Admin UI | Users, departments, courses tables (TanStack Query) |
| **9** | Student UI | Profile, marks, attendance pages |
| **10** | Professor UI | Course list, mark entry, attendance forms |
| **11** | Deploy + polish | Vercel deploy, responsive layout, README demo GIF |

### Optional Future Enhancements (post-MVP)

- Email notifications via Resend free tier (sync HTTP call, no Celery)
- PDF marksheet export (WeasyPrint, generated on-demand in request)
- Simple admin dashboard counts (total students, avg attendance — one SQL query)

---

## 15. Resume-Worthy Project Description

### One-liner

**College Portal** — Full-stack academic management system with FastAPI, PostgreSQL, JWT RBAC, and React; deployed free on Render, Neon, and Vercel.

### Bullet points (resume)

- Built a **REST API with FastAPI** using **async SQLAlchemy 2.0** and **Alembic** migrations on **PostgreSQL (Neon)**.
- Implemented **JWT authentication** with access/refresh tokens and **role-based access control** (Admin, Student, Professor).
- Designed a normalized schema for **departments, courses, enrollments, attendance, and marks** with appropriate indexes and foreign keys.
- Structured backend as **Router → Service → Database** with **Pydantic v2** validation and dependency injection.
- Integrated **Cloudinary** for secure profile image uploads via backend-validated multipart endpoints.
- Developed a **React + TypeScript** SPA with **TanStack Query**, **React Router**, and role-protected routes.
- Containerized the API with **Docker** and set up **GitHub Actions CI** (pytest, ruff, frontend build).
- Deployed full stack on **free tiers**: Render (API), Vercel (frontend), Neon (database).

### Interview talking points

1. **Why Router → Service → DB?** Thin controllers, testable business logic, clear data flow.
2. **How does RBAC work?** JWT carries role; FastAPI dependencies enforce route-level access; services enforce resource ownership.
3. **Why async SQLAlchemy?** Non-blocking I/O under concurrent requests; FastAPI native async.
4. **How would you scale this?** Read replicas for reporting, Redis cache for hot reads, background queue for emails — you know the patterns but chose simplicity for MVP.
5. **Trade-offs you made:** No Celery (sync notifications), single DB (no replica), no audit table (logging instead).

---

## Quick Reference

```
HTTP endpoint     → app/api/v1/<feature>.py
SQLAlchemy model  → app/models/<feature>.py
Pydantic schema   → app/schemas/<feature>.py
Business logic    → app/services/<feature>_service.py
Config / JWT      → app/core/
DB session        → app/db/session.py
Frontend page     → src/pages/<role>/
API call          → src/api/<feature>.ts
```

---

*Last updated: June 2026 — Portfolio & Learning Edition*
