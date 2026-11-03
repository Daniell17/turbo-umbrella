import { Injectable, Logger, HttpException, HttpStatus } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { HttpService } from '@nestjs/axios';
import { firstValueFrom } from 'rxjs';
import { CACHE_MANAGER } from '@nestjs/cache-manager';
import { Inject } from '@nestjs/common';
import { Cache } from 'cache-manager';
import { StatsQueryService } from '../../domains/stats-warehouse/stats-query.service';
import {
  ALL_INGESTION_LEAGUES,
  findLeagueBySlug,
} from '../../shared/config/leagues.config';
import {
  LiveMatchesResponseDto,
  GetLiveMatchesQueryDto,
  GetMatchesByDateQueryDto,
  GetTeamMatchesQueryDto,
} from './dto/football.dto';

/**
 * Football-Data.org API v4 (https://www.football-data.org/documentation/quickstart)
 * - Auth: X-Auth-Token: <API_KEY>
 * - Competitions: GET /v4/competitions, GET /v4/competitions/{id}
 * - Standings: GET /v4/competitions/{id}/standings
 * - Matches: GET /v4/matches, GET /v4/competitions/{id}/matches, GET /v4/teams/{id}/matches
 * - Teams: GET /v4/teams (limit/offset), GET /v4/competitions/{id}/teams?season=
 * - Scorers: GET /v4/competitions/{id}/scorers?season=
 * - Person: GET /v4/persons/{id} (no search endpoint)
 */

/** Map legacy league IDs to Football-Data.org competition codes */
const LEAGUE_CODE_MAP: Record<number, string> = {
  2: 'CL',    // Champions League
  3: 'EL',    // Europa League
  39: 'PL',   // Premier League
  40: 'ELC',  // Championship
  61: 'FL1',  // Ligue 1
  71: 'BSA',  // BrasileirÃ£o
  78: 'BL1',  // Bundesliga
  88: 'DED',  // Eredivisie
  94: 'PPL',  // Primeira Liga
  119: 'DSU', // Danish Superliga
  135: 'SA',  // Serie A
  140: 'PD',  // La Liga
  144: 'BJL', // Belgian Pro League
  179: 'SPL', // Scottish Premiership
  203: 'SL',  // Super Lig
  218: 'ABL', // Austrian Bundesliga
  253: 'MLS', // MLS
  262: 'MX',  // Liga MX
};

/**
 * Resolve a competition path segment. Legacy (API-Sports style) IDs map to codes;
 * native Football-Data competition IDs (>= 2000, e.g. 2016 = Championship) are
 * returned by our own match payloads and are accepted by Football-Data directly.
 */
function competitionCode(leagueId: number | string): string | undefined {
  const n = Number(leagueId);
  if (LEAGUE_CODE_MAP[n]) return LEAGUE_CODE_MAP[n];
  if (Number.isInteger(n) && n >= 2000 && n < 10000) return String(n);
  return undefined;
}

@Injectable()
export class FootballService {
  private readonly logger = new Logger(FootballService.name);
  private readonly baseUrl: string;
  private readonly apiKey: string;
  private readonly timeout: number;

  private readonly rateLimitMap = new Map<string, { count: number; resetAt: number }>();

  constructor(
    private readonly httpService: HttpService,
    private readonly configService: ConfigService,
    private readonly statsQuery: StatsQueryService,
    @Inject(CACHE_MANAGER) private cacheManager: Cache,
  ) {
    this.baseUrl = this.configService.get<string>('footballData.baseUrl');
    this.apiKey = this.configService.get<string>('footballData.apiKey');
    this.timeout = this.configService.get<number>('footballData.timeout');
  }

  private getHeaders(): Record<string, string> {
    const headers: Record<string, string> = { 'Content-Type': 'application/json' };
    if (this.apiKey) {
      headers['X-Auth-Token'] = this.apiKey;
    }
    return headers;
  }

  private throwRateLimitExceeded(resetAt: number): never {
    const retryAfter = Math.max(1, Math.ceil((resetAt - Date.now()) / 1000));
    throw new HttpException(
      {
        message: 'Football-Data.org rate limit exceeded. Please try again later.',
        retryAfter,
      },
      HttpStatus.TOO_MANY_REQUESTS,
    );
  }

  private async checkRateLimit(apiKey: string): Promise<void> {
    const now = Date.now();
    const cacheKey = `rate:football-data:${apiKey || 'anonymous'}`;

    try {
      const cached = await this.cacheManager.get<{ count: number; resetAt: number }>(
        cacheKey,
      );
      if (cached && now < cached.resetAt) {
        if (cached.count >= 10) {
          this.throwRateLimitExceeded(cached.resetAt);
        }
        cached.count += 1;
        await this.cacheManager.set(cacheKey, cached, cached.resetAt - now);
        this.rateLimitMap.set(apiKey, cached);
        return;
      }
      const fresh = { count: 1, resetAt: now + 60000 };
      await this.cacheManager.set(cacheKey, fresh, 60000);
      this.rateLimitMap.set(apiKey, fresh);
      return;
    } catch (err) {
      if (err instanceof HttpException) throw err;
      // fall through to memory map
    }

    const limit = this.rateLimitMap.get(apiKey);
    if (limit) {
      if (now < limit.resetAt) {
        if (limit.count >= 10) {
          this.throwRateLimitExceeded(limit.resetAt);
        }
        limit.count += 1;
      } else {
        limit.count = 1;
        limit.resetAt = now + 60000;
      }
    } else {
      this.rateLimitMap.set(apiKey, { count: 1, resetAt: now + 60000 });
    }
  }

