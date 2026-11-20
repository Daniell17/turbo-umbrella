import { HttpException, HttpStatus, Inject, Injectable, Logger } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { HttpService } from '@nestjs/axios';
import { firstValueFrom } from 'rxjs';
import { CACHE_MANAGER } from '@nestjs/cache-manager';
import { Cache } from 'cache-manager';
import { StatsQueryService } from '../../domains/stats-warehouse/stats-query.service';
import { ALL_INGESTION_LEAGUES, findLeagueBySlug } from '../../shared/config/leagues.config';
import {
  GetLiveMatchesQueryDto,
  GetMatchesByDateQueryDto,
  GetTeamMatchesQueryDto,
  LiveMatchesResponseDto,
} from './dto/football.dto';
import {
  LEAGUE_CODE_MAP,
  addDays,
  attachVenueSplits,
  clampMatchDateTo,
  competitionCode,
  extractStandingsTable,
  isIsoDay,
  normalizeMatch,
  normalizeScorerEntry,
  pickLastN,
  scorerAssists,
  scorerGoals,
  seasonStartYear,
  summarizeStandings,
} from './football-data.mapper';
import type {
  FdCompetitionList,
  FdMatch,
  FdMatchList,
  FdScorer,
  FdScorerList,
  FdStandings,
  FdTeam,
  FdTeamList,
  NormalizedMatch,
} from './football-data.types';
import { toGatewayException, withRetry } from './upstream-http';

/**
 * Football-Data.org API v4 gateway (https://www.football-data.org/documentation/quickstart).
 *
 * Request path: fresh cache -> in-flight de-duplication -> local quota guard -> HTTP with timeout and
 * retry on transient errors -> on failure, a 24h stale copy if we have one -> mapped HTTP error.
 */

/** Football-Data free tier: 10 requests/minute per key. */
const UPSTREAM_LIMIT_PER_MIN = 10;
const STALE_TTL_MS = 24 * 60 * 60 * 1000;
/** Same upstream filter for /football/live and match-day live. LIVE = IN_PLAY + PAUSED. */
const FD_LIVE_MATCHES_PATH = '/matches?status=LIVE';
const QUOTA_COOLDOWN_KEY = 'football_data:quota-cooldown';

export interface ClubSummary {
  id?: number;
  name?: string;
  shortName?: string;
  country?: { name: string };
  logo?: string;
  address?: string;
}

export interface PlayerSummary {
  id: number;
  name: string;
  firstName?: string;
  lastName?: string;
  position?: string;
  nationality?: string;
  shirtNumber?: number;
  photo?: string;
  team?: { id?: number; name?: string };
  goals: number;
  playedMatches: number;
}

interface RateWindow {
  count: number;
  resetAt: number;
}

@Injectable()
export class FootballService {
  private readonly logger = new Logger(FootballService.name);
  private readonly baseUrl: string;
  private readonly apiKey: string;
  private readonly timeout: number;
  /** Mirror of the quota window for response headers (the cache copy is authoritative across instances). */
  private rateWindow: RateWindow | null = null;
  private readonly inFlight = new Map<string, Promise<unknown>>();

  constructor(
    private readonly httpService: HttpService,
    private readonly configService: ConfigService,
    private readonly statsQuery: StatsQueryService,
    @Inject(CACHE_MANAGER) private readonly cacheManager: Cache,
  ) {
    this.baseUrl = (this.configService.get<string>('footballData.baseUrl') ?? 'https://api.football-data.org/v4').replace(/\/$/, '');
    this.apiKey = this.configService.get<string>('footballData.apiKey') ?? '';
    this.timeout = this.configService.get<number>('footballData.timeout') || 10_000;
  }

  private getHeaders(): Record<string, string> {
    return this.apiKey ? { 'X-Auth-Token': this.apiKey, Accept: 'application/json' } : { Accept: 'application/json' };
  }

