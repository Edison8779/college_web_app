# College Portal — dev commands
# Install just: https://github.com/casey/just
# Usage: just --list

set dotenv-load

backend     := "backend"
compose     := "docker compose"
api_url     := "http://localhost:8000"

# ── Help ────────────────────────────────────────────────────

default:
    @just --list

# ── Docker ──────────────────────────────────────────────────

# Start all containers (postgres, redis, localstack, api)
up:
    {{compose}} up -d

# Start infrastructure only — run API on host with `just dev`
up-infra:
    {{compose}} up postgres redis localstack -d

# Stop all containers
down:
    {{compose}} down

# Stop containers and wipe volumes (fresh DB + S3)
reset:
    {{compose}} down -v

# Show running services
ps:
    {{compose}} ps

# Follow logs — optional service: just logs postgres
logs *SERVICES:
    {{compose}} logs -f {{SERVICES}}

# Rebuild API image, sync deps into container venv, and restart
rebuild:
    {{compose}} up -d --build api
    {{compose}} exec api uv sync --no-dev
    {{compose}} restart api

# ── Database (Alembic) ──────────────────────────────────────

# Apply all pending migrations
db-upgrade:
    cd {{backend}} && uv run alembic upgrade head

# Roll back migrations — default 1 step: just db-downgrade
db-downgrade steps="-1":
    cd {{backend}} && uv run alembic downgrade {{steps}}

# Create autogenerate migration — just db-migrate "add users table"
db-migrate message:
    cd {{backend}} && uv run alembic revision --autogenerate -m "{{message}}"

# Show current revision
db-current:
    cd {{backend}} && uv run alembic current

# Show migration history
db-history:
    cd {{backend}} && uv run alembic history --verbose

# Open psql shell in postgres container
db-shell:
    docker exec -it college_portal_postgres psql -U postgres -d college_portal

# ── Backend (local, with hot reload) ───────────────────────

# Run FastAPI on host (start infra first: just up-infra)
dev:
    cd {{backend}} && uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Create venv and install dependencies (https://docs.astral.sh/uv/)
install:
    cd {{backend}} && uv sync --extra dev

# Run tests
test:
    cd {{backend}} && uv run pytest -v

# Run tests with coverage
test-cov:
    cd {{backend}} && uv run pytest -v --cov=app --cov-report=term-missing

# Lint
lint:
    cd {{backend}} && uv run ruff check .

# Lint and auto-fix
lint-fix:
    cd {{backend}} && uv run ruff check --fix .

# Format check
fmt:
    cd {{backend}} && uv run ruff format --check .

# Format apply
fmt-fix:
    cd {{backend}} && uv run ruff format .

# ── Setup & health ──────────────────────────────────────────

# Copy .env.example → .env if missing
env:
    python -c "import shutil, pathlib; p = pathlib.Path('.env'); shutil.copy('.env.example', p) if not p.exists() else print('.env already exists')"

# First-time setup: env + infra + install + migrations
setup: env up-infra install db-upgrade
    @echo "Setup complete. Run: just dev"

# Hit health endpoint
health:
    curl -s {{api_url}}/api/public/health

# Open API docs in browser
[windows]
docs:
    start {{api_url}}/docs

[unix]
docs:
    xdg-open {{api_url}}/docs

# Verify postgres, redis, localstack, s3 bucket
verify:
    @echo "=== Postgres ==="
    docker exec college_portal_postgres pg_isready -U postgres -d college_portal
    @echo "=== Redis ==="
    docker exec college_portal_redis redis-cli ping
    @echo "=== LocalStack ==="
    curl -s http://localhost:4566/_localstack/health
    @echo ""
    @echo "=== S3 buckets ==="
    docker exec college_portal_localstack awslocal s3 ls