  getUpstreamRateLimitStatus(): { limit: number; remaining: number; reset: number } {
    const max = 10;
    const now = Date.now();
    const key = this.apiKey || 'anonymous';
    const entry = this.rateLimitMap.get(key);

    if (!entry || now >= entry.resetAt) {
      return {
        limit: max,
        remaining: max,
        reset: Math.ceil((now + 60000) / 1000),
      };
    }

    return {
      limit: max,
      remaining: Math.max(0, max - entry.count),
      reset: Math.ceil(entry.resetAt / 1000),
    };
  }

  /** Build our gateway response shape so existing clients keep working */
  private toLiveResponse(data: unknown, params: Record<string, unknown> = {}): LiveMatchesResponseDto {
    const list = Array.isArray(data) ? data : (data as any)?.data ?? (data as any)?.response ?? [];
    return {
      get: 'football-data',
      parameters: params,
      errors: [],
      results: Array.isArray(list) ? list.length : 0,
      response: Array.isArray(list) ? list : [],
    };
  }

  private async makeApiRequest<T = unknown>(
    path: string,
    useCache = true,
    ttl = 300,
  ): Promise<T> {
    const cacheKey = `football_data_${path}`;

    try {
      // Serve cache first â€” never burn upstream quota on a hit
      if (useCache) {
        const cached = await this.cacheManager.get<T>(cacheKey);
        if (cached) {
          this.logger.debug(`Cache hit for ${path}`);
          return cached;
        }
      }

      if (this.apiKey) {
        await this.checkRateLimit(this.apiKey);
      }

      const url = path.startsWith('http') ? path : `${this.baseUrl.replace(/\/$/, '')}${path.startsWith('/') ? '' : '/'}${path}`;
      this.logger.debug(`Football-Data request: ${url}`);

      const response = await firstValueFrom(
        this.httpService.get<T>(url, {
          headers: this.getHeaders(),
          timeout: this.timeout,
        }),
      );

      const data = response.data;
      if (useCache) {
        await this.cacheManager.set(cacheKey, data, ttl * 1000);
      }
      return data;
    } catch (error: any) {
      this.logger.error(`Football-Data request failed: ${error?.message}`, error?.stack);

      if (error?.response?.status === HttpStatus.TOO_MANY_REQUESTS) {
        const retryAfterHeader = error?.response?.headers?.['retry-after'];
        const retryAfter = retryAfterHeader
          ? parseInt(String(retryAfterHeader), 10) || 60
          : 60;
        throw new HttpException(
          {
            message: 'Football-Data.org rate limit exceeded. Please try again later.',
            retryAfter,
          },
          HttpStatus.TOO_MANY_REQUESTS,
        );
      }

      const fallback = await this.cacheManager.get<T>(cacheKey);
      if (fallback) {
        this.logger.warn(`Using cached data as fallback for ${path}`);
        return fallback;
      }

      const status = error?.response?.status ?? HttpStatus.INTERNAL_SERVER_ERROR;
      const message =
        error?.response?.data?.message ?? error?.message ?? 'Football-Data request failed';
      throw new HttpException(message, status);
    }
  }

  /** Map Football-Data.org statuses to API-Football-style shorts the FE already understands */
  private mapStatus(raw?: string, minute?: number | null): { short: string; long: string; elapsed?: number } {
    const status = String(raw ?? '').toUpperCase();
    const elapsed = typeof minute === 'number' && Number.isFinite(minute) ? minute : undefined;
    const map: Record<string, { short: string; long: string }> = {
      SCHEDULED: { short: 'NS', long: 'Not Started' },
      TIMED: { short: 'NS', long: 'Not Started' },
      IN_PLAY: { short: elapsed != null && elapsed > 45 ? '2H' : '1H', long: 'In Play' },
      PAUSED: { short: 'HT', long: 'Halftime' },
      FINISHED: { short: 'FT', long: 'Match Finished' },
      EXTRA_TIME: { short: 'ET', long: 'Extra Time' },
      PENALTY_SHOOTOUT: { short: 'P', long: 'Penalty Shootout' },
      SUSPENDED: { short: 'SUSP', long: 'Suspended' },
      POSTPONED: { short: 'PST', long: 'Postponed' },
      CANCELLED: { short: 'CANC', long: 'Cancelled' },
      AWARDED: { short: 'AWD', long: 'Awarded' },
    };
    const mapped = map[status] ?? { short: status || 'NS', long: status || 'Unknown' };
    return { ...mapped, ...(elapsed != null ? { elapsed } : {}) };
  }

  private teamLite(team: any) {
    if (!team) return undefined;
    return {
      id: team.id,
      name: team.name ?? team.shortName,
      logo: team.crest,
    };
  }