  /** Local guard so we answer 429 ourselves instead of burning the upstream quota. */
  private async consumeQuota(): Promise<void> {
    const key = `rate:football-data:${this.apiKey || 'anonymous'}`;
    const now = Date.now();
    let window: RateWindow | null = null;
    try {
      window = (await this.cacheManager.get<RateWindow>(key)) ?? null;
    } catch {
      window = this.rateWindow; // cache down: fall back to this instance's view
    }
    if (!window || now >= window.resetAt) window = { count: 0, resetAt: now + 60_000 };
    if (window.count >= UPSTREAM_LIMIT_PER_MIN) {
      const retryAfter = Math.max(1, Math.ceil((window.resetAt - now) / 1000));
      throw new HttpException(
        { statusCode: 429, message: 'Football-Data.org quota for this minute is used up. Try again shortly.', retryAfter },
        HttpStatus.TOO_MANY_REQUESTS,
      );
    }
    window = { count: window.count + 1, resetAt: window.resetAt };
    this.rateWindow = window;
    await this.cacheManager.set(key, window, Math.max(1, window.resetAt - now)).catch(() => undefined);
  }

  getUpstreamRateLimitStatus(): { limit: number; remaining: number; reset: number } {
    const now = Date.now();
    const w = this.rateWindow && now < this.rateWindow.resetAt ? this.rateWindow : null;
    return {
      limit: UPSTREAM_LIMIT_PER_MIN,
      remaining: w ? Math.max(0, UPSTREAM_LIMIT_PER_MIN - w.count) : UPSTREAM_LIMIT_PER_MIN,
      reset: Math.ceil((w ? w.resetAt : now + 60_000) / 1000),
    };
  }

  private toLiveResponse<T>(list: T[], params: Record<string, unknown> = {}): LiveMatchesResponseDto {
    const response = Array.isArray(list) ? list : [];
    return {
      get: 'football-data',
      parameters: params,
      errors: [],
      results: response.length,
      response: response as unknown as LiveMatchesResponseDto['response'],
    };
  }

  private cooldownKey(cacheKey: string): string {
    return `${cacheKey}:cooldown`;
  }

  private rateLimited(retryAfter: number): HttpException {
    return new HttpException(
      {
        statusCode: 429,
        message: 'Football-Data.org rate limit reached. Try again shortly.',
        retryAfter,
      },
      HttpStatus.TOO_MANY_REQUESTS,
    );
  }

  private retryAfterOf(exception: HttpException): number {
    const body = exception.getResponse();
    if (body && typeof body === 'object' && 'retryAfter' in body) {
      const n = Number((body as { retryAfter?: unknown }).retryAfter);
      if (Number.isFinite(n) && n > 0) return n;
    }
    return 60;
  }

  /** Remember a 429 so the next caller is served from cache instead of Football-Data. */
  private async rememberCooldown(cacheKey: string, retryAfterSec: number): Promise<void> {
    const ttl = Math.max(1, retryAfterSec) * 1000;
    const until = Date.now() + ttl;
    await Promise.all([
      this.cacheManager.set(this.cooldownKey(cacheKey), until, ttl),
      this.cacheManager.set(QUOTA_COOLDOWN_KEY, until, ttl),
    ]).catch(() => undefined);
  }

  private async cooldownRemaining(cacheKey: string): Promise<number | null> {
    const now = Date.now();
    const [pathUntil, globalUntil] = await Promise.all([
      this.cacheManager.get<number>(this.cooldownKey(cacheKey)).catch(() => undefined),
      this.cacheManager.get<number>(QUOTA_COOLDOWN_KEY).catch(() => undefined),
    ]);
    const until = Math.max(pathUntil ?? 0, globalUntil ?? 0);
    if (!until || until <= now) return null;
    return Math.max(1, Math.ceil((until - now) / 1000));
  }

