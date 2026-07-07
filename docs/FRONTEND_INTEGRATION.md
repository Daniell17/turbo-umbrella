# Frontend Integration Guide

How the **football-analysis-frontend** (Next.js, port 3000) connects to **turbo-umbrella** backends.

## Dev port matrix

| Service | Default port | Env var |
|---------|--------------|---------|
| Next.js frontend | 3000 | — |
| Nest API gateway | **3001** | `PORT=3001` in `apps/api-gateway/nestjs/.env` |
| ML core (FastAPI) | 8000 | `PYTHON_API_URL` |
| PostgreSQL | 5432 | `DATABASE_URL` |
| Redis | 6379 | `REDIS_URL` |

Frontend → Nest:

```env
# football-analysis-frontend/.env.local
NEXT_PUBLIC_NESTJS_API_URL=http://localhost:3001
```

## Start all backends

```bash
# From turbo-umbrella root — starts ML + Nest
yarn dev:all

# Separate terminal — frontend
cd football-analysis-frontend && npm run dev
```

Or individually:

```bash
yarn start:python          # ML core :8000
yarn start:nestjs          # Nest :3001 (set PORT in .env)
```

## Response envelope

Nest wraps successful JSON responses with `TransformInterceptor`:

```json
{ "data": <payload>, "timestamp": "..." }
```

Use an `unwrapResponse()` helper in the frontend `api.ts` client when reading Nest responses.

## Auth

| Area | Auth required |
|------|----------------|
| Login / register | No |
| `/football/*`, public teams | No (throttled) |
| `/analyses`, upload, DNA, simulator | **Yes** — `Authorization: Bearer <token>` |
| `/stats/sync`, `/stats/jobs/runs` | **Yes** |
| `/collaboration/*` | **Yes** |

Token storage: frontend `localStorage` key used by `AuthContext`. On **401**, clear auth state and redirect to login.

## Football data — single provider

**Do not use** Next.js routes at `src/app/api/v1/football/*` (api-sports.io). Use Nest Football-Data.org instead:

```
GET {NEST}/api/v1/football/live
GET {NEST}/api/v1/football/matches?date=2025-01-15
GET {NEST}/api/v1/football/standings/:leagueId/:season
```

See `apps/api-gateway/nestjs/src/modules/football/README.md` for the full route list.

## Route map (frontend method → Nest)

### Analysis

| Frontend | Nest route | Notes |
|----------|------------|-------|
| Upload video | `POST /analyses` (multipart) | Creates analysis + triggers ML |
| List analyses | `GET /analyses` | Requires auth token |
| Analysis detail | `GET /analyses/:id` | |
| Status / progress | `GET /analyses/:id/status` | |
| **Video playback** | `GET /analyses/:id/video` | Streams uploaded file |
| Heatmaps, pass network, etc. | `GET /analyses/:id/results/*` | See `analysis-results.controller.ts` |

### Collaboration (aliases on `/analyses`)

| Frontend | Nest route |
|----------|------------|
| Share | `POST /analyses/:id/share` |
| Collaborators | `GET /analyses/:id/collaborators` |
| Comments CRUD | `GET/POST /analyses/:id/comments`, `PUT/DELETE .../comments/:commentId` |

Canonical paths also exist under `/collaboration/analyses/:id/invite`.

### Export (aliases)

| Frontend | Nest route |
|----------|------------|
| Export analysis | `POST /export/analysis/:id` → proxies ML `/export/analysis/:id` |
| Clip timestamps | `GET /export/analysis/:id/clips` |

### Notifications

| Frontend | Nest route | HTTP |
|----------|------------|------|
| List | `GET /notifications` | GET |
| Mark read | `POST` or **`PUT`** `/notifications/:id/read` | Both supported |
| Mark all read | `POST` or **`PUT`** `/notifications/mark-all-read` | Both supported |

### Simulator

| Frontend | Nest route | Status |
|----------|------------|--------|
| Simulate match | `POST /intelligence/simulator/simulate` | Implemented (Python proxy) |
| Scenarios list/create | `GET/POST /intelligence/simulator/scenarios` | Implemented |
| What-if, advice, compare, templates | Various `/intelligence/simulator/*` | **501** stub — UI should gate these tabs |

### Stats / recruitment

| Frontend | Nest route |
|----------|------------|
| Trigger sync | `POST /stats/sync` `{ "source": "all" }` |
| Scraper history | `GET /stats/jobs/runs?limit=50` |
| Recruitment shortlist | `/recruitment/*` |

## ML timeout

Long video analysis can exceed 30s. Nest default `PYTHON_API_TIMEOUT` is **300000** ms (5 min). Match in `apps/api-gateway/nestjs/.env`.

## Docker

`infrastructure/docker-compose.yml` mounts shared `uploads` and `results` volumes on both `ml-core` and `api-gateway`. Chromium is installed in the API gateway image for scrapers.

## Swagger

With Nest running: `http://localhost:3001/api/docs`