  private mapLineupPlayers(players: any[] | undefined, withGrid = false) {
    if (!Array.isArray(players)) return [];
    return players.map((p: any, idx: number) => {
      const id = p?.id ?? p?.player?.id;
      const name = p?.name ?? p?.player?.name;
      const number = p?.shirtNumber ?? p?.number ?? p?.player?.number;
      const pos = p?.position ?? p?.pos ?? p?.player?.pos;
      const grid =
        withGrid && p?.grid
          ? String(p.grid)
          : withGrid
            ? `${Math.floor(idx / 4) + 1}:${(idx % 4) + 1}`
            : null;
      return {
        player: {
          id,
          name,
          number,
          pos,
          grid,
        },
      };
    });
  }

  private buildLineups(m: any) {
    const sides = [
      { team: m?.homeTeam, side: 'home' },
      { team: m?.awayTeam, side: 'away' },
    ];
    const lineups = sides
      .filter((s) => s.team && (Array.isArray(s.team.lineup) || Array.isArray(s.team.bench) || s.team.formation))
      .map((s) => ({
        team: this.teamLite(s.team),
        formation: s.team.formation ?? undefined,
        startXI: this.mapLineupPlayers(s.team.lineup, true),
        substitutes: this.mapLineupPlayers(s.team.bench, false),
        coach: s.team.coach
          ? { id: s.team.coach.id, name: s.team.coach.name }
          : undefined,
      }));
    return lineups;
  }

  private buildEvents(m: any) {
    const events: any[] = [];
    const goals = Array.isArray(m?.goals) ? m.goals : [];
    for (const g of goals) {
      events.push({
        time: { elapsed: g?.minute ?? 0, extra: g?.injuryTime ?? undefined },
        team: this.teamLite(g?.team) ?? { id: 0, name: 'Unknown' },
        player: {
          id: g?.scorer?.id ?? 0,
          name: g?.scorer?.name ?? 'Unknown',
        },
        assist: g?.assist
          ? { id: g.assist.id ?? 0, name: g.assist.name ?? '' }
          : undefined,
        type: 'Goal',
        detail: g?.type ?? 'Normal Goal',
      });
    }
    const bookings = Array.isArray(m?.bookings) ? m.bookings : [];
    for (const b of bookings) {
      events.push({
        time: { elapsed: b?.minute ?? 0 },
        team: this.teamLite(b?.team) ?? { id: 0, name: 'Unknown' },
        player: {
          id: b?.player?.id ?? 0,
          name: b?.player?.name ?? 'Unknown',
        },
        type: 'Card',
        detail: b?.card === 'YELLOW_CARD' || b?.card === 'YELLOW' ? 'Yellow Card' : 'Red Card',
      });
    }
    const subs = Array.isArray(m?.substitutions) ? m.substitutions : [];
    for (const s of subs) {
      events.push({
        time: { elapsed: s?.minute ?? 0 },
        team: this.teamLite(s?.team) ?? { id: 0, name: 'Unknown' },
        player: {
          id: s?.playerIn?.id ?? 0,
          name: s?.playerIn?.name ?? 'Unknown',
        },
        assist: s?.playerOut
          ? { id: s.playerOut.id ?? 0, name: s.playerOut.name ?? '' }
          : undefined,
        type: 'subst',
        detail: 'Substitution',
      });
    }
    events.sort((a, b) => (a.time?.elapsed ?? 0) - (b.time?.elapsed ?? 0));
    return events;
  }

  /** Derive simple team stats from goals/bookings when FD doesn't expose a stats block.
   *  Marked synthetic so the FE can label them honestly (not possession/shots). */
  private buildStatistics(m: any, home: any, away: any) {
    const goals = Array.isArray(m?.goals) ? m.goals : [];
    const bookings = Array.isArray(m?.bookings) ? m.bookings : [];
    const homeId = home?.id;
    const awayId = away?.id;
    const countGoals = (teamId: number) =>
      goals.filter((g: any) => g?.team?.id === teamId).length;
    const countCards = (teamId: number, yellow: boolean) =>
      bookings.filter((b: any) => {
        if (b?.team?.id !== teamId) return false;
        const card = String(b?.card ?? '').toUpperCase();
        const isYellow = card.includes('YELLOW');
        return yellow ? isYellow : !isYellow;
      }).length;

    if (!homeId || !awayId) return [];

    const score = m?.score ?? {};
    const homeGoals = score?.fullTime?.home ?? countGoals(homeId);
    const awayGoals = score?.fullTime?.away ?? countGoals(awayId);

    const mk = (team: any, goalsFor: number, yellow: number, red: number) => ({
      team: this.teamLite(team),
      statistics: [
        { type: 'Goals', value: goalsFor ?? 0 },
        { type: 'Yellow Cards', value: yellow },
        { type: 'Red Cards', value: red },
      ],
      synthetic: true,
    });

    return [
      mk(home, homeGoals, countCards(homeId, true), countCards(homeId, false)),
      mk(away, awayGoals, countCards(awayId, true), countCards(awayId, false)),
    ];
  }

