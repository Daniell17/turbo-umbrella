# API Reference (v1)

Base URL: `/api/v1`

Interactive Swagger docs: `/api/docs`

## Conventions

| Topic | Detail |
|-------|--------|
| Auth | Most routes require `Authorization: Bearer <jwt>`. Public routes noted below. |
| Response shape | `{ data, timestamp }` unless the handler streams a file (`@Res()`) or returns a pre-wrapped payload. |
| Request tracing | Every response includes `X-Request-Id`. Pass your own header to correlate logs. |
| Pagination | Common query params: `skip`, `limit`. Responses often include `total`, `hasMore`. |

---

## Root & Health

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/` | No | Service info |
| GET | `/health` | No | Health check |

---

## Auth (`/auth`)

| Method | Path | Description |
|--------|------|-------------|
| POST | `/auth/register` | Register user |
| POST | `/auth/login` | Login |
| POST | `/auth/refresh` | Refresh token |
| POST | `/auth/logout` | Logout |
| GET | `/auth/profile` | Current user profile |
| PUT | `/auth/profile` | Update profile |
| POST | `/auth/change-password` | Change password |
| GET | `/auth/verify-token` | Verify JWT |
| GET | `/auth/preferences` | User preferences |
| PUT | `/auth/preferences` | Update preferences |
| GET | `/auth/settings` | User settings |
| PUT | `/auth/settings` | Update settings |
| POST | `/auth/request-password-reset` | Request reset email |
| POST | `/auth/reset-password` | Reset password |
| POST | `/auth/verify-email` | Verify email |
| POST | `/auth/resend-verification` | Resend verification |

---

## Analysis (`/analyses`)

| Method | Path | Description |
|--------|------|-------------|
| POST | `/analyses` | Create analysis (multipart video) |
| GET | `/analyses` | List analyses (`skip`, `limit`, `search`, `status`, `teamId`, `sort`) |
| GET | `/analyses/reports` | **Reports tab** — aggregated list with per-analysis metrics (`from`, `to`, `status`, `skip`, `limit`) |
| POST | `/analyses/batch-delete` | Bulk delete |
| GET | `/analyses/:id` | Get analysis |
| GET | `/analyses/:id/status` | Status & progress |
| PUT | `/analyses/:id` | Update |
| DELETE | `/analyses/:id` | Delete |
| GET | `/analyses/:id/video` | Stream video |
| GET | `/analyses/:id/markers` | Video insight markers |
| POST | `/analyses/:id/reprocess` | Re-run ML |
| POST | `/analyses/:id/share` | Create share link |
| GET | `/analyses/:id/shares` | List share links |
| DELETE | `/analyses/:id/shares/:shareId` | Revoke share |
| GET/POST/PUT/DELETE | `/analyses/:id/comments` | Comments CRUD |
| GET | `/analyses/:id/collaborators` | List collaborators |
| POST | `/analyses/:id/webhooks` | Webhook test stub |

### Analysis results (`/analyses/:analysisId/results`)

Proxies ML slices: `overview`, `status`, `basic-analysis`, `simple`, `advanced`, `intelligence`, `timeline`, `narrative`, `tactical-insights`, `performance-metrics`, `live-insights`, `real-time-stream`, `all-data`, `substitutions/suggest`.

### Public shares (`/analyses/shared`)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/analyses/shared/:token` | No | Read-only shared analysis |

---

## Intelligence — DNA (`/intelligence/dna`)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/intelligence/dna` | DNA engine info |
| GET | `/intelligence/dna/teams` | Teams with DNA |
| GET | `/intelligence/dna/teams/:id/export` | **Export full DNA profile** (`format=json`) |
| GET | `/intelligence/dna/team/:teamId` | Team DNA |
| GET | `/intelligence/dna/team/:teamId/vector` | DNA vector |
| GET | `/intelligence/dna/:teamId/summary` | DNA summary |
| GET | `/intelligence/dna/:teamId/evolution` | Evolution timeline |
| GET | `/intelligence/dna/:teamId/evolution/predict` | Predict evolution |
| GET | `/intelligence/dna/opponent/:opponentId` | Opponent profile |
| POST | `/intelligence/dna/analyze` | Analyze from match history |
| POST | `/intelligence/dna/compatibility` | Team compatibility |
| POST | `/intelligence/dna/counter-strategies` | Counter strategies |
| POST | `/intelligence/dna/opponent-profile` | Generate opponent profile |
| POST | `/intelligence/dna/predict-performance` | Performance prediction |
| POST | `/intelligence/dna/compare` | Compare teams |

