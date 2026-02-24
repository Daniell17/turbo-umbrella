import { Injectable, Logger, HttpException, HttpStatus } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { HttpService } from '@nestjs/axios';
import { firstValueFrom } from 'rxjs';
import { CACHE_MANAGER } from '@nestjs/cache-manager';
import { Inject } from '@nestjs/common';
import { Cache } from 'cache-manager';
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
  39: 'PL',   // Premier League
  40: 'ELC',  // Championship
  61: 'FL1',  // Ligue 1
  78: 'BL1',  // Bundesliga
  88: 'DED',  // Eredivisie
  94: 'PPL',  // Primeira Liga
  135: 'SA',  // Serie A
  140: 'PD',  // La Liga
  203: 'SL',  // Super Lig
  253: 'MLS', // MLS
};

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

  private checkRateLimit(apiKey: string): void {
    const now = Date.now();
    const limit = this.rateLimitMap.get(apiKey);

    if (limit) {
      if (now < limit.resetAt) {
        if (limit.count >= 10) {
          throw new HttpException(
            'Rate limit exceeded. Please try again later.',
            HttpStatus.TOO_MANY_REQUESTS,
          );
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
      if (this.apiKey) {
        this.checkRateLimit(this.apiKey);
      }

      if (useCache) {
        const cached = await this.cacheManager.get<T>(cacheKey);
        if (cached) {
          this.logger.debug(`Cache hit for ${path}`);
          return cached;
        }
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
        throw new HttpException(
          'Rate limit exceeded. Please try again later.',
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

  /** Normalize football-data.org match to a shape compatible with existing DTOs */
  private normalizeMatch(m: any): any {
    const utcDate = m?.utcDate ?? m?.lastUpdated ?? m?.date;
    const home = m?.homeTeam ?? m?.home;
    const away = m?.awayTeam ?? m?.away;
    const score = m?.score ?? {};
    return {
      fixture: {
        id: m?.id,
        date: utcDate,
        timestamp: utcDate ? new Date(utcDate).getTime() / 1000 : undefined,
        status: m?.status ? { short: m.status, long: m.status } : undefined,
      },
      league: m?.competition ? { id: m.competition.id, name: m.competition.name } : undefined,
      teams: {
        home: home ? { id: home.id, name: home.name ?? home.shortName, logo: home.crest } : undefined,
        away: away ? { id: away.id, name: away.name ?? away.shortName, logo: away.crest } : undefined,
      },
      goals: score?.fullTime ? { home: score.fullTime.home ?? 0, away: score.fullTime.away ?? 0 } : undefined,
      score: score?.fullTime ? {
        fulltime: { home: score.fullTime.home ?? 0, away: score.fullTime.away ?? 0 },
        halftime: score.halfTime ? { home: score.halfTime.home ?? 0, away: score.halfTime.away ?? 0 } : undefined,
      } : undefined,
    };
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
    const code = query?.league ? LEAGUE_CODE_MAP[Number(query.league)] : null;
    const season = query?.season ?? this.getCurrentSeasonYear();

    if (code) {
      const data = await this.makeApiRequest<{ matches?: any[] }>(
        `/competitions/${code}/matches?season=${season}&dateFrom=${date}&dateTo=${date}`,
      );
      const list = (data?.matches ?? []) as any[];
      const normalized = list.map((m) => this.normalizeMatch(m));
      return this.toLiveResponse(normalized, { date, league: query.league, season });
    }

    const data = await this.makeApiRequest<{ matches?: any[] }>(`/matches?dateFrom=${date}&dateTo=${date}`);
    const list = (data?.matches ?? []) as any[];
    const normalized = list.map((m) => this.normalizeMatch(m));
    return this.toLiveResponse(normalized, { date });
  }

  async getMatchById(matchId: number): Promise<LiveMatchesResponseDto> {
    this.logger.log(`Fetching match by ID: ${matchId} (Football-Data.org)`);
    const data = await this.makeApiRequest<unknown>(`/matches/${matchId}`);
    const normalized = data ? [this.normalizeMatch(data)] : [];
    return this.toLiveResponse(normalized, { id: matchId });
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
    const path = `/teams/${teamId}/matches?${params.toString()}`;
    const data = await this.makeApiRequest<{ matches?: any[] }>(path).catch(() => ({ matches: [] }));
    const list = (data?.matches ?? []) as any[];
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
    const code = LEAGUE_CODE_MAP[lid];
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
    const code = LEAGUE_CODE_MAP[Number(leagueId)];
    if (!code) {
      throw new HttpException(
        `League ID ${leagueId} not mapped. Supported: ${Object.keys(LEAGUE_CODE_MAP).join(', ')}`,
        HttpStatus.BAD_REQUEST,
      );
    }
    const data = await this.makeApiRequest<unknown>(`/competitions/${code}/standings?season=${season}`);
    const standings = (data as any)?.standings ?? (data as any)?.response ?? data;
    return this.toLiveResponse(Array.isArray(standings) ? standings : [standings], { leagueId, season });
  }

  async getTopScorers(leagueId: number, season: number): Promise<any> {
    this.logger.log(`Fetching top scorers for league ${leagueId}, season ${season} (Football-Data.org)`);
    const code = LEAGUE_CODE_MAP[Number(leagueId)];
    if (!code) {
      return this.toLiveResponse([], { leagueId, season });
    }
    const data = await this.makeApiRequest<{ scorers?: any[] }>(
      `/competitions/${code}/scorers?season=${season}&limit=20`,
    ).catch(() => ({ scorers: [] }));
    const list = (data?.scorers ?? []) as any[];
    return this.toLiveResponse(list, { leagueId, season });
  }

  async getTopAssists(leagueId: number, season: number): Promise<any> {
    this.logger.log(`Fetching top assists for league ${leagueId}, season ${season} (Football-Data.org)`);
    const code = LEAGUE_CODE_MAP[Number(leagueId)];
    if (!code) {
      return this.toLiveResponse([], { leagueId, season });
    }
    const data = await this.makeApiRequest<{ scorers?: any[] }>(
      `/competitions/${code}/scorers?season=${season}&limit=20`,
    ).catch(() => ({ scorers: [] }));
    const list = (data?.scorers ?? []) as any[];
    return this.toLiveResponse(list, { leagueId, season });
  }
}