  /** Normalize football-data.org match to a shape compatible with existing DTOs */
  private normalizeMatch(m: any, detailed = false): any {
    const utcDate = m?.utcDate ?? m?.lastUpdated ?? m?.date;
    const home = m?.homeTeam ?? m?.home;
    const away = m?.awayTeam ?? m?.away;
    const score = m?.score ?? {};
    const status = this.mapStatus(m?.status, m?.minute ?? m?.injuryTime);
    const referees = Array.isArray(m?.referees) ? m.referees : [];
    const mainRef =
      referees.find((r: any) => String(r?.type ?? '').toUpperCase().includes('REFEREE')) ??
      referees[0];

    const base: any = {
      fixture: {
        id: m?.id,
        date: utcDate,
        timestamp: utcDate ? new Date(utcDate).getTime() / 1000 : undefined,
        status,
        venue: m?.venue
          ? typeof m.venue === 'string'
            ? { name: m.venue }
            : { name: m.venue.name ?? m.venue, city: m.venue.city }
          : undefined,
        referee: mainRef?.name ?? undefined,
      },
      league: m?.competition
        ? {
            id: m.competition.id,
            name: m.competition.name,
            logo: m.competition.emblem ?? m.competition.logo,
            round: m?.matchday != null ? `Matchday ${m.matchday}` : m?.stage,
          }
        : undefined,
      teams: {
        home: this.teamLite(home),
        away: this.teamLite(away),
      },
      goals:
        score?.fullTime && (score.fullTime.home != null || score.fullTime.away != null)
          ? { home: score.fullTime.home ?? 0, away: score.fullTime.away ?? 0 }
          : status.short === 'NS'
            ? { home: null, away: null }
            : undefined,
      score: score?.fullTime
        ? {
            fulltime: {
              home: score.fullTime.home ?? 0,
              away: score.fullTime.away ?? 0,
            },
            halftime: score.halfTime
              ? { home: score.halfTime.home ?? 0, away: score.halfTime.away ?? 0 }
              : undefined,
            extratime: score.extraTime
              ? {
                  home: score.extraTime.home ?? null,
                  away: score.extraTime.away ?? null,
                }
              : undefined,
            penalty: score.penalties
              ? {
                  home: score.penalties.home ?? null,
                  away: score.penalties.away ?? null,
                }
              : undefined,
          }
        : undefined,
    };

    if (detailed) {
      const events = this.buildEvents(m);
      const lineups = this.buildLineups(m);
      const statistics = this.buildStatistics(m, home, away);
      if (events.length) base.events = events;
      if (lineups.length) base.lineups = lineups;
      if (statistics.length) base.statistics = statistics;
    }

    return base;
  }

  async getLiveMatches(_query: GetLiveMatchesQueryDto): Promise<LiveMatchesResponseDto> {
    this.logger.log('Fetching live matches (Football-Data.org)');
    const data = await this.makeApiRequest<{ matches?: any[] }>('/matches?status=LIVE', true, 60);
    const list = (data?.matches ?? []) as any[];
    const normalized = list.map((m) => this.normalizeMatch(m));
    return this.toLiveResponse(normalized, { live: 'all' });
  }

  async getMatchesByDate(query: GetMatchesByDateQueryDto): Promise<LiveMatchesResponseDto> {
    this.logger.log('Fetching matches by date (Football-Data.org)');
    const date = query?.date ?? new Date().toISOString().split('T')[0];
    const dateTo = this.clampMatchDateTo(date, query?.dateTo);
    const code = query?.league ? (competitionCode(query.league) ?? null) : null;
    const season = query?.season ?? this.getCurrentSeasonYear();

    // Football-Data.org returns nothing when dateFrom === dateTo, so for a
    // single day query [date, date+1] and keep only matches kicking off on `date`.
    const singleDay = dateTo === date;
    let queryTo = dateTo;
    if (singleDay) {
      const next = new Date(`${date}T00:00:00Z`);
      next.setUTCDate(next.getUTCDate() + 1);
      queryTo = next.toISOString().split('T')[0];
    }
    const keep = (m: any) =>
      !singleDay || (typeof m?.utcDate === 'string' && m.utcDate.startsWith(date));

    if (code) {
      const data = await this.makeApiRequest<{ matches?: any[] }>(
        `/competitions/${code}/matches?season=${season}&dateFrom=${date}&dateTo=${queryTo}`,
        true,
        120,
      );
      const list = ((data?.matches ?? []) as any[]).filter(keep);
      const normalized = list.map((m) => this.normalizeMatch(m));
      return this.toLiveResponse(normalized, { date, dateTo, league: query.league, season });
    }

    const data = await this.makeApiRequest<{ matches?: any[] }>(`/matches?dateFrom=${date}&dateTo=${queryTo}`);
    const list = ((data?.matches ?? []) as any[]).filter(keep);
    const normalized = list.map((m) => this.normalizeMatch(m));
    return this.toLiveResponse(normalized, { date, dateTo });
  }

  /** Football-Data.org allows at most 10 days on /matches date windows. */
  private clampMatchDateTo(dateFrom: string, dateTo?: string): string {
    if (!dateTo || dateTo <= dateFrom) return dateFrom;
    const from = new Date(`${dateFrom}T00:00:00Z`);
    const to = new Date(`${dateTo}T00:00:00Z`);
    if (Number.isNaN(from.getTime()) || Number.isNaN(to.getTime())) return dateFrom;
    const max = new Date(from);
    max.setUTCDate(max.getUTCDate() + 9);
    const clamped = to > max ? max : to;
    return clamped.toISOString().split('T')[0];
  }

