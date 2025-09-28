# Football API Integration

This module integrates with the API Football service to provide live football match data, similar to FotMob's functionality.

## Features

- **Live Matches**: Get currently live football matches
- **Match by Date**: Get matches for a specific date or today
- **Match Details**: Get detailed information about a specific match
- **Team Matches**: Get matches for a specific team
- **Leagues & Teams**: Get available leagues and teams
- **Standings**: Get league standings
- **Top Scorers/Assists**: Get top performers for leagues

## API Endpoints

### Live Matches
```
GET /api/v1/football/live
```
Get all currently live football matches.

**Query Parameters:**
- `league` (optional): Filter by league ID
- `season` (optional): Filter by season year
- `timezone` (optional): Timezone for match times

**Example:**
```bash
curl "http://localhost:3000/api/v1/football/live?league=39&timezone=Europe/London"
```

### Matches by Date
```
GET /api/v1/football/matches
```
Get matches for a specific date (defaults to today).

**Query Parameters:**
- `date` (optional): Date in YYYY-MM-DD format
- `league` (optional): Filter by league ID
- `season` (optional): Filter by season year
- `timezone` (optional): Timezone for match times

**Example:**
```bash
curl "http://localhost:3000/api/v1/football/matches?date=2023-12-25&league=39"
```

### Match Details
```
GET /api/v1/football/matches/:id
```
Get detailed information about a specific match.

**Example:**
```bash
curl "http://localhost:3000/api/v1/football/matches/1035120"
```

### Team Matches
```
GET /api/v1/football/teams/:teamId/matches
```
Get matches for a specific team.

**Query Parameters:**
- `season` (optional): Filter by season year
- `last` (optional): Number of last matches to retrieve
- `next` (optional): Number of next matches to retrieve

**Example:**
```bash
curl "http://localhost:3000/api/v1/football/teams/33/matches?last=10&next=5"
```

### Leagues
```
GET /api/v1/football/leagues
```
Get all available football leagues.

**Example:**
```bash
curl "http://localhost:3000/api/v1/football/leagues"
```

### Teams
```
GET /api/v1/football/teams
```
Get teams from a specific league or all teams.

**Query Parameters:**
- `league` (optional): Filter by league ID
- `season` (optional): Filter by season year

**Example:**
```bash
curl "http://localhost:3000/api/v1/football/teams?league=39&season=2023"
```

### League Standings
```
GET /api/v1/football/standings/:leagueId/:season
```
Get league standings for a specific league and season.

**Example:**
```bash
curl "http://localhost:3000/api/v1/football/standings/39/2023"
```

### Top Scorers
```
GET /api/v1/football/top-scorers/:leagueId/:season
```
Get top goal scorers for a specific league and season.

**Example:**
```bash
curl "http://localhost:3000/api/v1/football/top-scorers/39/2023"
```

### Top Assists
```
GET /api/v1/football/top-assists/:leagueId/:season
```
Get top assist providers for a specific league and season.

**Example:**
```bash
curl "http://localhost:3000/api/v1/football/top-assists/39/2023"
```

## Configuration

The API key and configuration are set in the `configuration.ts` file:

```typescript
apiFootball: {
  baseUrl: process.env.API_FOOTBALL_BASE_URL || 'https://v3.football.api-sports.io',
  apiKey: process.env.API_FOOTBALL_KEY || 'c7d9acb527116fcb3b523876252f490a',
  timeout: parseInt(process.env.API_FOOTBALL_TIMEOUT, 10) || 10000,
}
```

## Environment Variables

You can override the default configuration using environment variables:

```bash
API_FOOTBALL_BASE_URL=https://v3.football.api-sports.io
API_FOOTBALL_KEY=your_api_key_here
API_FOOTBALL_TIMEOUT=10000
```

## Testing

Run the test script to verify the API endpoints:

```bash
# Start the NestJS server
npm run start:dev

# In another terminal, run the test
node test-football-api.js
```

## Rate Limiting

The endpoints are protected by rate limiting (100 requests per minute) to prevent abuse and respect API Football's rate limits.

## Error Handling

The service includes comprehensive error handling:
- API Football errors are properly surfaced
- Network timeouts are handled
- Invalid parameters return appropriate HTTP status codes
- All errors are logged for debugging

## Data Structure

The API returns data in the following structure:

```typescript
{
  get: string;
  parameters: Record<string, any>;
  errors: any[];
  results: number;
  response: MatchDto[];
}
```

Where `MatchDto` includes:
- `fixture`: Match details (date, venue, status)
- `league`: League information
- `teams`: Home and away team details
- `goals`: Current score
- `score`: Detailed score breakdown
