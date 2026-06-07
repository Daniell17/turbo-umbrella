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

@Injectable()
export class UnderstatService {
  private readonly logger = new Logger(UnderstatService.name);

  constructor(
    private readonly scraper: UnderstatScraperService,
    private readonly configService: ConfigService,
    @Inject(CACHE_MANAGER) private cacheManager: Cache,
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
        return cached;
      }
      const fromFile = readUnderstatFileCache<UnderstatLeaguePayload>(cacheKey);
      if (fromFile) {
        this.logger.debug(`Understat file cache hit: ${cacheKey}`);
        const ttlMs = (this.configService.get<number>('understat.cacheTtlSeconds') ?? 21600) * 1000;
        await this.cacheManager.set(cacheKey, fromFile, ttlMs);
        return fromFile;
      }
    }

    const payload = await this.scraper.scrapeLeague(league.understatSlug, seasonYear);
    const ttlMs = (this.configService.get<number>('understat.cacheTtlSeconds') ?? 21600) * 1000;
    await this.cacheManager.set(cacheKey, payload, ttlMs);
    writeUnderstatFileCache(cacheKey, payload);
    return payload;
  }

  async syncLeague(slug: string, season?: number) {
    const payload = await this.getLeague(slug, season, true);
    return {
      ok: true,
      refreshed: true,
      recordsRead: payload.matches.length + payload.teams.length,
      league: payload.league.understatSlug,
      season: payload.season,
      scrapedAt: payload.scrapedAt,
    };
  }

  async syncAll(season?: number) {
    const seasonYear = this.scraper.getSeasonYear(season);
    const result = await this.scraper.scrapeAllLeagues(seasonYear);
    const ttlMs = (this.configService.get<number>('understat.cacheTtlSeconds') ?? 21600) * 1000;

    for (const leaguePayload of result.leagues) {
      const cacheKey = this.cacheKey(leaguePayload.league.understatSlug, seasonYear);
      await this.cacheManager.set(cacheKey, leaguePayload, ttlMs);
      writeUnderstatFileCache(cacheKey, leaguePayload);
    }

    const recordsRead = result.leagues.reduce(
      (sum, l) => sum + l.matches.length + l.teams.length,
      0,
    );

    return {
      ok: result.errors.length === 0,
      season: seasonYear,
      scrapedAt: result.scrapedAt,
      leaguesSynced: result.leagues.length,
      recordsRead,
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