  async getMatchById(matchId: number): Promise<LiveMatchesResponseDto> {
    this.logger.log(`Fetching match by ID: ${matchId} (Football-Data.org)`);
    const data = await this.makeApiRequest<unknown>(`/matches/${matchId}`);
    const normalized = data ? [this.normalizeMatch(data, true)] : [];
    return this.toLiveResponse(normalized, { id: matchId });
  }

  /**
   * Head-to-head: finished matches involving both teams from each side's recent history.
   */
  async getMatchH2h(matchId: number, limit = 10): Promise<LiveMatchesResponseDto> {
    this.logger.log(`Fetching H2H for match ${matchId}`);
    const raw = await this.makeApiRequest<any>(`/matches/${matchId}`);
    const homeId = raw?.homeTeam?.id;
    const awayId = raw?.awayTeam?.id;
    if (!homeId || !awayId) {
      return this.toLiveResponse([], { id: matchId, h2h: true });
    }

    const season = this.getCurrentSeasonYear();
    const [homeRes, awayRes] = await Promise.all([
      this.makeApiRequest<{ matches?: any[] }>(
        `/teams/${homeId}/matches?status=FINISHED&limit=50&season=${season}`,
      ).catch(() => ({ matches: [] })),
      this.makeApiRequest<{ matches?: any[] }>(
        `/teams/${awayId}/matches?status=FINISHED&limit=50&season=${season}`,
      ).catch(() => ({ matches: [] })),
    ]);

    const awayIds = new Set(
      (awayRes?.matches ?? [])
        .map((m: any) => m?.id)
        .filter((id: unknown): id is number => typeof id === 'number'),
    );

    const h2h = (homeRes?.matches ?? [])
      .filter((m: any) => {
        if (!awayIds.has(m?.id)) return false;
        const teams = [m?.homeTeam?.id, m?.awayTeam?.id];
        return teams.includes(homeId) && teams.includes(awayId);
      })
      .slice(0, limit)
      .map((m: any) => this.normalizeMatch(m, false));

    return this.toLiveResponse(h2h, { id: matchId, homeId, awayId, h2h: true });
  }

  /** Single team with squad (Football-Data.org GET /v4/teams/:id) */
  async getTeamById(teamId: number): Promise<any> {
    this.logger.log(`Fetching team by ID: ${teamId} (Football-Data.org)`);
    const data = await this.makeApiRequest<unknown>(`/teams/${teamId}`);
    return this.toLiveResponse(data ? [data] : [], { id: teamId });
  }

  async getTeamMatches(teamId: number, query: GetTeamMatchesQueryDto): Promise<LiveMatchesResponseDto> {
    this.logger.log(`Fetching team matches for team ID: ${teamId} (Football-Data.org)`);
    const params = new URLSearchParams();
    if (query?.season) params.set('season', String(query.season));

    const nextN = query?.next != null ? parseInt(String(query.next), 10) : NaN;
    const lastN = query?.last != null ? parseInt(String(query.last), 10) : NaN;

    // Prefer narrow upstream queries â€” full-season pulls are slow and burn quota
    if (Number.isFinite(nextN) && nextN > 0) {
      params.set('status', 'SCHEDULED,TIMED');
      params.set('limit', String(Math.min(nextN, 20)));
    } else if (Number.isFinite(lastN) && lastN > 0) {
      params.set('status', 'FINISHED');
      params.set('limit', String(Math.min(lastN, 20)));
    }

    const qs = params.toString();
    const path = qs ? `/teams/${teamId}/matches?${qs}` : `/teams/${teamId}/matches`;
    // Team fixture lists change slowly; cache longer than live scores
    const data = await this.makeApiRequest<{ matches?: any[] }>(path, true, 600).catch(() => ({
      matches: [],
    }));
    let list = (data?.matches ?? []) as any[];

    if (Number.isFinite(lastN) && lastN > 0) {
      list = [...list].reverse().slice(0, lastN);
    } else if (Number.isFinite(nextN) && nextN > 0) {
      list = list.slice(0, nextN);
    }

    const normalized = list.map((m) => this.normalizeMatch(m));
    return this.toLiveResponse(normalized, { teamId });
  }

  async getLeagues(): Promise<any> {
    this.logger.log('Fetching competitions (Football-Data.org)');
    const data = await this.makeApiRequest<{ competitions?: any[] }>('/competitions');
    const list = (data as any)?.competitions ?? [];
    return this.toLiveResponse(list, {});
  }

  /** Season year for API: start year of current campaign (e.g. 2025 for 2025/26). Avoids 404 for future years. */
  private getCurrentSeasonYear(): number {
    const d = new Date();
    const y = d.getFullYear();
    const m = d.getMonth();
    return m < 7 ? y - 1 : y;
  }