  /**
   * GET an upstream path with caching (`ttlSec`), request coalescing, retries and a stale fallback.
   * Concurrent callers for the same path share one upstream request.
   * A recent 429 is cached and served from the stale copy so browsers cannot multiply the quota hit.
   */
  private async request<T>(path: string, ttlSec = 300): Promise<T> {
    const cacheKey = `football_data:${path}`;
    const fresh = await this.cacheManager.get<T>(cacheKey).catch(() => undefined);
    if (fresh !== undefined && fresh !== null) return fresh;

    const pending = this.inFlight.get(cacheKey) as Promise<T> | undefined;
    if (pending) return pending;

    const cooled = await this.cooldownRemaining(cacheKey);
    if (cooled != null) {
      const staleDuringCooldown = await this.cacheManager.get<T>(`${cacheKey}:stale`).catch(() => undefined);
      if (staleDuringCooldown !== undefined && staleDuringCooldown !== null) {
        this.logger.warn(`Serving stale data for ${path} during Football-Data cooldown`);
        return staleDuringCooldown;
      }
      throw this.rateLimited(cooled);
    }

    const run = (async () => {
      try {
        await this.consumeQuota();
        const url = `${this.baseUrl}${path.startsWith('/') ? '' : '/'}${path}`;
        const data = await withRetry(
          async () => (await firstValueFrom(this.httpService.get<T>(url, { headers: this.getHeaders(), timeout: this.timeout }))).data,
          { retries: 2, baseDelayMs: 300, onRetry: (n, err) => this.logger.warn(`Retry ${n} for ${path}: ${(err as Error)?.message}`) },
        );
        await Promise.all([
          this.cacheManager.set(cacheKey, data, ttlSec * 1000),
          this.cacheManager.set(`${cacheKey}:stale`, data, STALE_TTL_MS),
        ]).catch(() => undefined);
        return data;
      } catch (err) {
        const mapped = toGatewayException(err);
        if (mapped.getStatus() === HttpStatus.TOO_MANY_REQUESTS) {
          await this.rememberCooldown(cacheKey, this.retryAfterOf(mapped));
        }
        // Serve yesterday's data rather than an error, except for "doesn't exist" answers.
        if (mapped.getStatus() !== HttpStatus.NOT_FOUND) {
          const stale = await this.cacheManager.get<T>(`${cacheKey}:stale`).catch(() => undefined);
          if (stale !== undefined && stale !== null) {
            this.logger.warn(`Serving stale data for ${path} (${mapped.getStatus()})`);
            return stale;
          }
        }
        this.logger.error(`Football-Data ${path} failed with ${mapped.getStatus()}: ${(err as Error)?.message}`);
        throw mapped;
      } finally {
        this.inFlight.delete(cacheKey);
      }
    })();
    this.inFlight.set(cacheKey, run);
    return run;
  }

  /** Same as request(), but turns any failure into `fallback` (for optional parts of a page). */
  private async requestOr<T>(path: string, fallback: T, ttlSec?: number): Promise<T> {
    try {
      return await this.request<T>(path, ttlSec);
    } catch (err) {
      this.logger.warn(`Optional upstream call ${path} failed: ${(err as Error)?.message}`);
      return fallback;
    }
  }

  private normalizeAll(list: FdMatch[] | undefined): NormalizedMatch[] {
    return (list ?? []).map((m) => normalizeMatch(m));
  }

  async getLiveMatches(_query?: GetLiveMatchesQueryDto): Promise<LiveMatchesResponseDto> {
    const data = await this.request<FdMatchList>(FD_LIVE_MATCHES_PATH, 60);
    return this.toLiveResponse(this.normalizeAll(data.matches), { live: 'all' });
  }

