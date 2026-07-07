# Backend Architecture

The turbo-umbrella monorepo hosts a **hybrid NestJS + Python** football analysis platform. The NestJS API gateway (`apps/api-gateway/nestjs`) is the public entry point; the Python ML core (`apps/ml-core`) handles video analysis and heavy computation.

## Repository layout

```
turbo-umbrella/
├── apps/
│   ├── api-gateway/nestjs/     # NestJS API gateway (TypeScript, Prisma, port 3001 dev)
│   └── ml-core/backend/      # FastAPI ML services (Python, port 8000)
├── infrastructure/
│   └── docker-compose.yml      # Local Postgres, Redis, services
└── docs/
    └── BACKEND_ARCHITECTURE.md
```

## NestJS gateway structure

```
apps/api-gateway/nestjs/src/
├── app.module.ts               # Root: config, Prisma, cache, DomainsModule
├── domains/                    # Domain-oriented feature bundles
│   ├── domains.module.ts       # Aggregates all domain + feature modules
│   ├── intelligence/           # DNA, simulator, archive, predictions (ML proxy)
│   └── stats-warehouse/        # Unified stats ingestion + warehouse repos
│       ├── stats.controller.ts # /stats — sync, jobs, status
│       ├── scraper.registry.ts # Pluggable scraper adapters
│       └── repositories/       # Prisma warehouse writes
├── modules/                    # Feature modules (controllers + services)
│   ├── analysis/               # Video upload + analysis-results proxy
│   ├── auth/                   # JWT authentication
│   ├── ingestion/              # Multi-source orchestrator (no HTTP controller)
│   ├── understat/              # Understat xG scraper + QStash enqueue API
│   ├── fbref/                  # FBref HTML scraper
│   ├── football/               # Football-Data.org API client
│   ├── ml-proxy/               # HTTP client to Python ML API (service only)
│   ├── qstash/                 # Upstash QStash publish + webhook verification
│   ├── recruitment/            # Recruitment workflows
│   ├── scouting/               # Scouting reports
│   ├── training/               # Training drills
│   └── websocket/              # Real-time analysis events
├── shared/
│   ├── config/leagues.config.ts
│   └── integrations/python-client/
└── common/
    ├── prisma/
    └── scraper/                # Shared HTTP + file-cache utilities
```

## Request flow

```
Frontend / QStash
       │
       ▼
┌──────────────────┐     HTTP      ┌──────────────────┐
│  NestJS Gateway  │ ────────────► │  Python ML Core  │
│  (api/v1)        │               │  (FastAPI :8000) │
└────────┬─────────┘               └──────────────────┘
         │
         ├──► PostgreSQL (Prisma) — users, analyses, stats warehouse
         └──► Redis (cache-manager) — API + scraper response cache
```

- **Authenticated REST**: JWT via `auth` module; analysis results proxied through `MlProxyService` → Python.
- **Scraper sync**: synchronous via `POST /stats/sync` or async via QStash → `POST /stats/jobs/run`.
- **Understat convenience API**: `POST /understat/jobs/enqueue/*` publishes to the same `/stats/jobs/run` webhook.

## Stats warehouse & ingestion

The **stats warehouse** domain centralizes external football data:

| Source | Module | Transport |
|--------|--------|-----------|
| Understat (xG) | `understat` | Puppeteer (single browser session per league) |
| FBref | `fbref` | HTTP + HTML parse |
| Football-Data.org | `football` / `ingestion` | REST API |
| SofaScore | `stats-warehouse` adapter | HTTP scraper |
| Transfermarkt | `stats-warehouse` adapter | HTTP scraper |

`IngestionOrchestratorService` coordinates sync across sources and records runs in `ScraperRunService`. `StatsController` (`/stats`) is the single HTTP surface for status, manual sync, and QStash job management.

### QStash job model

All async scraper jobs use **one webhook**: `POST /api/v1/stats/jobs/run` (QStash signature required).

```json
{ "type": "sync-source", "source": "understat", "slug": "EPL", "season": 2025 }
{ "type": "sync-source", "source": "all", "season": 2025 }
{ "type": "sync-all", "source": "all" }
```

- `source: understat` + optional `slug` → sync one league or all top-5.
- `source: all` → run all enabled sources sequentially.
- Understat enqueue endpoints (`/understat/jobs/enqueue/*`) publish to this path; they do not define a separate webhook.

## Intelligence domain

`IntelligenceModule` bundles tactical features that delegate to Python:

- **DNA** — team tactical DNA profiles
- **Simulator** — match/tactical simulations
- **Archive** — historical analysis storage
- **Predictions** — performance forecasting
- **MlProxyService** — shared HTTP client (no standalone controller; routes live on `analysis` and `analysis-results` controllers)

## Python ML core

```
apps/ml-core/backend/
├── api/
│   ├── main.py
│   └── routers/        # analysis, dna, simulator, archive, export
└── core/analysis/      # pass network, xG estimator, positioning, insights
```

NestJS calls Python via `PYTHON_API_URL` using `PythonClientService` and `MlProxyService`.

## Configuration

See `apps/api-gateway/nestjs/env.example`. Key groups:

- **Database**: `DATABASE_URL`
- **Python**: `PYTHON_API_URL`, `PYTHON_API_TIMEOUT`
- **Redis**: `REDIS_URL` or `REDIS_HOST`/`REDIS_PORT`
- **Scrapers**: `UNDERSTAT_*`, `FBREF_*`, `FOOTBALL_DATA_API_KEY`
- **Ingestion**: `INGESTION_ENABLED`, `INGESTION_QSTASH_CRON`
- **QStash**: `QSTASH_TOKEN`, `QSTASH_CALLBACK_BASE_URL`, signing keys

## Local development

```bash
# API gateway
cd apps/api-gateway/nestjs
cp env.example .env
npm install
npm run start:dev

# Python ML (separate terminal)
cd apps/ml-core/backend
pip install -r requirements.txt
uvicorn api.main:app --reload --port 8000
```

Swagger: `http://localhost:3001/api/docs` (set `PORT=3001` in `.env` for local dev)

## Related docs

- [FRONTEND_INTEGRATION.md](./FRONTEND_INTEGRATION.md) — port matrix, route map, auth
- [SCRAPER_OPS.md](./SCRAPER_OPS.md) — sync commands, FBref cookies, rate limits

## Design principles

1. **Single QStash webhook** — `/stats/jobs/run` handles all async ingestion; no duplicate `/ingestion/jobs/run` or `/understat/jobs/run` callbacks.
2. **Domain modules** — warehouse + intelligence grouped under `src/domains/`; HTTP controllers only where needed.
3. **Service-only proxies** — `MlProxyService` is exported, not a freestanding controller tree.
4. **Scraper efficiency** — one Puppeteer session per Understat league page load captures both league and player payloads.
