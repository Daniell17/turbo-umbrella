# Scraper Operations Guide

Operations reference for stats warehouse ingestion in turbo-umbrella.

## Sources

| Source | Module | Method | Typical row counts (top-5 leagues) |
|--------|--------|--------|-------------------------------------|
| Understat | `understat` | Puppeteer (network intercept) | ~380 matches, ~20 teams, ~500 players / league |
| FBref | `fbref` | Puppeteer + cheerio (5 tables/league) | ~400–600 players / league |
| Football-Data.org | `football` / `ingestion` | REST API | Matches, standings per competition |
| SofaScore | `stats-warehouse` adapter | HTTP | Match stats; falls back to Football-Data |
| Transfermarkt | `stats-warehouse` adapter | HTTP | Market values |

## Triggering sync

### Synchronous (dev / admin)

```bash
# JWT required
curl -X POST http://localhost:3001/api/v1/stats/sync \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"source":"all","season":2025}'
```

Sources: `understat`, `fbref`, `football-data`, `sofascore`, `transfermarkt`, `all`.

### Async (QStash)

```bash
curl -X POST http://localhost:3001/api/v1/stats/jobs/enqueue \
  -H "Content-Type: application/json" \
  -d '{"source":"all"}'
```

Webhook target: `POST /api/v1/stats/jobs/run` (QStash signature verified).

### Status & history

```bash
curl http://localhost:3001/api/v1/stats/status
curl -H "Authorization: Bearer $TOKEN" \
  "http://localhost:3001/api/v1/stats/jobs/runs?limit=20"
```

`GET /stats/status` includes `recentRuns` (last 10). Use `/stats/jobs/runs` for a longer admin history.

## Environment variables

### Understat

| Variable | Default | Notes |
|----------|---------|-------|
| `UNDERSTAT_ENABLED` | `true` | Set `false` to skip |
| `UNDERSTAT_HEADLESS` | `true` | `false` for local debug |
| `UNDERSTAT_TIMEOUT_MS` | `45000` | Page load timeout |
| `UNDERSTAT_CACHE_TTL_SECONDS` | `21600` | File cache TTL (6h) |

La Liga, Serie A, and Ligue 1 retries: up to **3 attempts** with backoff (2s, 4s).

### FBref

| Variable | Default | Notes |
|----------|---------|-------|
| `FBREF_ENABLED` | `true` | |
| `FBREF_TIMEOUT_MS` | `45000` | |
| `FBREF_CACHE_TTL_SECONDS` | `43200` | 12h cache |
| **`FBREF_COOKIES`** | — | Semicolon-separated cookie string from a logged-in browser session on fbref.com. Required when Cloudflare blocks headless Chromium. |

Example:

```env
FBREF_COOKIES=cf_clearance=...; session=...
```

FBref scrapes **one Chromium browser per league**, reusing the same browser across all stat tables (standard, shooting, passing, defense, possession). ~1.5s delay between tables, ~3s between leagues.

### Rate limits

- **Football-Data.org free tier**: 10 calls/minute per competition. Gateway caches responses.
- **Understat / FBref**: No official API — scrape politely; use QStash stagger (`INGESTION_SOURCE_STAGGER_SECONDS`, default 300s between sources).
- **QStash league stagger**: `UNDERSTAT_QSTASH_LEAGUE_STAGGER_SECONDS` (default 120s).

## Docker / Chromium

The API gateway Docker image (`infrastructure/Dockerfile.api-gateway`) installs system Chromium and sets:

```env
PUPPETEER_EXECUTABLE_PATH=/usr/bin/chromium
PUPPETEER_SKIP_CHROMIUM_DOWNLOAD=true
```

Local dev on Windows/macOS uses Puppeteer's bundled Chromium unless `PUPPETEER_EXECUTABLE_PATH` is set.

## Troubleshooting

| Symptom | Likely cause | Fix |
|---------|--------------|-----|
| Understat empty players | `getLeagueData` payload missing `players` | Fixed in scraper; retry sync |
| La Liga / Serie A / Ligue 1 intermittent | Anti-bot / slow load | Auto-retry (3x); increase `UNDERSTAT_TIMEOUT_MS` |
| FBref "Just a moment" | Cloudflare | Set `FBREF_COOKIES` from browser |
| Recruitment empty | Warehouse not populated | Run `POST /stats/sync` then check `/stats/jobs/runs` |
| SofaScore gaps | Source blocking | Rows may show `source: football-data` fallback |

## Expected post-sync checks

After `source: all` sync for season 2025:

1. `GET /stats/status` — `recentRuns` shows `success` or `partial`
2. Prisma `PlayerSeasonStats` — non-zero rows for EPL at minimum
3. Recruitment similarity endpoint returns candidates when filters match ingested positions

## Cron (production)

Default ingestion cron: `INGESTION_QSTASH_CRON=0 4 * * *` (04:00 UTC daily). Understat-specific: `UNDERSTAT_QSTASH_CRON=0 6 * * *`.

Set `QSTASH_CALLBACK_BASE_URL` or `PUBLIC_API_URL` to your deployed Nest URL so QStash can reach `/stats/jobs/run`.