  async getMatchesByDate(query: GetMatchesByDateQueryDto = {}): Promise<LiveMatchesResponseDto> {
    const date = query.date && isIsoDay(query.date) ? query.date : new Date().toISOString().slice(0, 10);
    const dateTo = clampMatchDateTo(date, query.dateTo);
    const code = competitionCode(query.league);
    const season = query.season ? Number(query.season) : seasonStartYear();

    // Football-Data returns nothing when dateFrom === dateTo, so ask for [date, date+1] and keep `date` only.
    const singleDay = dateTo === date;
    const queryTo = singleDay ? addDays(date, 1) : dateTo;
    const keep = (m: FdMatch) => !singleDay || (typeof m.utcDate === 'string' && m.utcDate.startsWith(date));

    if (code) {
      const data = await this.request<FdMatchList>(`/competitions/${code}/matches?season=${season}&dateFrom=${date}&dateTo=${queryTo}`, 120);
      return this.toLiveResponse(this.normalizeAll((data.matches ?? []).filter(keep)), { date, dateTo, league: query.league, season });
    }
    const data = await this.request<FdMatchList>(`/matches?dateFrom=${date}&dateTo=${queryTo}`, 120);
    return this.toLiveResponse(this.normalizeAll((data.matches ?? []).filter(keep)), { date, dateTo });
  }

  async getMatchById(matchId: number): Promise<LiveMatchesResponseDto> {
    const data = await this.request<FdMatch>(`/matches/${matchId}`, 60);
    return this.toLiveResponse(data ? [normalizeMatch(data, true)] : [], { id: matchId });
  }

  /** Head-to-head: finished matches this season that both teams' fixture lists share. */
  async getMatchH2h(matchId: number, limit = 10): Promise<LiveMatchesResponseDto> {
    const raw = await this.request<FdMatch>(`/matches/${matchId}`, 60);
    const homeId = raw?.homeTeam?.id;
    const awayId = raw?.awayTeam?.id;
    if (!homeId || !awayId) return this.toLiveResponse([], { id: matchId, h2h: true });

    const season = seasonStartYear();
    const path = (id: number) => `/teams/${id}/matches?status=FINISHED&season=${season}`;
    const [homeRes, awayRes] = await Promise.all([
      this.requestOr<FdMatchList>(path(homeId), { matches: [] }, 600),
      this.requestOr<FdMatchList>(path(awayId), { matches: [] }, 600),
    ]);
    const awayIds = new Set((awayRes.matches ?? []).map((m) => m.id).filter((id): id is number => typeof id === 'number'));
    const h2h = (homeRes.matches ?? [])
      .filter((m) => m.id != null && awayIds.has(m.id))
      .filter((m) => {
        const ids = [m.homeTeam?.id, m.awayTeam?.id];
        return ids.includes(homeId) && ids.includes(awayId);
      })
      .sort((a, b) => String(b.utcDate ?? '').localeCompare(String(a.utcDate ?? '')))
      .slice(0, limit)
      .map((m) => normalizeMatch(m));
    return this.toLiveResponse(h2h, { id: matchId, homeId, awayId, h2h: true });
  }

  private assertFootballDataTeamId(teamId: number): void {
    if (!Number.isInteger(teamId) || teamId <= 0) {
      throw new HttpException(
        { statusCode: 400, message: 'teamId must be a positive Football-Data club id' },
        HttpStatus.BAD_REQUEST,
      );
    }
  }

  async getTeamById(teamId: number): Promise<LiveMatchesResponseDto> {
    this.assertFootballDataTeamId(teamId);
    const data = await this.request<FdTeam>(`/teams/${teamId}`, 3600);
    return this.toLiveResponse(data ? [data] : [], { id: teamId });
  }

  async getTeamMatches(teamId: number, query: GetTeamMatchesQueryDto = {}): Promise<LiveMatchesResponseDto> {
    this.assertFootballDataTeamId(teamId);
    const params = new URLSearchParams();
    if (query.season) params.set('season', String(query.season));
    const nextN = Number(query.next);
    const lastN = Number(query.last);
    const wantNext = Number.isInteger(nextN) && nextN > 0;
    const wantLast = !wantNext && Number.isInteger(lastN) && lastN > 0;

    if (wantNext) {
      params.set('status', 'SCHEDULED,TIMED');
      params.set('limit', String(Math.min(nextN, 20))); // ascending order, so `limit` gives the soonest
    } else if (wantLast) {
      // Upstream `limit` would return the season's OLDEST results; fetch the finished list and take the tail.
      params.set('status', 'FINISHED');
    }
    const qs = params.toString();
    const data = await this.requestOr<FdMatchList>(`/teams/${teamId}/matches${qs ? `?${qs}` : ''}`, { matches: [] }, 600);
    let list = data.matches ?? [];
    if (wantLast) list = pickLastN(list, Math.min(lastN, 20));
    else if (wantNext) list = list.slice(0, nextN);
    return this.toLiveResponse(this.normalizeAll(list), { teamId });
  }