---

## Intelligence — Simulator (`/intelligence/simulator`)

Scenarios, simulations, what-if, advice sessions, templates, comparisons.

---

## Intelligence — Archive (`/intelligence/archive`)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/intelligence/archive/seasons` | Available seasons |
| GET | `/intelligence/archive/teams` | Archive teams |
| GET | `/intelligence/archive/matches` | Archive matches |
| GET | `/intelligence/archive/matches/:matchId` | Match detail |

---

## Football (`/football`)

Public (throttled). No JWT required.

| Method | Path | Description |
|--------|------|-------------|
| GET | `/football/live` | Live matches |
| GET | `/football/match-day` | Live + today + standings summary |
| GET | `/football/stats-bundle` | **Stats page bundle** — scorers, standings snippet, warehouse leaders (`league=EPL`, `season`) |
| GET | `/football/matches` | Matches by date |
| GET | `/football/matches/:id` | Match detail |
| GET | `/football/leagues` | Competitions |
| GET | `/football/teams` | Teams by league |
| GET | `/football/teams/:teamId` | Team detail |
| GET | `/football/teams/:teamId/matches` | Team fixtures |
| GET | `/football/standings/:leagueId/:season` | Standings |
| GET | `/football/top-scorers/:leagueId/:season` | Top scorers |
| GET | `/football/top-assists/:leagueId/:season` | Top assists |

---

## Stats warehouse (`/stats`)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/stats/players` | Search players (`q`, `league`, `position`, `season`, `limit`) |
| GET | `/stats/players/:id` | Player detail |
| GET | `/stats/teams` | Search teams |
| GET | `/stats/teams/:id` | Team warehouse stats |
| GET | `/stats/leaders` | Leaderboard by metric (`metric`, `league`, `season`, `limit`) |
| GET | `/stats/status` | Ingestion status |
| GET | `/stats/sync/status` | Sync progress |
| GET | `/stats/sources` | Data sources |
| GET | `/stats/jobs/runs` | Recent scraper runs |
| POST | `/stats/sync` | Trigger sync |
| POST | `/stats/jobs/enqueue` | Enqueue job |
| POST | `/stats/jobs/schedule` | Upsert cron schedule |

---

## Training (`/training`)

| Method | Path | Description |
|--------|------|-------------|
| POST | `/training/generate` | Generate session |
| GET | `/training/drills` | Drill catalog |
| GET | `/training/sessions` | **Paginated list** (`skip`, `limit`, `focus`, `intensity`, `analysis_id`) |
| GET | `/training/sessions/:id` | Session detail |
| GET | `/training/sessions/:id/export` | Export (`format=json\|markdown`) |
| DELETE | `/training/sessions/:id` | Delete session |

---

## Scouting (`/scouting`)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/scouting/teams/search` | Search teams |
| POST | `/scouting/opposition-report` | Generate report |
| GET | `/scouting/reports` | List reports |
| GET | `/scouting/reports/:id/export` | Export report |

---

## Recruitment (`/recruitment`)

Similar players, compare, shortlists CRUD, shortlist items.

---

## Teams (`/teams`)

CRUD, players, statistics, performance metrics, analytics, sync, compare.

---

## Players (`/players`)

List, detail, statistics, performance trends, position metrics, compare.

---

## Predictions (`/predictions`)

Match/team predictions, analysis predictions, accuracy, verify.

---

## Export (`/export`)

Analysis export (csv/pdf/markdown/json), clips, team data jobs, download.

---

## Search (`/search`)

Global search, teams, players, insights, analyses, suggestions, popular.

---

## Collaboration (`/collaboration`)

Invites, collaborators, activity feed.

---

## Notifications (`/notifications`)

CRUD, unread count, settings, mark read.

---

## Analytics (`/analytics`)

Activity, usage, dashboard.

---

## Filters (`/filters`)

Save presets, apply filters.

---

## Understat (`/understat`)

Leagues, league data, matches, teams, sync.

### Understat jobs (`/understat/jobs`)

Status, enqueue, schedule.

---

## FBref (`/fbref`)

Leagues, scrape, sync.

---

## System (`/system`)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/system/status` | System status |

---

## WebSocket

| Namespace | URL | Events |
|-----------|-----|--------|
| `/analysis` | `ws://<host>/analysis` | Client: `join`, `subscribe` — Server: `message`, `progress` |

Join a room with `{ analysisId }` to receive real-time analysis progress.

---

## Versioning

All routes above are **v1** under `/api/v1`. Breaking changes will ship under `/api/v2` with a deprecation window documented here.
