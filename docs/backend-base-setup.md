# Backend Base Setup Plan

> **Sprint 0** — Scaffold the College Portal backend: Docker local stack, folder structure, config, health check, and first git commit.  
> **Reference:** [college_portel.md](../college_portel.md) (Portfolio & Learning Edition)  
> **Estimated time:** 1–2 days

---

## Table of Contents

1. [Goal](#1-goal)
2. [Local vs Production Infrastructure](#2-local-vs-production-infrastructure)
3. [OAuth2 & Firebase in Base Setup](#3-oauth2--firebase-in-base-setup)
4. [Docker Services](#4-docker-services)
5. [Repository Layout (Initial Commit)](#5-repository-layout-initial-commit)
6. [File Templates](#6-file-templates)
7. [Setup Steps](#7-setup-steps)
8. [Initial Commit Checklist](#8-initial-commit-checklist)
9. [Verification](#9-verification)
10. [Justfile — Command Reference](#10-justfile--command-reference)
11. [What Comes Next (Sprint 1)](#11-what-comes-next-sprint-1)

---

## 1. Goal

Create a **runnable backend skeleton** with:

- FastAPI app that starts and responds to `/api/v1/health`
- PostgreSQL via Docker (required from day one)
- Redis via Docker (optional wiring — ready for cache / token blacklist later)
- LocalStack via Docker (S3-compatible local storage — no real AWS account needed in dev)
- Alembic initialized (empty migrations folder, env wired to models)
- Pydantic-settings config loading from `.env`
- Base folder structure: `Router → Service → Database`
- **OAuth2 stubs** — Google + Apple config + `google_oauth.py` / `apple_oauth.py` (verify in Sprint 1)
- **Firebase FCM stub** — `firebase_client.py` + config (push in Sprint 5)
- `.gitignore`, `.env.example`, justfile, README, and CI stub

**Out of scope for this commit:** OAuth routes, FCM push sending, business models, feature routes, frontend.

**OAuth / FCM in base setup:** Env vars, integration stub files, and health checks are included so later sprints add routes/models without restructuring.

---

## 2. Local vs Production Infrastructure

| Concern | Local (Docker) | Production (free tier) |
|---------|----------------|------------------------|
| **Database** | PostgreSQL 16 container | Neon PostgreSQL |
| **File storage** | LocalStack S3 (`college-portal-uploads` bucket) | Cloudinary |
| **Cache / sessions** | Redis 7 container (wired, not required yet) | Not used in MVP |
| **OAuth2 login** | Real Google/Apple consoles (optional locally) | Google Cloud + Apple Developer |
| **Push notifications** | Firebase project (optional locally) | Firebase FCM (Spark free tier) |
| **API** | Uvicorn with `--reload` on host or in container | Render Docker web service |

LocalStack and Redis are **dev-only**. OAuth and Firebase use **cloud consoles** — no Docker images. Leave env vars empty locally; health reports `skipped`.

```mermaid
flowchart LR
    subgraph Local["Local Dev — docker compose"]
        API["FastAPI :8000"]
        PG["PostgreSQL :5432"]
        RD["Redis :6379"]
        LS["LocalStack S3 :4566"]
    end

    subgraph Cloud["Cloud — console setup"]
        GOOG["Google OAuth"]
        APPL["Apple Sign In"]
        FCM["Firebase FCM"]
    end

    API --> PG
    API -.->|optional| RD
    API -.->|file uploads dev| LS
    API -.->|Sprint 1+| GOOG & APPL
    API -.->|Sprint 5+| FCM
```

---

## 3. OAuth2 & Firebase in Base Setup

### 3.1 What Gets Scaffolded Now vs Later

| Component | Sprint 0 (base) | Sprint 1 (OAuth) | Sprint 5 (FCM) |
|-----------|-----------------|------------------|----------------|
| Env vars in `.env.example` | Yes | Fill real values | Fill Firebase JSON |
| `google_oauth.py` / `apple_oauth.py` | Stub + `is_configured()` | Full token verify | — |
| `firebase_client.py` | Stub + `is_configured()` | — | `send_push()` |
| Health endpoint | `oauth`, `firebase` status | Same | Same |
| Auth routes | Not mounted | `POST /auth/oauth/google`, `/apple` | — |
| DB tables | — | `oauth_accounts` | `fcm_device_tokens` |

### 3.2 Provider Console Setup (one-time)

| Provider | Console | What to create |
|----------|---------|----------------|
| **Google** | [Google Cloud Console](https://console.cloud.google.com/) | OAuth 2.0 Client ID (Web). Authorized origins: `http://localhost:5173`, production Vercel URL |
| **Apple** | [Apple Developer](https://developer.apple.com/) | Services ID, Sign in with Apple key (.p8), redirect URI |
| **Firebase** | [Firebase Console](https://console.firebase.google.com/) | Web app → copy config to Vercel env. Project Settings → Service Accounts → generate JSON for backend |

### 3.3 Secrets — never commit

```gitignore
firebase-service-account.json
*.p8
AuthKey_*.p8
```

Use `FIREBASE_CREDENTIALS_JSON` as a Render env var (single-line JSON), not a repo file.

---

## 4. Docker Services

### 4.1 Service Overview

| Service | Image | Port | Purpose |
|---------|-------|------|---------|
| `postgres` | `postgres:16-alpine` | `5432` | Primary database |
| `redis` | `redis:7-alpine` | `6379` | Cache / future JWT blacklist |
| `localstack` | `localstack/localstack:3` | `4566` | S3-compatible object storage |
| `api` | Built from `backend/Dockerfile` | `8000` | FastAPI (optional in compose — can run on host) |

### 4.2 Root `docker-compose.yml`

Create at repository root:

```yaml
services:
  postgres:
    image: postgres:16-alpine
    container_name: college_portal_postgres
    environment:
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
      POSTGRES_DB: college_portal
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres -d college_portal"]
      interval: 5s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    container_name: college_portal_redis
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 5s
      timeout: 3s
      retries: 5

  localstack:
    image: localstack/localstack:3
    container_name: college_portal_localstack
    ports:
      - "4566:4566"
    environment:
      SERVICES: s3
      DEBUG: "0"
      AWS_DEFAULT_REGION: ap-south-1
    volumes:
      - localstack_data:/var/lib/localstack
      - ./docker/localstack/init-s3.sh:/etc/localstack/init/ready.d/init-s3.sh
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:4566/_localstack/health"]
      interval: 10s
      timeout: 5s
      retries: 5

  api:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: college_portal_api
    ports:
      - "8000:8000"
    env_file:
      - .env
    environment:
      DATABASE_URL: postgresql+asyncpg://postgres:postgres@postgres:5432/college_portal
      REDIS_URL: redis://redis:6379/0
      AWS_ENDPOINT_URL: http://localstack:4566
      AWS_ACCESS_KEY_ID: test
      AWS_SECRET_ACCESS_KEY: test
      AWS_S3_BUCKET: college-portal-uploads
      AWS_S3_REGION: ap-south-1
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
      localstack:
        condition: service_healthy
    volumes:
      - ./backend:/app
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

volumes:
  postgres_data:
  redis_data:
  localstack_data:
```

### 4.3 LocalStack S3 Init Script

Create `docker/localstack/init-s3.sh`:

```bash
#!/bin/bash
awslocal s3 mb s3://college-portal-uploads 2>/dev/null || true
awslocal s3api put-bucket-cors --bucket college-portal-uploads --cors-configuration '{
  "CORSRules": [{
    "AllowedHeaders": ["*"],
    "AllowedMethods": ["GET", "PUT", "POST", "DELETE", "HEAD"],
    "AllowedOrigins": ["*"],
    "ExposeHeaders": ["ETag"]
  }]
}'
echo "S3 bucket college-portal-uploads ready"
```

Make executable on Linux/macOS: `chmod +x docker/localstack/init-s3.sh`  
On Windows, Git Bash or WSL handles the script when mounted into LocalStack.

### 4.4 Dev Workflow Options

| Mode | Command | When to use |
|------|---------|-------------|
| **Infra only** | `docker compose up postgres redis localstack -d` | Run API on host with hot reload |
| **Full stack** | `docker compose up -d` | Everything containerized |
| **Reset data** | `docker compose down -v` | Fresh DB + S3 |

---

## 5. Repository Layout (Initial Commit)

Every file below should exist in the **first commit**. Feature modules are stubs (empty or minimal).

```
college-portal/
├── .gitignore
├── .env.example
├── justfile                        # Dev commands: just up, just down, just db-upgrade, …
├── docker-compose.yml
├── README.md
│
├── docker/
│   └── localstack/
│       └── init-s3.sh
│
├── .github/
│   └── workflows/
│       └── ci.yml                    # lint + health smoke (no DB tests yet)
│
└── backend/
    ├── .dockerignore
    ├── Dockerfile
    ├── pyproject.toml
    ├── alembic.ini
    │
    ├── alembic/
    │   ├── env.py
    │   ├── script.py.mako
    │   └── versions/
    │       └── .gitkeep
    │
    ├── app/
    │   ├── __init__.py
    │   ├── main.py
    │   │
    │   ├── api/
    │   │   ├── __init__.py
    │   │   ├── deps.py
    │   │   └── v1/
    │   │       ├── __init__.py
    │   │       ├── router.py
    │   │       └── health.py
    │   │
    │   ├── core/
    │   │   ├── __init__.py
    │   │   ├── config.py
    │   │   ├── constants.py
    │   │   └── exceptions.py
    │   │
    │   ├── db/
    │   │   ├── __init__.py
    │   │   ├── base.py
    │   │   └── session.py
    │   │
    │   ├── models/
    │   │   └── __init__.py           # empty — models added Sprint 1
    │   │
    │   ├── schemas/
    │   │   ├── __init__.py
    │   │   └── health.py
    │   │
    │   ├── services/
    │   │   ├── __init__.py
    │   │   └── health_service.py
    │   │
    │   └── integrations/
    │       ├── __init__.py
    │       ├── redis_client.py
    │       ├── s3_client.py
    │       ├── google_oauth.py       # stub — Sprint 1
    │       ├── apple_oauth.py        # stub — Sprint 1
    │       └── firebase_client.py    # stub — Sprint 5
    │
    └── tests/
        ├── __init__.py
        ├── conftest.py
        └── test_health.py
```

### Folder Purpose (base commit only)

| Path | Exists because |
|------|----------------|
| `app/api/` | HTTP routes; only `health` implemented |
| `app/core/` | Settings, enums, shared errors |
| `app/db/` | SQLAlchemy engine + session factory |
| `app/models/` | Empty package — Alembic imports from here later |
| `app/schemas/` | Pydantic response models |
| `app/services/` | Business logic; `health_service` checks DB/Redis/S3/OAuth/FCM config |
| `app/integrations/` | Third-party clients: S3, Redis, Google OAuth, Apple OAuth, Firebase |
| `docker/localstack/` | S3 bucket bootstrap on container start |
| `alembic/` | Migration tooling ready before first model |

---

## 6. File Templates

### 6.1 `.gitignore` (root)

```gitignore
# Python
__pycache__/
*.py[cod]
*.egg-info/
.venv/
venv/
.env

# Secrets
firebase-service-account.json
*.p8
AuthKey_*.p8
.idea/
.vscode/
*.swp

# Test / coverage
.pytest_cache/
.coverage
htmlcov/

# Docker
postgres_data/

# OS
.DS_Store
Thumbs.db
```

### 6.2 `.env.example` (root)

```bash
# ── App ──────────────────────────────────────
ENVIRONMENT=development
DEBUG=true
API_PREFIX=/api/v1
ALLOWED_ORIGINS=["http://localhost:5173","http://localhost:3000"]

# ── Database ─────────────────────────────────
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/college_portal

# ── Redis (optional — health check only in base setup) ──
REDIS_URL=redis://localhost:6379/0

# ── JWT (placeholder — used from Sprint 1) ───
JWT_SECRET_KEY=dev-secret-key-change-in-production-min-32-chars
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=15
JWT_REFRESH_TOKEN_EXPIRE_DAYS=7

# ── S3 / LocalStack (local dev) ──────────────
AWS_ENDPOINT_URL=http://localhost:4566
AWS_ACCESS_KEY_ID=test
AWS_SECRET_ACCESS_KEY=test
AWS_S3_BUCKET=college-portal-uploads
AWS_S3_REGION=ap-south-1

# ── Cloudinary (production — leave empty locally) ──
CLOUDINARY_CLOUD_NAME=
CLOUDINARY_API_KEY=
CLOUDINARY_API_SECRET=

# ── OAuth2 — Google (optional locally) ───────
GOOGLE_CLIENT_ID=

# ── OAuth2 — Apple (optional locally) ──────
APPLE_CLIENT_ID=
APPLE_TEAM_ID=
APPLE_KEY_ID=
APPLE_PRIVATE_KEY=

# ── Firebase FCM — Admin SDK (optional locally) ──
# Paste full service account JSON as single line, or leave empty
FIREBASE_CREDENTIALS_JSON=
```

Copy to `.env` before running: `cp .env.example .env`

### 6.3 `backend/pyproject.toml`

```toml
[project]
name = "college-portal-api"
version = "0.1.0"
description = "College Portal REST API"
requires-python = ">=3.12"
dependencies = [
    "fastapi>=0.115.0",
    "uvicorn[standard]>=0.32.0",
    "sqlalchemy[asyncio]>=2.0.36",
    "asyncpg>=0.30.0",
    "alembic>=1.14.0",
    "pydantic>=2.10.0",
    "pydantic-settings>=2.6.0",
    "python-jose[cryptography]>=3.3.0",
    "passlib[bcrypt]>=1.7.4",
    "python-multipart>=0.0.12",
    "redis>=5.2.0",
    "boto3>=1.35.0",
    "httpx>=0.28.0",
    "google-auth>=2.36.0",
    "firebase-admin>=6.6.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.3.0",
    "pytest-asyncio>=0.24.0",
    "ruff>=0.8.0",
]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["app"]

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]

[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "UP"]
```

### 6.4 `backend/Dockerfile`

```dockerfile
FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libpq-dev curl \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml ./
RUN pip install --no-cache-dir .

COPY . .

ENV PYTHONUNBUFFERED=1
EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### 6.5 `backend/app/core/config.py`

```python
from functools import lru_cache
from typing import Literal

from pydantic import Field, PostgresDsn, RedisDsn
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    environment: Literal["development", "staging", "production"] = "development"
    debug: bool = False
    api_prefix: str = "/api/v1"
    allowed_origins: list[str] = ["http://localhost:5173"]

    database_url: PostgresDsn
    redis_url: RedisDsn = "redis://localhost:6379/0"

    jwt_secret_key: str = Field(min_length=32)
    jwt_access_token_expire_minutes: int = 15
    jwt_refresh_token_expire_days: int = 7

    # S3 — LocalStack locally, real AWS optional
    aws_endpoint_url: str | None = None
    aws_access_key_id: str = "test"
    aws_secret_access_key: str = "test"
    aws_s3_bucket: str = "college-portal-uploads"
    aws_s3_region: str = "ap-south-1"

    # Cloudinary — production uploads
    cloudinary_cloud_name: str | None = None
    cloudinary_api_key: str | None = None
    cloudinary_api_secret: str | None = None

    # OAuth2 — Google
    google_client_id: str | None = None

    # OAuth2 — Apple
    apple_client_id: str | None = None
    apple_team_id: str | None = None
    apple_key_id: str | None = None
    apple_private_key: str | None = None

    # Firebase FCM
    firebase_credentials_json: str | None = None

    @property
    def oauth_configured(self) -> bool:
        return bool(self.google_client_id or self.apple_client_id)

    @property
    def firebase_configured(self) -> bool:
        return bool(self.firebase_credentials_json)


@lru_cache
def get_settings() -> Settings:
    return Settings()
```

### 6.6 `backend/app/db/session.py`

```python
from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import get_settings

settings = get_settings()

engine = create_async_engine(
    str(settings.database_url),
    echo=settings.debug,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10,
)

AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
```

### 6.7 `backend/app/db/base.py`

```python
from datetime import datetime

from sqlalchemy import DateTime, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
```

### 6.8 `backend/app/main.py`

```python
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.db.session import engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await engine.dispose()


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title="College Portal API",
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(api_router, prefix=settings.api_prefix)

    return app


app = create_app()
```

### 6.9 `backend/app/api/v1/health.py`

```python
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.schemas.health import HealthResponse
from app.services import health_service

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health_check(db: AsyncSession = Depends(get_db)) -> HealthResponse:
    return await health_service.check_health(db)
```

### 6.10 `backend/app/services/health_service.py`

```python
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.apple_oauth import check_apple_config
from app.integrations.firebase_client import check_firebase_config
from app.integrations.google_oauth import check_google_config
from app.integrations.redis_client import ping_redis
from app.integrations.s3_client import check_s3_bucket
from app.schemas.health import HealthResponse, ServiceStatus


async def check_health(db: AsyncSession) -> HealthResponse:
    db_status = ServiceStatus(status="ok")
    try:
        await db.execute(text("SELECT 1"))
    except Exception as exc:
        db_status = ServiceStatus(status="error", detail=str(exc))

    redis_status = await ping_redis()
    s3_status = await check_s3_bucket()
    google_status = check_google_config()
    apple_status = check_apple_config()
    firebase_status = check_firebase_config()

    core_ok = all(s.status in ("ok", "skipped") for s in [db_status, redis_status, s3_status])
    overall = "ok" if core_ok else "degraded"

    return HealthResponse(
        status=overall,
        database=db_status,
        redis=redis_status,
        s3=s3_status,
        google_oauth=google_status,
        apple_oauth=apple_status,
        firebase=firebase_status,
    )
```

### 6.11 `backend/app/schemas/health.py`

```python
from pydantic import BaseModel


class ServiceStatus(BaseModel):
    status: str  # ok | error | skipped
    detail: str | None = None


class HealthResponse(BaseModel):
    status: str
    database: ServiceStatus
    redis: ServiceStatus
    s3: ServiceStatus
    google_oauth: ServiceStatus
    apple_oauth: ServiceStatus
    firebase: ServiceStatus
```

### 6.12 `backend/app/integrations/redis_client.py`

```python
import redis.asyncio as redis

from app.core.config import get_settings

settings = get_settings()


def get_redis() -> redis.Redis:
    return redis.from_url(str(settings.redis_url), decode_responses=True)


async def ping_redis() -> "ServiceStatus":
    from app.schemas.health import ServiceStatus

    try:
        client = get_redis()
        await client.ping()
        await client.aclose()
        return ServiceStatus(status="ok")
    except Exception as exc:
        return ServiceStatus(status="error", detail=str(exc))
```

### 6.13 `backend/app/integrations/s3_client.py`

```python
import boto3
from botocore.exceptions import ClientError

from app.core.config import get_settings
from app.schemas.health import ServiceStatus

settings = get_settings()


def get_s3_client():
    kwargs = {
        "service_name": "s3",
        "region_name": settings.aws_s3_region,
        "aws_access_key_id": settings.aws_access_key_id,
        "aws_secret_access_key": settings.aws_secret_access_key,
    }
    if settings.aws_endpoint_url:
        kwargs["endpoint_url"] = settings.aws_endpoint_url
    return boto3.client(**kwargs)


async def check_s3_bucket() -> ServiceStatus:
    try:
        client = get_s3_client()
        client.head_bucket(Bucket=settings.aws_s3_bucket)
        return ServiceStatus(status="ok")
    except ClientError as exc:
        return ServiceStatus(status="error", detail=str(exc))
```

### 6.14 `backend/app/integrations/google_oauth.py`

```python
from app.core.config import get_settings
from app.schemas.health import ServiceStatus

settings = get_settings()


def is_configured() -> bool:
    return bool(settings.google_client_id)


def check_google_config() -> ServiceStatus:
    if not is_configured():
        return ServiceStatus(status="skipped", detail="GOOGLE_CLIENT_ID not set")
    return ServiceStatus(status="ok")


async def verify_id_token(id_token: str) -> dict:
    """Sprint 1: verify with google.oauth2.id_token.verify_oauth2_token."""
    raise NotImplementedError("Google OAuth verification — implement in Sprint 1")
```

### 6.15 `backend/app/integrations/apple_oauth.py`

```python
from app.core.config import get_settings
from app.schemas.health import ServiceStatus

settings = get_settings()


def is_configured() -> bool:
    return bool(settings.apple_client_id and settings.apple_team_id and settings.apple_key_id)


def check_apple_config() -> ServiceStatus:
    if not is_configured():
        return ServiceStatus(status="skipped", detail="Apple OAuth env vars not set")
    return ServiceStatus(status="ok")


async def verify_identity_token(id_token: str) -> dict:
    """Sprint 1: fetch Apple JWKS, verify iss/aud/exp."""
    raise NotImplementedError("Apple OAuth verification — implement in Sprint 1")
```

### 6.16 `backend/app/integrations/firebase_client.py`

```python
import json

from app.core.config import get_settings
from app.schemas.health import ServiceStatus

settings = get_settings()
_firebase_app = None


def is_configured() -> bool:
    return bool(settings.firebase_credentials_json)


def check_firebase_config() -> ServiceStatus:
    if not is_configured():
        return ServiceStatus(status="skipped", detail="FIREBASE_CREDENTIALS_JSON not set")
    try:
        json.loads(settings.firebase_credentials_json)
        return ServiceStatus(status="ok")
    except json.JSONDecodeError as exc:
        return ServiceStatus(status="error", detail=str(exc))


def get_firebase_app():
    """Sprint 5: firebase_admin.initialize_app(credential=...)"""
    global _firebase_app
    if not is_configured():
        return None
    raise NotImplementedError("Firebase init — implement in Sprint 5")


async def send_push(tokens: list[str], title: str, body: str, data: dict | None = None) -> None:
    """Sprint 5: messaging.send_multicast via Firebase Admin SDK."""
    if not tokens or not is_configured():
        return
    raise NotImplementedError("FCM send — implement in Sprint 5")
```

### 6.17 `backend/app/api/deps.py`

```python
from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db as _get_db

# Re-export for route dependencies
get_db = _get_db
```

### 6.18 `backend/app/api/v1/router.py`

```python
from fastapi import APIRouter

from app.api.v1 import health

api_router = APIRouter()
api_router.include_router(health.router)
```

### 6.19 `backend/alembic/env.py` (minimal)

```python
import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool
from sqlalchemy.ext.asyncio import async_engine_from_config

from app.core.config import get_settings
from app.db.base import Base

# Import models here as they are added:
# from app.models import user  # noqa: F401

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata
settings = get_settings()
config.set_main_option("sqlalchemy.url", str(settings.database_url))


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection):
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
```

### 6.20 `backend/tests/test_health.py`

```python
import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.mark.asyncio
async def test_health_endpoint_returns_200():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] in ("ok", "degraded")
    assert body["google_oauth"]["status"] == "skipped"  # no creds in CI
    assert body["firebase"]["status"] == "skipped"
```

### 6.21 Root `README.md`

```markdown
# College Portal

Full-stack college management system — FastAPI + React portfolio project.

## Quick Start (Backend)

```bash
cp .env.example .env
docker compose up postgres redis localstack -d

cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload
```

- API: http://localhost:8000
- Docs: http://localhost:8000/docs
- Health: http://localhost:8000/api/v1/health

See [docs/backend-base-setup.md](docs/backend-base-setup.md) for full setup plan.
```

### 6.22 `.github/workflows/ci.yml` (minimal)

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  backend-lint:
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: backend
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install -e ".[dev]"
      - run: ruff check .
```

---

## 7. Setup Steps

Run in order after creating all files from §5.

### Step 1 — Clone / enter repo

```bash
cd college-portal
```

### Step 2 — Environment file

```bash
just env                   # copies .env.example → .env if missing
```

### Step 3 — Start infrastructure

```bash
just up-infra              # postgres + redis + localstack
just ps                    # all services healthy
```

Or start everything including the API container:

```bash
just up
```

Verify S3 bucket (optional):

```bash
just verify
# or: docker exec college_portal_localstack awslocal s3 ls
```

### Step 4 — Python environment

```bash
just install               # creates .venv + pip install -e ".[dev]"
```

### Step 5 — Migrations

```bash
just db-upgrade
```

### Step 6 — Run API

```bash
just dev                   # uvicorn with hot reload on :8000
```

Or run API inside Docker:

```bash
just up                    # starts infra + api container
```

### Step 7 — Smoke test

```bash
just health
```

Expected:

```json
{
  "status": "ok",
  "database": { "status": "ok", "detail": null },
  "redis": { "status": "ok", "detail": null },
  "s3": { "status": "ok", "detail": null },
  "google_oauth": { "status": "skipped", "detail": "GOOGLE_CLIENT_ID not set" },
  "apple_oauth": { "status": "skipped", "detail": "Apple OAuth env vars not set" },
  "firebase": { "status": "skipped", "detail": "FIREBASE_CREDENTIALS_JSON not set" }
}
```

Open http://localhost:8000/docs for Swagger UI.

---

## 8. Initial Commit Checklist

### Pre-commit checks

- [ ] `just up-infra` — all services healthy
- [ ] `just health` — `status: ok`
- [ ] `just lint` — no errors
- [ ] `.env` is **not** staged (only `.env.example`)
- [ ] No `__pycache__` or `.venv` in git status

### Files to stage

```bash
git add justfile
git add .gitignore
git add .env.example
git add docker-compose.yml
git add docker/localstack/init-s3.sh
git add README.md
git add docs/backend-base-setup.md
git add .github/workflows/ci.yml
git add backend/
```

### Commit message

```bash
git commit -m "$(cat <<'EOF'
chore: scaffold backend base with Docker local stack

Add FastAPI skeleton (health endpoint), PostgreSQL/Redis/LocalStack compose,
OAuth2 + Firebase integration stubs, Alembic wiring, and CI lint job.
EOF
)"
```

### Suggested commit breakdown (optional — single commit is fine)

| Commit | Contents |
|--------|----------|
| 1 | `docker-compose.yml`, `docker/localstack/`, `.env.example` |
| 2 | `backend/` app skeleton, Dockerfile, pyproject.toml |
| 3 | `alembic/`, tests, CI workflow, README, this plan doc |

For a fresh repo, **one commit is recommended** for the base scaffold.

---

## 9. Verification

| Check | Command | Expected |
|-------|---------|----------|
| Postgres | `just verify` | accepting connections |
| Redis | `just verify` | PONG |
| LocalStack | `just verify` | s3 available |
| API health | `just health` | core ok; oauth/firebase skipped locally |
| OpenAPI | `just docs` | Swagger UI loads |
| Alembic | `just db-current` | no error |
| Lint | `just lint` | pass |

---

## 10. Justfile — Command Reference

Install [just](https://github.com/casey/just) once, then run recipes from the repo root.

| Command | Description |
|---------|-------------|
| `just` | List all available commands |
| `just up` | Start all Docker containers (infra + API) |
| `just up-infra` | Start postgres, redis, localstack only |
| `just down` | Stop all containers |
| `just reset` | Stop containers and delete volumes |
| `just ps` | Show container status |
| `just logs` | Follow all container logs |
| `just logs postgres` | Follow a single service |
| `just rebuild` | Rebuild and restart API container |
| `just db-upgrade` | `alembic upgrade head` |
| `just db-downgrade` | Roll back one migration |
| `just db-migrate "msg"` | Autogenerate new migration |
| `just db-current` | Show current Alembic revision |
| `just db-history` | Show migration history |
| `just db-shell` | Open psql in postgres container |
| `just dev` | Run FastAPI with hot reload (host) |
| `just install` | Create venv + install dependencies |
| `just test` | Run pytest |
| `just lint` | Run ruff check |
| `just lint-fix` | Ruff check with auto-fix |
| `just env` | Copy `.env.example` → `.env` |
| `just setup` | First-time: env + infra + install + migrate |
| `just health` | Curl health endpoint |
| `just verify` | Check postgres, redis, localstack, S3 |
| `just docs` | Open Swagger UI in browser (Windows) |

### Typical daily workflow

```bash
just up-infra      # morning: start DB + redis + localstack
just dev           # run API on host with reload
just db-migrate "add users"   # after model changes
just db-upgrade    # apply migrations
just test          # before commit
just down          # end of day
```

---

## 11. What Comes Next (Sprint 1)

After the base commit, implement in order:

1. **`roles` + `users` + `oauth_accounts` models** — first Alembic migration
2. **`auth_service`** — email login, Google/Apple OAuth verify, JWT, RBAC deps
3. **Auth routes** — `/auth/login`, `/auth/oauth/google`, `/auth/oauth/apple`
4. **Stub route files** — `users.py`, etc. (empty routers mounted)
5. **Seed script** — default admin user
6. **Integration tests** — email + OAuth auth flows

Sprint 5 adds `fcm_device_tokens`, notification routes, and `firebase_client.send_push()`.

Reference: [college_portel.md](../college_portel.md)

---

## Quick Reference — Commands

Use the Justfile (preferred):

```bash
just setup         # first time only
just up-infra      # start postgres + redis + localstack
just dev           # run API with hot reload
just db-migrate "add users and roles"
just db-upgrade
just down
just reset         # wipe all local docker data
```

Raw docker / alembic equivalents:

```bash
docker compose up postgres redis localstack -d
docker compose down
alembic upgrade head
```

---

*Sprint 0 — Backend Base Setup · Last updated: June 2026*