  /** Raw finished matches for one competition and season in a single upstream call (used by ingestion). */
  async getCompetitionMatchesRaw(leagueId: number, season: number): Promise<FdMatch[]> {
    const code = competitionCode(leagueId);
    if (!code) return [];
    const data = await this.request<FdMatchList>(`/competitions/${code}/matches?season=${season}&status=FINISHED`, 1800);
    return data.matches ?? [];
  }

  /** Raw scorers list (goals, assists, penalties) for ingestion. */
  async getScorersRaw(leagueId: number, season: number, limit = 50): Promise<FdScorer[]> {
    const code = competitionCode(leagueId);
    if (!code) return [];
    const data = await this.request<FdScorerList>(`/competitions/${code}/scorers?season=${season}&limit=${limit}`, 900);
    return data.scorers ?? [];
  }

  async getLeagues(): Promise<LiveMatchesResponseDto> {
    const data = await this.request<FdCompetitionList>('/competitions', 86_400);
    return this.toLiveResponse(data.competitions ?? [], {});
  }

  /**
   * Teams list from competition team lists (GET /v4/teams is 403 on the free tier).
   */
  async getClubsSearch(searchTerm: string): Promise<{ data: ClubSummary[] }> {
    const term = (searchTerm ?? '').trim().toLowerCase();
    const season = seasonStartYear();
    const results = await Promise.all(
      (['PL', 'PD', 'SA', 'BL1', 'FL1'] as const).map((code) => this.requestOr<FdTeamList>(`/competitions/${code}/teams?season=${season}`, { teams: [] }, 86_400)),
    );
    const byId = new Map<number, FdTeam>();
    for (const data of results) for (const t of data.teams ?? []) if (t.id != null && !byId.has(t.id)) byId.set(t.id, t);
    const list = [...byId.values()].filter((t) => !term || `${t.name ?? ''} ${t.shortName ?? ''} ${t.tla ?? ''}`.toLowerCase().includes(term));
    return {
      data: list.map((t) => ({
        id: t.id,
        name: t.name ?? t.shortName,
        shortName: t.shortName,
        country: t.area?.name ? { name: t.area.name } : typeof t.country === 'string' ? { name: t.country } : undefined,
        logo: t.crest ?? t.emblem ?? t.logo,
        address: t.address,
      })),
    };
  }

  /** Football-Data has no person search; merge top scorers across leagues, keeping each player's best line. */
  async getPlayersSearch(searchTerm: string): Promise<{ data: PlayerSummary[] }> {
    const term = (searchTerm ?? '').trim().toLowerCase();
    const season = seasonStartYear();
    const results = await Promise.all(
      (['PL', 'PD', 'SA', 'BL1', 'FL1', 'DED'] as const).map((code) =>
        this.requestOr<FdScorerList>(`/competitions/${code}/scorers?season=${season}&limit=50`, { scorers: [] }, 900),
      ),
    );
    const byId = new Map<number, PlayerSummary>();
    for (const data of results) {
      for (const s of data.scorers ?? []) {
        const p = s.player ?? s.person;
        if (!p?.id) continue;
        const goals = Number(s.goals ?? s.numberOfGoals ?? 0);
        const team = s.team ? { id: s.team.id, name: s.team.name ?? s.team.shortName } : undefined;
        const existing = byId.get(p.id);
        if (existing) {
          if (goals > existing.goals) Object.assign(existing, { goals, playedMatches: Number(s.playedMatches ?? 0), team: team ?? existing.team });
          continue;
        }
        byId.set(p.id, {
          id: p.id,
          name: p.name ?? [p.firstName, p.lastName].filter(Boolean).join(' '),
          firstName: p.firstName,
          lastName: p.lastName,
          position: p.position,
          nationality: p.nationality,
          shirtNumber: p.shirtNumber,
          photo: p.photo,
          team,
          goals,
          playedMatches: Number(s.playedMatches ?? 0),
        });
      }
    }
    const list = [...byId.values()].filter(
      (p) => !term || p.name.toLowerCase().includes(term) || (p.nationality ?? '').toLowerCase().includes(term),
    );
    return { data: list };
  }