  /**
   * Teams list: use Competition Teams only.
   * GET /v4/teams is restricted (403) on free tier; use GET /v4/competitions/{code}/teams?season= per docs.
   */
  async getClubsSearch(searchTerm: string): Promise<{ data: any[] }> {
    const term = (searchTerm?.trim() || '').toLowerCase();
    this.logger.log(`Fetching teams (Football-Data.org) for search: ${term || '(all)'}`);
    const season = this.getCurrentSeasonYear();
    const codes = ['PL', 'PD', 'SA'] as const;
    const results = await Promise.all(
      codes.map((code) =>
        this.makeApiRequest<{ teams?: any[]; competition?: { name: string } }>(
          `/competitions/${code}/teams?season=${season}`,
        ).catch((err) => {
          this.logger.warn(`Competition ${code} teams failed: ${(err as Error)?.message}`);
          return { teams: [] };
        }),
      ),
    );
    const byId = new Map<number, any>();
    for (const data of results) {
      const list = (data?.teams ?? []) as any[];
      const compName = (data as any)?.competition?.name;
      for (const t of list) {
        if (t?.id != null && !byId.has(t.id)) {
          byId.set(t.id, {
            ...t,
            league: compName,
          });
        }
      }
    }
    const list = Array.from(byId.values());
    const filtered = term
      ? list.filter((t: any) => (t?.name ?? t?.shortName ?? '').toLowerCase().includes(term))
      : list;
    const normalized = filtered.map((t: any) => ({
      id: t?.id,
      name: t?.name ?? t?.shortName,
      shortName: t?.shortName,
      country: t?.area?.name ? { name: t.area.name } : (typeof t?.country === 'string' ? { name: t.country } : undefined),
      logo: t?.crest ?? t?.emblem ?? t?.logo,
      address: t?.address,
    }));
    return { data: normalized };
  }

  /** Players: Football-Data.org has no person search; use top scorers from multiple leagues, merged and deduped */
  async getPlayersSearch(searchTerm: string): Promise<{ data: any[] }> {
    const term = (searchTerm?.trim() || '').toLowerCase();
    this.logger.log(`Players search (Football-Data.org) for: ${term || '(all scorers)'}`);
    const season = this.getCurrentSeasonYear();
    const codes = ['PL', 'PD', 'SA', 'BL1', 'FL1', 'DED'] as const;
    const results = await Promise.all(
      codes.map((code) =>
        this.makeApiRequest<{ scorers?: any[] }>(
          `/competitions/${code}/scorers?season=${season}&limit=50`,
        ).catch(() => ({ scorers: [] })),
      ),
    );
    const byId = new Map<number, any>();
    for (const data of results) {
      const list = (data?.scorers ?? []) as any[];
      for (const s of list) {
        const player = s?.player ?? s?.person;
        if (!player?.id) continue;
        const goals = s?.goals ?? s?.numberOfGoals ?? 0;
        const playedMatches = s?.playedMatches ?? 0;
        if (byId.has(player.id)) {
          const existing = byId.get(player.id);
          if (goals > (existing.goals ?? 0)) {
            existing.goals = goals;
            existing.playedMatches = playedMatches;
            if (s?.team) existing.team = { id: s.team.id, name: s.team.name ?? s.team.shortName };
          }
          continue;
        }
        byId.set(player.id, {
          id: player.id,
          name: player?.name ?? [player?.firstName, player?.lastName].filter(Boolean).join(' '),
          firstName: player?.firstName,
          lastName: player?.lastName,
          position: player?.position,
          nationality: player?.nationality,
          shirtNumber: player?.shirtNumber,
          photo: player?.photo,
          team: s?.team ? { id: s.team.id, name: s.team.name ?? s.team.shortName } : undefined,
          goals,
          playedMatches,
        });
      }
    }
    let list = Array.from(byId.values());
    if (term) {
      list = list.filter(
        (p: any) =>
          (p?.name ?? '').toLowerCase().includes(term) ||
          (p?.nationality ?? '').toLowerCase().includes(term),
      );
    }
    const normalized = list.map((p: any) => ({
      id: p?.id,
      name: p?.name,
      firstName: p?.firstName,
      lastName: p?.lastName,
      position: p?.position,
      nationality: p?.nationality,
      shirtNumber: p?.shirtNumber,
      photo: p?.photo,
      team: p?.team,
      goals: p?.goals ?? 0,
      playedMatches: p?.playedMatches ?? 0,
    }));
    return { data: normalized };
  }

  async getTeams(leagueId?: number, season?: number): Promise<any> {
    this.logger.log('Fetching teams (Football-Data.org)');
    const lid = leagueId != null ? Number(leagueId) : 39;
    const sec = season != null ? season : this.getCurrentSeasonYear();
    const code = competitionCode(lid);
    if (code) {
      const data = await this.makeApiRequest<{ teams?: any[] }>(
        `/competitions/${code}/teams?season=${sec}`,
      ).catch(() => ({ teams: [] }));
      const list = (data?.teams ?? []) as any[];
      const normalized = list.map((t: any) => ({
        id: t?.id,
        name: t?.name ?? t?.shortName,
        logo: t?.crest ?? t?.emblem,
        league: (data as any)?.competition?.name,
        country: t?.area?.name,
      }));
      return this.toLiveResponse(normalized, { league: lid, season: sec });
    }
    return this.toLiveResponse([], {});
  }

