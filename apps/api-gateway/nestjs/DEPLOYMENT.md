# API Gateway — Production Deployment

NestJS gateway for the football analysis platform. This document covers Neon Postgres, ML core connectivity, CORS, QStash async jobs, and Docker.

## Prerequisites

- Node.js 18+
- PostgreSQL 15+ (Neon recommended for serverless Postgres)
- Redis (optional; in-memory cache fallback)
- Python ML core (`apps/ml-core`) reachable from the gateway
- Upstash QStash (optional; required for scheduled scraper ingestion)

## Environment variables

Copy `env.example` to `.env` (or set secrets in your host/CI platform).

| Variable | Required | Notes |
|----------|----------|-------|
| `DATABASE_URL` | Yes | Neon connection string with `?sslmode=require` |
| `ML_CORE_URL` | Yes | Base URL of Python FastAPI (alias: `PYTHON_API_URL`) |
| `JWT_SECRET` | Yes | Strong random secret in production |
| `CORS_ORIGINS` | Yes | Comma-separated frontend origins (Vercel, custom domain) |
| `SWAGGER_ENABLED` | No | Set `true` to expose `/api/docs` in production; enabled by default in non-production |
| `QSTASH_TOKEN` | For ingestion | Upstash QStash publish token |
| `QSTASH_CALLBACK_BASE_URL` | For ingestion | Public gateway URL (e.g. `https://api.example.com`) |
| `QSTASH_CURRENT_SIGNING_KEY` | For ingestion | Verify webhook signatures on `POST /stats/jobs/run` |
| `RATE_LIMIT_*` | No | See `env.example`; surfaced on `GET /api/v1/system/status` |

### Neon Postgres

1. Create a project at [neon.tech](https://neon.tech).
2. Copy the pooled connection string into `DATABASE_URL`.
3. Run migrations from this directory:

```bash
npm ci
npx prisma generate
npx prisma migrate deploy
```

Use `prisma db push` only for ephemeral dev databases.

### ML core (`ML_CORE_URL`)

The gateway proxies video analysis to Python FastAPI. In Docker Compose, set:

```
ML_CORE_URL=http://ml-core:8000
```

Health is reported on `GET /api/v1/system/status` under `ml_core`. Ensure shared `UPLOAD_DIR` volumes match between gateway and ML core so video paths resolve.

### CORS (`CORS_ORIGINS`)

Set every browser origin that calls the API:

```
CORS_ORIGINS=https://app.example.com,https://football-analysis-frontend.vercel.app
```

Wildcards are not supported; list each origin explicitly.

### QStash (async scraper jobs)

When `QSTASH_ENABLED=true`:

- `POST /api/v1/stats/jobs/enqueue` publishes ingestion jobs.
- QStash calls back `POST /api/v1/stats/jobs/run` (signature verified via `QStashSignatureGuard`).
- `INGESTION_QSTASH_CRON` schedules daily warehouse sync.

Set `PUBLIC_API_URL` or `QSTASH_CALLBACK_BASE_URL` to your publicly reachable gateway base (no trailing slash).

### Rate limits

Configure `RATE_LIMIT_TTL_MS`, `RATE_LIMIT_MAX`, `RATE_LIMIT_API_KEY_MAX`, and `RATE_LIMIT_API_KEY_WINDOW_MS`. Current values are returned by:

```
GET /api/v1/system/status
```

## Docker

From the monorepo root, use `infrastructure/docker-compose.yml`:

```bash
cp infrastructure/.env.example infrastructure/.env
# Edit DATABASE_*, JWT_SECRET, ML_CORE_URL, etc.
docker compose -f infrastructure/docker-compose.yml up -d
```

Services:

| Service | Port | Role |
|---------|------|------|
| `api-gateway` | 3001 | NestJS API |
| `ml-core` | 8000 | Python analysis |
| `postgres` | 5432 | Database |
| `redis` | 6379 | Cache |

**Shared volumes:** `uploads` and `results` must be mounted on both `api-gateway` and `ml-core` so analysis videos and ML artifacts use consistent paths.

Production image build:

```bash
docker build -f infrastructure/Dockerfile.api-gateway -t football-api-gateway .
```

## Build and run (Node)

```bash
cd apps/api-gateway/nestjs
npm ci
npm run prisma:generate
npm run build
npm run start:prod
```

Smoke check:

```bash
curl http://localhost:3001/health
curl http://localhost:3001/api/v1/system/status
```

## CI

GitHub Actions workflow: `.github/workflows/api-gateway-ci.yml` — install, Prisma generate, build, e2e smoke.

## Operational endpoints

| Endpoint | Purpose |
|----------|---------|
| `GET /health` | Liveness |
| `GET /api/v1/system/status` | DB, ML core, warehouse counts, rate limits |
| `GET /api/v1/stats/warehouse/summary` | Warehouse empty-state for UI CTAs |