  async getTeams(leagueId?: number, season?: number, limit?: number): Promise<LiveMatchesResponseDto> {
    const lid = leagueId != null ? Number(leagueId) : 39;
    const sec = season ?? seasonStartYear();
    const code = competitionCode(lid);
    if (!code) return this.toLiveResponse([], { league: lid, season: sec });
    const data = await this.requestOr<FdTeamList>(`/competitions/${code}/teams?season=${sec}`, { teams: [] }, 86_400);
    const teams = limit ? (data.teams ?? []).slice(0, limit) : data.teams ?? [];
    const normalized = teams.map((t) => ({
      id: t.id,
      name: t.name ?? t.shortName,
      logo: t.crest ?? t.emblem,
      league: data.competition?.name,
      country: t.area?.name,
    }));
    return this.toLiveResponse(normalized, { league: lid, season: sec });
  }

  async getStandings(leagueId: number, season: number): Promise<LiveMatchesResponseDto> {
    const code = competitionCode(leagueId);
    if (!code) {
      throw new HttpException(
        { statusCode: 400, message: `League ID ${leagueId} is not supported. Supported: ${Object.keys(LEAGUE_CODE_MAP).join(', ')}` },
        HttpStatus.BAD_REQUEST,
      );
    }
    const data = await this.request<FdStandings>(`/competitions/${code}/standings?season=${season}`, 900);
    return this.toLiveResponse(attachVenueSplits(data.standings ?? []), { leagueId, season });
  }

  async getTopScorers(leagueId: number, season: number): Promise<LiveMatchesResponseDto> {
    const code = competitionCode(leagueId);
    if (!code) return this.toLiveResponse([], { leagueId, season });
    const data = await this.requestOr<FdScorerList>(`/competitions/${code}/scorers?season=${season}&limit=20`, { scorers: [] }, 900);
    const list = (data.scorers ?? []).map(normalizeScorerEntry).sort((a, b) => scorerGoals(b) - scorerGoals(a));
    return this.toLiveResponse(list, { leagueId, season });
  }

  async getTopAssists(leagueId: number, season: number): Promise<LiveMatchesResponseDto> {
    const code = competitionCode(leagueId);
    if (!code) return this.toLiveResponse([], { leagueId, season });
    const data = await this.requestOr<FdScorerList>(`/competitions/${code}/scorers?season=${season}&limit=50`, { scorers: [] }, 900);
    const list = (data.scorers ?? [])
      .map(normalizeScorerEntry)
      .filter((p) => scorerAssists(p) > 0)
      .sort((a, b) => scorerAssists(b) - scorerAssists(a))
      .slice(0, 20);
    return this.toLiveResponse(list, { leagueId, season });
  }

  async getMatchDay(query: { league?: number; season?: number; timezone?: string }) {
    const leagueId = query.league ?? 39;
    const season = query.season ?? seasonStartYear();
    const date = new Date().toISOString().slice(0, 10);

    const [live, today, standings] = await Promise.all([
      this.requestOr<FdMatchList>(FD_LIVE_MATCHES_PATH, { matches: [] }, 60),
      this.getMatchesByDate({ date, league: String(leagueId), season: String(season), timezone: query.timezone }),
      this.getStandings(leagueId, season).catch(() => this.toLiveResponse([], { leagueId, season })),
    ]);

    const table = extractStandingsTable(standings.response);
    // The upstream live feed is global; only show this competition's games on its board.
    const code = competitionCode(leagueId);
    const liveFiltered = this.normalizeAll((live.matches ?? []).filter((m) => m.competition?.code === code || String(m.competition?.id) === code));

    return {
      date,
      league_id: leagueId,
      season,
      live: this.toLiveResponse(liveFiltered, { live: 'all', league: leagueId }),
      today,
      standings: this.toLiveResponse([{ table, league: { id: leagueId } }], { leagueId, season }),
      standings_summary: { league_id: leagueId, season, ...summarizeStandings(table, 10) },
    };
  }