  async getStandings(leagueId: number, season: number): Promise<any> {
    this.logger.log(`Fetching standings for league ${leagueId}, season ${season} (Football-Data.org)`);
    const code = competitionCode(leagueId);
    if (!code) {
      throw new HttpException(
        `League ID ${leagueId} not mapped. Supported: ${Object.keys(LEAGUE_CODE_MAP).join(', ')}`,
        HttpStatus.BAD_REQUEST,
      );
    }
    const data = await this.makeApiRequest<unknown>(
      `/competitions/${code}/standings?season=${season}`,
      true,
      900,
    );
    const standings = (data as any)?.standings ?? (data as any)?.response ?? data;
    return this.toLiveResponse(Array.isArray(standings) ? standings : [standings], { leagueId, season });
  }

  /** Normalize Football-Data scorers to API-Sports Player shape for frontend stats page */
  private normalizeScorerEntry(entry: Record<string, unknown>): Record<string, unknown> {
    const player = (entry.player ?? {}) as Record<string, unknown>;
    const team = (entry.team ?? {}) as Record<string, unknown>;
    const goals = Number(entry.goals ?? 0);
    const assists = Number(entry.assists ?? 0);
    return {
      player: {
        id: player.id,
        name: player.name ?? player.lastName,
        photo: null,
      },
      statistics: [
        {
          team: { id: team.id, name: team.name ?? team.shortName, logo: team.crest ?? team.emblem },
          goals: { total: goals, assists },
        },
      ],
    };
  }

  async getTopScorers(leagueId: number, season: number): Promise<any> {
    this.logger.log(`Fetching top scorers for league ${leagueId}, season ${season} (Football-Data.org)`);
    const code = competitionCode(leagueId);
    if (!code) {
      return this.toLiveResponse([], { leagueId, season });
    }
    const data = await this.makeApiRequest<{ scorers?: any[] }>(
      `/competitions/${code}/scorers?season=${season}&limit=20`,
    ).catch(() => ({ scorers: [] }));
    const list = ((data?.scorers ?? []) as Record<string, unknown>[])
      .map((entry) => this.normalizeScorerEntry(entry))
      .sort(
        (a, b) =>
          Number((b.statistics as any[])?.[0]?.goals?.total ?? 0) -
          Number((a.statistics as any[])?.[0]?.goals?.total ?? 0),
      );
    return this.toLiveResponse(list, { leagueId, season });
  }

  async getTopAssists(leagueId: number, season: number): Promise<any> {
    this.logger.log(`Fetching top assists for league ${leagueId}, season ${season} (Football-Data.org)`);
    const code = competitionCode(leagueId);
    if (!code) {
      return this.toLiveResponse([], { leagueId, season });
    }
    const data = await this.makeApiRequest<{ scorers?: any[] }>(
      `/competitions/${code}/scorers?season=${season}&limit=50`,
    ).catch(() => ({ scorers: [] }));
    const list = ((data?.scorers ?? []) as Record<string, unknown>[])
      .map((entry) => this.normalizeScorerEntry(entry))
      .filter((p) => Number((p.statistics as any[])?.[0]?.goals?.assists ?? 0) > 0)
      .sort(
        (a, b) =>
          Number((b.statistics as any[])?.[0]?.goals?.assists ?? 0) -
          Number((a.statistics as any[])?.[0]?.goals?.assists ?? 0),
      )
      .slice(0, 20);
    return this.toLiveResponse(list, { leagueId, season });
  }

  private extractStandingsTable(standingsResponse: any): any[] {
    const raw = standingsResponse?.response ?? [];
    if (!Array.isArray(raw) || raw.length === 0) return [];
    const first = raw[0];
    if (first?.table) return first.table;
    if (first?.standings) {
      const nested = first.standings;
      if (Array.isArray(nested) && nested[0]?.table) return nested[0].table;
    }
    if (Array.isArray(first)) return first;
    return raw.flatMap((group: any) => group?.table ?? []);
  }

  private summarizeStandings(table: any[], take = 5) {
    const rows = table
      .map((row: any) => {
        const team = row?.team ?? {};
        return {
          position: row?.position ?? row?.rank,
          team_id: team?.id,
          team_name: team?.name ?? team?.shortName,
          played: row?.playedGames ?? row?.played,
          points: row?.points ?? 0,
          goal_difference: row?.goalDifference ?? 0,
        };
      })
      .filter((r) => r.team_name)
      .sort((a, b) => (a.position ?? 99) - (b.position ?? 99));

    return {
      count: rows.length,
      top: rows.slice(0, take),
      bottom: rows.length > take ? rows.slice(-take).reverse() : [],
    };
  }

  async getMatchDay(query: {
    league?: number;
    season?: number;
    timezone?: string;
  }) {
    const leagueId = query.league != null ? Number(query.league) : 39;
    const season = query.season != null ? Number(query.season) : this.getCurrentSeasonYear();
    const date = new Date().toISOString().split('T')[0];

    const [live, today, standings] = await Promise.all([
      this.getLiveMatches({ league: String(leagueId), season: String(season), timezone: query.timezone }),
      this.getMatchesByDate({ date, league: String(leagueId), season: String(season), timezone: query.timezone }),
      this.getStandings(leagueId, season).catch(() => this.toLiveResponse([], { leagueId, season })),
    ]);

    const table = this.extractStandingsTable(standings);
    const standings_summary = {
      league_id: leagueId,
      season,
      ...this.summarizeStandings(table, 10),
    };

    // Filter live board to the selected competition when possible (upstream live feed is global)
    const liveList = (live?.response ?? []) as any[];
    const liveFiltered = liveList.filter((m) => {
      const id = m?.league?.id;
      return id == null || Number(id) === leagueId;
    });

    return {
      date,
      league_id: leagueId,
      season,
      live: this.toLiveResponse(liveFiltered.length ? liveFiltered : liveList, {
        live: 'all',
        league: leagueId,
      }),
      today,
      standings: this.toLiveResponse([{ table, league: { id: leagueId } }], {
        leagueId,
        season,
      }),
      standings_summary,
    };
  }

