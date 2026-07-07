# Football module (Football-Data.org)

**Use this Nest module for all fan-facing live scores, standings, and team data.**

The Next.js app previously duplicated these routes under `src/app/api/v1/football/*` using api-sports.io. That path is **deprecated** — point the frontend at:

```
{NEXT_PUBLIC_NESTJS_API_URL}/api/v1/football
```

## Routes

| Method | Path | Description |
|--------|------|-------------|
| GET | `/football/live` | Live matches |
| GET | `/football/matches` | Matches by date (`?date=YYYY-MM-DD`) |
| GET | `/football/matches/:id` | Match detail |
| GET | `/football/teams/:teamId/matches` | Team fixtures |
| GET | `/football/teams/:teamId` | Team + squad |
| GET | `/football/teams` | Teams (`?league=`) |
| GET | `/football/leagues` | Available competitions |
| GET | `/football/standings/:leagueId/:season` | League table |
| GET | `/football/top-scorers/:leagueId/:season` | Top scorers |
| GET | `/football/top-assists/:leagueId/:season` | Top assists |

## Configuration

Set `FOOTBALL_DATA_API_KEY` in `apps/api-gateway/nestjs/.env`. Free tier: 10 requests/minute per competition.

Legacy numeric league IDs (e.g. `39` for Premier League) are mapped to Football-Data.org codes (`PL`, `PD`, etc.) in `football.service.ts`.
