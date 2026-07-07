import { Inject, Injectable, Logger, NotFoundException } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { CACHE_MANAGER } from '@nestjs/cache-manager';
import { Cache } from 'cache-manager';
import {
  UnderstatLeaguePayload,
  UnderstatScraperService,
} from './understat-scraper.service';
import { TOP_5_LEAGUES } from './top-leagues.config';
import { readUnderstatFileCache, writeUnderstatFileCache } from './understat-file-cache';
import {
  PlayerStatsRepository,
  TeamSeasonStatsRepository,
  type PlayerStatRow,
  type TeamStatRow,
} from '../../domains/stats-warehouse/repositories/warehouse.repositories';

@Injectable()
export class UnderstatService {
  private readonly logger = new Logger(UnderstatService.name);

  constructor(
    private readonly scraper: UnderstatScraperService,
    private readonly configService: ConfigService,
    @Inject(CACHE_MANAGER) private cacheManager: Cache,
    private readonly playerStats: PlayerStatsRepository,
    private readonly teamStats: TeamSeasonStatsRepository,
  ) {}

  listLeagues() {
    return {
      source: 'understat',
      leagues: TOP_5_LEAGUES.map((l) => ({
        key: l.key,
        name: l.name,
        country: l.country,
        understatSlug: l.understatSlug,
        footballDataCode: l.footballDataCode,
        legacyLeagueId: l.legacyLeagueId,
      })),
    };
  }

  async getLeague(slug: string, season?: number, refresh = false): Promise<UnderstatLeaguePayload> {
    const league = this.scraper.resolveLeague(slug);
    const seasonYear = this.scraper.getSeasonYear(season);
    const cacheKey = this.cacheKey(league.understatSlug, seasonYear);

    if (!refresh) {
      const cached = await this.cacheManager.get<UnderstatLeaguePayload>(cacheKey);
      if (cached) {
        this.logger.debug(`Understat cache hit: ${cacheKey}`);
        return { ...cached, players: cached.players ?? [] };
      }
      const fromFile = readUnderstatFileCache<UnderstatLeaguePayload>(cacheKey);
      if (fromFile) {
        this.logger.debug(`Understat file cache hit: ${cacheKey}`);
        const normalized = { ...fromFile, players: fromFile.players ?? [] };
        const ttlMs = (this.configService.get<number>('understat.cacheTtlSeconds') ?? 21600) * 1000;
        await this.cacheManager.set(cacheKey, normalized, ttlMs);
        return normalized;
      }
    }

    const payload = await this.scraper.scrapeLeague(league.understatSlug, seasonYear);
    const withPlayers = { ...payload, players: payload.players ?? [] };
    const ttlMs = (this.configService.get<number>('understat.cacheTtlSeconds') ?? 21600) * 1000;
    await this.cacheManager.set(cacheKey, withPlayers, ttlMs);
    writeUnderstatFileCache(cacheKey, withPlayers);
    return withPlayers;
  }

  private toTeamRows(payload: UnderstatLeaguePayload): TeamStatRow[] {
    return payload.teams.map((t) => ({
      externalId: `team_${t.id}`,
      teamName: t.name,
      league: payload.league.name,
      season: String(payload.season),
      metrics: { xg: Number(t.xG ?? 0), xga: Number(t.xGA ?? 0) },
      source: 'understat',
    }));
  }

  private toPlayerRows(payload: UnderstatLeaguePayload, season?: string): PlayerStatRow[] {
    const seasonStr = season ?? String(payload.season);
    return payload.players.map((p) => ({
      externalId: `us_${p.id}`,
      playerName: p.playerName,
      teamName: p.teamName,
      league: payload.league.name,
      season: seasonStr,
      position: p.position,
      minutes: p.minutes ?? 0,
      metrics: {
        goals: Number(p.goals ?? 0),
        assists: Number(p.assists ?? 0),
        xg: Number(p.xG ?? 0),
        xa: Number(p.xA ?? 0),
        npg: Number(p.npg ?? 0),
        npxg: Number(p.npxG ?? 0),
        shots: Number(p.shots ?? 0),
        key_passes: Number(p.keyPasses ?? 0),
        xg_chain: Number(p.xGChain ?? 0),
        xg_buildup: Number(p.xGBuildup ?? 0),
      },
      source: 'understat',
    }));
  }

  async syncLeague(slug: string, season?: number) {
    const payload = await this.getLeague(slug, season, true);
    await this.teamStats.upsertBatch(this.toTeamRows(payload));
    const { synced: playersSynced } = await this.playerStats.upsertBatch(this.toPlayerRows(payload));
    return {
      ok: true,
      refreshed: true,
      recordsRead: payload.matches.length + payload.teams.length + payload.players.length,
      playersSynced,
      league: payload.league.understatSlug,
      season: payload.season,
      scrapedAt: payload.scrapedAt,
    };
  }

  async syncAll(season?: number) {
    const seasonYear = this.scraper.getSeasonYear(season);
    const result = await this.scraper.scrapeAllLeagues(seasonYear);
    const ttlMs = (this.configService.get<number>('understat.cacheTtlSeconds') ?? 21600) * 1000;

    let recordsSynced = 0;
    for (const leaguePayload of result.leagues) {
      const cacheKey = this.cacheKey(leaguePayload.league.understatSlug, seasonYear);
      await this.cacheManager.set(cacheKey, leaguePayload, ttlMs);
      writeUnderstatFileCache(cacheKey, leaguePayload);
      const { synced: teamsSynced } = await this.teamStats.upsertBatch(this.toTeamRows(leaguePayload));
      const { synced: playersSynced } = await this.playerStats.upsertBatch(
        this.toPlayerRows(leaguePayload, String(seasonYear)),
      );
      recordsSynced += teamsSynced + playersSynced;
    }

    const recordsRead = result.leagues.reduce(
      (sum, l) => sum + l.matches.length + l.teams.length + l.players.length,
      0,
    );

    return {
      ok: result.errors.length === 0,
      season: seasonYear,
      scrapedAt: result.scrapedAt,
      leaguesSynced: result.leagues.length,
      recordsRead,
      recordsSynced,
      errors: result.errors,
    };
  }

  async getMatches(slug: string, season?: number) {
    const payload = await this.getLeague(slug, season);
    return {
      get: 'understat',
      parameters: { league: payload.league.understatSlug, season: payload.season },
      results: payload.matches.length,
      scrapedAt: payload.scrapedAt,
      response: payload.matches,
    };
  }

  async getTeams(slug: string, season?: number) {
    const payload = await this.getLeague(slug, season);
    return {
      get: 'understat',
      parameters: { league: payload.league.understatSlug, season: payload.season },
      results: payload.teams.length,
      scrapedAt: payload.scrapedAt,
      response: payload.teams,
    };
  }

  async getMatchById(slug: string, matchId: string, season?: number) {
    const payload = await this.getLeague(slug, season);
    const match = payload.matches.find((m) => m.id === String(matchId));
    if (!match) {
      throw new NotFoundException(`Understat match ${matchId} not found in ${slug}`);
    }
    return {
      get: 'understat',
      parameters: { league: payload.league.understatSlug, season: payload.season, id: matchId },
      results: 1,
      scrapedAt: payload.scrapedAt,
      response: [match],
    };
  }

  private cacheKey(slug: string, season: number) {
    return `understat_league_${slug}_${season}`;
  }
}