  private resolveLeagueDefinition(league?: string) {
    if (!league) {
      return ALL_INGESTION_LEAGUES.find((l) => l.key === 'EPL')!;
    }

    const bySlug = findLeagueBySlug(league);
    if (bySlug) return bySlug;

    const numeric = Number(league);
    if (Number.isFinite(numeric)) {
      return ALL_INGESTION_LEAGUES.find((l) => l.legacyLeagueId === numeric);
    }

    return ALL_INGESTION_LEAGUES.find(
      (l) => l.key.toLowerCase() === league.toLowerCase(),
    );
  }

  async getStatsBundle(query: { league?: string; season?: number }) {
    const leagueDef = this.resolveLeagueDefinition(query.league);
    if (!leagueDef) {
      throw new HttpException(
        `Unknown league "${query.league}". Use a league key (e.g. EPL), code (PL), or legacy ID.`,
        HttpStatus.BAD_REQUEST,
      );
    }

    const leagueId = leagueDef.legacyLeagueId;
    const season = query.season ?? this.getCurrentSeasonYear();
    const warehouseLeague = leagueDef.key;

    const [scorers, standings, goalsLeaders, xgLeaders, assistsLeaders] = await Promise.all([
      this.getTopScorers(leagueId, season),
      this.getStandings(leagueId, season).catch(() =>
        this.toLiveResponse([], { leagueId, season }),
      ),
      this.statsQuery.getLeaders({ metric: 'goals', league: warehouseLeague, limit: 10 }).catch(() => ({
        metric: 'goals',
        league: warehouseLeague,
        leaders: [],
      })),
      this.statsQuery.getLeaders({ metric: 'xg', league: warehouseLeague, limit: 10 }).catch(() => ({
        metric: 'xg',
        league: warehouseLeague,
        leaders: [],
      })),
      this.statsQuery.getLeaders({ metric: 'assists', league: warehouseLeague, limit: 10 }).catch(() => ({
        metric: 'assists',
        league: warehouseLeague,
        leaders: [],
      })),
    ]);

    const table = this.extractStandingsTable(standings);

    return {
      league: {
        key: leagueDef.key,
        name: leagueDef.name,
        legacy_id: leagueId,
        football_data_code: leagueDef.footballDataCode,
      },
      season,
      scorers,
      standings_snippet: this.summarizeStandings(table, 10),
      warehouse_leaders: {
        goals: goalsLeaders.leaders,
        xg: xgLeaders.leaders,
        assists: assistsLeaders.leaders,
      },
      generated_at: new Date().toISOString(),
    };
  }

  async resolveTeam(name: string, league?: string) {
    const term = (name ?? '').trim();
    if (!term) {
      throw new HttpException('name query parameter is required', HttpStatus.BAD_REQUEST);
    }

    const leagueDef = this.resolveLeagueDefinition(league);
    const warehouseLeague = leagueDef?.key;
    const season = String(this.getCurrentSeasonYear());
    const normalized = term.toLowerCase();

    const { teams } = await this.statsQuery.searchTeams({
      q: term,
      league: warehouseLeague,
      season,
      limit: 10,
    });

    const warehouseMatch =
      teams.find((team) => team.teamName.toLowerCase() === normalized) ??
      teams.find((team) => team.teamName.toLowerCase().includes(normalized)) ??
      teams[0];

    let footballDataTeam: { id?: number; name?: string; logo?: string } | null = null;
    try {
      const fdSearch = await this.getClubsSearch(term);
      const fdList = fdSearch.data ?? [];
      footballDataTeam =
        fdList.find((team: { name?: string }) => (team.name ?? '').toLowerCase() === normalized) ??
        fdList.find((team: { name?: string }) => (team.name ?? '').toLowerCase().includes(normalized)) ??
        fdList[0] ??
        null;
    } catch (error) {
      this.logger.warn(`Football-Data fallback for resolveTeam failed: ${(error as Error).message}`);
    }

    if (!warehouseMatch && !footballDataTeam) {
      throw new HttpException(
        `No team found matching "${term}"${warehouseLeague ? ` in ${warehouseLeague}` : ''}`,
        HttpStatus.NOT_FOUND,
      );
    }

    return {
      id: warehouseMatch?.id ?? null,
      externalId: warehouseMatch?.externalId ?? null,
      name: warehouseMatch?.teamName ?? footballDataTeam?.name ?? term,
      league: warehouseMatch?.league ?? warehouseLeague ?? null,
      season: warehouseMatch?.season ?? season,
      source: warehouseMatch ? 'warehouse' : 'football_data',
      footballDataId: footballDataTeam?.id ?? null,
      logo: footballDataTeam?.logo ?? null,
      matched: Boolean(warehouseMatch),
    };
  }
}

