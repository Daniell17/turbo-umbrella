# Football Analysis API Gateway (NestJS)

NestJS API gateway for the turbo-umbrella platform. Handles authentication, stats ingestion, video analysis orchestration, and proxies ML workloads to the Python core.

See [docs/BACKEND_ARCHITECTURE.md](../../../docs/BACKEND_ARCHITECTURE.md) for the full system design.

## Architecture (summary)

```
Frontend / QStash  →  NestJS (api/v1)  →  Python ML (:8000)
                           │
                           ├── PostgreSQL (Prisma)
                           └── Redis (cache)
```

### Key modules

| Area | Path | HTTP prefix |
|------|------|-------------|
| Stats warehouse & ingestion | `src/domains/stats-warehouse/` | `/stats` |
| Understat xG | `src/modules/understat/` | `/understat` |
| Analysis (video + results) | `src/modules/analysis/` | `/analysis`, `/analyses` |
| Intelligence (DNA, sim, etc.) | `src/domains/intelligence/` | per sub-module |
| QStash jobs | unified webhook | `POST /stats/jobs/run` |

Understat async jobs (`/understat/jobs/enqueue/*`) publish to the shared `/stats/jobs/run` QStash webhook — there is no separate `/understat/jobs/run` callback.

## Prerequisites

- Node.js 18+
- PostgreSQL
- Redis (optional; in-memory fallback)
- Python ML API on port 8000

## Setup

```bash
cd apps/api-gateway/nestjs
cp env.example .env
npm install
npx prisma generate
npm run start:dev
```

The API listens on **port 3001** by default (`PORT` in `.env`) so it does not clash with the Next.js frontend on port 3000.

## Build

```bash
npm run build
npm run start:prod
```

## API docs

- Swagger: http://localhost:3001/api/docs
- Health: http://localhost:3001/health

## Stats & ingestion endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/stats/status` | Ingestion status + recent runs |
| GET | `/stats/sources` | Registered data sources |
| POST | `/stats/sync` | Sync source(s) in-process (JWT) |
| POST | `/stats/jobs/enqueue` | Queue sync via QStash |
| POST | `/stats/jobs/enqueue/staggered` | Queue all sources with delays |
| POST | `/stats/jobs/schedule` | Upsert daily cron schedule |
| POST | `/stats/sync/schedule` | Alias for jobs schedule (QStash cron) |
| POST | `/stats/jobs/run` | QStash webhook (signature required) |
| GET | `/stats/teams/:id` | Team season stats + top players (JWT) |

## Understat endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/understat/leagues` | Top-5 leagues |
| GET | `/understat/league/:slug` | Cached league bundle |
| POST | `/understat/sync` | Sync all leagues (`?async=true` for QStash) |
| POST | `/understat/jobs/enqueue/all` | Staggered QStash enqueue |

### Scheduled scraper (QStash)

`POST /stats/sync/schedule` (or `POST /stats/jobs/schedule`) registers a recurring QStash job that calls `POST /stats/jobs/run` with `{ "type": "sync-all", "source": "all" }`. Default cron: `0 4 * * *` (04:00 UTC daily). Override with `{ "cron": "0 6 * * 1" }`.

Requires `QSTASH_TOKEN` and `QSTASH_CALLBACK_BASE_URL` (public HTTPS base including `/api/v1`).

## Environment

Copy `env.example` to `.env`. Required for production ingestion:

- `DATABASE_URL`
- `QSTASH_TOKEN` + `QSTASH_CALLBACK_BASE_URL` (public HTTPS URL including `/api/v1`)
- `FOOTBALL_DATA_API_KEY` (for Football-Data.org sync)

## Project structure

```
src/
├── domains/           # stats-warehouse, intelligence
├── modules/           # feature modules (auth, analysis, understat, …)
├── shared/            # python-client, leagues config
├── common/            # prisma, scraper utilities
└── config/            # configuration.ts
```