  private resolveLeagueDefinition(league?: string) {
    if (!league) return ALL_INGESTION_LEAGUES.find((l) => l.key === 'EPL');
    const bySlug = findLeagueBySlug(league);
    if (bySlug) return bySlug;
    const numeric = Number(league);
    if (Number.isFinite(numeric)) return ALL_INGESTION_LEAGUES.find((l) => l.legacyLeagueId === numeric);
    return ALL_INGESTION_LEAGUES.find((l) => l.key.toLowerCase() === league.toLowerCase());
  }

  async getStatsBundle(query: { league?: string; season?: number }) {
    const leagueDef = this.resolveLeagueDefinition(query.league);
    if (!leagueDef) {
      throw new HttpException(
        { statusCode: 400, message: `Unknown league "${query.league}". Use a league key (e.g. EPL), code (PL), or legacy ID.` },
        HttpStatus.BAD_REQUEST,
      );
    }
    const leagueId = leagueDef.legacyLeagueId;
    const season = query.season ?? seasonStartYear();
    const warehouseLeague = leagueDef.key;
    const leaders = (metric: 'goals' | 'xg' | 'assists') =>
      this.statsQuery.getLeaders({ metric, league: warehouseLeague, limit: 10 }).catch(() => ({ metric, league: warehouseLeague, leaders: [] }));

    const [scorers, standings, goalsLeaders, xgLeaders, assistsLeaders] = await Promise.all([
      this.getTopScorers(leagueId, season),
      this.getStandings(leagueId, season).catch(() => this.toLiveResponse([], { leagueId, season })),
      leaders('goals'),
      leaders('xg'),
      leaders('assists'),
    ]);

    return {
      league: { key: leagueDef.key, name: leagueDef.name, legacy_id: leagueId, football_data_code: leagueDef.footballDataCode },
      season,
      scorers,
      standings_snippet: summarizeStandings(extractStandingsTable(standings.response), 10),
      warehouse_leaders: { goals: goalsLeaders.leaders, xg: xgLeaders.leaders, assists: assistsLeaders.leaders },
      generated_at: new Date().toISOString(),
    };
  }

  async resolveTeam(name: string, league?: string) {
    const term = (name ?? '').trim();
    if (!term) throw new HttpException({ statusCode: 400, message: 'name query parameter is required' }, HttpStatus.BAD_REQUEST);

    const leagueDef = this.resolveLeagueDefinition(league);
    const warehouseLeague = leagueDef?.key;
    const season = String(seasonStartYear());
    const normalized = term.toLowerCase();

    const [{ teams }, fdSearch] = await Promise.all([
      this.statsQuery.searchTeams({ q: term, league: warehouseLeague, season, limit: 10 }).catch(() => ({ teams: [] as { teamName: string; id?: string; externalId?: string; league?: string; season?: string }[] })),
      this.getClubsSearch(term).catch(() => ({ data: [] as ClubSummary[] })),
    ]);

    const byName = <T>(list: T[], get: (t: T) => string) =>
      list.find((t) => get(t).toLowerCase() === normalized) ?? list.find((t) => get(t).toLowerCase().includes(normalized)) ?? list[0];
    const warehouseMatch = byName(teams, (t) => t.teamName);
    const footballDataTeam = byName(fdSearch.data, (t) => t.name ?? '') ?? null;

    if (!warehouseMatch && !footballDataTeam) {
      throw new HttpException(
        { statusCode: 404, message: `No team found matching "${term}"${warehouseLeague ? ` in ${warehouseLeague}` : ''}` },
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
