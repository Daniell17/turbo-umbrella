import { Injectable, Logger } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import * as cheerio from 'cheerio';
import {
  currentFootballSeasonStartYear,
  fbrefSeasonLabel,
  findLeagueBySlug,
  FBREF_LEAGUES,
  type LeagueDefinition,
} from '../../shared/config/leagues.config';
import {
  fetchHtml,
  parseNum,
  sleep,
  launchStealthBrowser,
  fetchPageHtmlWithBrowser,
} from '../../common/scraper/scraper-http';
import { ScraperCacheService } from '../../domains/stats-warehouse/scraper-cache.service';
import {
  PlayerStatsRepository,
  type PlayerStatRow,
} from '../../domains/stats-warehouse/repositories/warehouse.repositories';

export type FbrefPlayerDto = {
  externalId: string;
  playerName: string;
  teamName: string;
  position: string;
  minutes: number;
  metrics: Record<string, number>;
};

export type FbrefLeaguePayload = {
  league: LeagueDefinition;
  season: number;
  scrapedAt: string;
  source: 'fbref';
  url: string;
  players: FbrefPlayerDto[];
};

const FBREF_TABLES = [
  { id: 'stats_standard', suffix: 'stats', metrics: ['goals', 'assists', 'goals_pens', 'xg', 'npxg', 'xa', 'npxg_xag', 'minutes', 'position'] },
  { id: 'stats_shooting', suffix: 'shooting', metrics: ['shots', 'shots_on_target', 'shots_free_kicks', 'npxg', 'xg_net'] },
  { id: 'stats_passing', suffix: 'passing', metrics: ['passes_completed', 'passes', 'passes_pct', 'progressive_passes', 'passes_into_final_third', 'crosses'] },
  { id: 'stats_defense', suffix: 'defense', metrics: ['tackles', 'tackles_won', 'blocks', 'interceptions', 'clearances', 'pressures'] },
  { id: 'stats_possession', suffix: 'possession', metrics: ['touches', 'take_ons_won', 'progressive_carries', 'carries_into_final_third'] },
] as const;

@Injectable()
export class FbrefScraperService {
  private readonly logger = new Logger(FbrefScraperService.name);
  private readonly baseUrl = 'https://fbref.com';

  constructor(
    private readonly configService: ConfigService,
    private readonly playerStats: PlayerStatsRepository,
    private readonly cache: ScraperCacheService,
  ) {}

  isEnabled(): boolean {
    return this.configService.get<boolean>('fbref.enabled') !== false;
  }

  listLeagues() {
    return FBREF_LEAGUES;
  }

  getSeasonYear(override?: number): number {
    if (override != null && Number.isFinite(override)) return override;
    const configured = this.configService.get<number>('fbref.season');
    if (configured) return configured;
    return currentFootballSeasonStartYear();
  }

  async scrapeLeague(slug: string, season?: number): Promise<FbrefLeaguePayload> {
    if (!this.isEnabled()) {
      throw new Error('FBref scraper is disabled (FBREF_ENABLED=false)');
    }

    const league = findLeagueBySlug(slug);
    if (!league?.fbrefCompId) {
      throw new Error(`Unknown or unsupported FBref league: ${slug}`);
    }

    const seasonYear = this.getSeasonYear(season);
    const cacheKey = `league_${league.fbrefCompId}_${seasonYear}_merged`;
    const cached = await this.cache.get<FbrefLeaguePayload>('fbref', cacheKey);
    if (cached) {
      this.logger.debug(`FBref cache hit: ${cacheKey}`);
      return cached;
    }

    const seasonLabel = fbrefSeasonLabel(seasonYear);
    const merged = new Map<string, FbrefPlayerDto>();
    let primaryUrl = '';
    const browser = await launchStealthBrowser(true);

    try {
      for (const table of FBREF_TABLES) {
        const url = `${this.baseUrl}/en/comps/${league.fbrefCompId}/${seasonLabel}/${table.suffix}/${seasonLabel}-${league.fbrefSlug}-${table.suffix === 'stats' ? 'Stats' : table.suffix.charAt(0).toUpperCase() + table.suffix.slice(1)}`;
        if (table.suffix === 'stats') primaryUrl = url;
        else {
          const altUrl = `${this.baseUrl}/en/comps/${league.fbrefCompId}/${seasonLabel}/${table.suffix}/${seasonLabel}-${league.fbrefSlug}-${capitalize(table.suffix)}`;
          await this.mergeTable(altUrl, league, table.id, table.metrics as unknown as string[], merged, browser);
        }
        if (table.suffix === 'stats') {
          await this.mergeTable(url, league, table.id, table.metrics as unknown as string[], merged, browser);
        }
        await sleep(1500);
      }
    } finally {
      await browser.close();
    }

    const players = [...merged.values()];
    const payload: FbrefLeaguePayload = {
      league,
      season: seasonYear,
      scrapedAt: new Date().toISOString(),
      source: 'fbref',
      url: primaryUrl,
      players,
    };

    await this.cache.set('fbref', cacheKey, payload);
    this.logger.log(`FBref ${league.key}: ${players.length} players (${FBREF_TABLES.length} tables)`);
    return payload;
  }

  private async fetchTableHtml(
    url: string,
    browser: import('../../common/scraper/scraper-http').PuppeteerBrowser,
  ): Promise<string> {
    const timeoutMs = this.configService.get<number>('fbref.timeoutMs') ?? 45000;
    const html = await fetchPageHtmlWithBrowser(browser, url, {
      timeoutMs,
      cookieDomain: 'fbref.com',
    });
    if (html.includes('Just a moment') || html.includes('security verification')) {
      throw new Error(
        `FBref blocked by Cloudflare for ${url} — set FBREF_COOKIES from a logged-in browser session or run from a residential IP`,
      );
    }
    if (!html.includes('stats_standard') && !html.includes('stats_shooting')) {
      throw new Error(`FBref table markup missing for ${url}`);
    }
    return html;
  }

  private async mergeTable(
    url: string,
    league: LeagueDefinition,
    tableId: string,
    metricStats: string[],
    merged: Map<string, FbrefPlayerDto>,
    browser: import('../../common/scraper/scraper-http').PuppeteerBrowser,
  ) {
    this.logger.debug(`Scraping FBref table ${tableId}: ${url}`);
    const html = await this.fetchTableHtml(url, browser);
    const rows = this.parseStatsTable(html, league, tableId, metricStats);
    for (const row of rows) {
      const existing = merged.get(row.externalId);
      if (existing) {
        existing.metrics = { ...existing.metrics, ...row.metrics };
        if (row.minutes > existing.minutes) existing.minutes = row.minutes;
        if (row.position !== 'Unknown') existing.position = row.position;
      } else {
        merged.set(row.externalId, row);
      }
    }
  }

  async syncLeague(slug: string, season?: number) {
    const payload = await this.scrapeLeague(slug, season);
    const rows: PlayerStatRow[] = payload.players.map((p) => ({
      externalId: p.externalId,
      playerName: p.playerName,
      teamName: p.teamName,
      league: payload.league.name,
      season: String(payload.season),
      position: p.position,
      minutes: p.minutes,
      metrics: p.metrics,
      source: 'fbref',
    }));
    const { synced } = await this.playerStats.upsertBatch(rows);
    return { ok: true, league: payload.league.key, season: payload.season, players: payload.players.length, synced };
  }

  async scrapeAllLeagues(season?: number) {
    const seasonYear = this.getSeasonYear(season);
    const leagues: FbrefLeaguePayload[] = [];
    const errors: { slug: string; message: string }[] = [];

    for (const league of this.listLeagues()) {
      try {
        leagues.push(await this.scrapeLeague(league.fbrefSlug, seasonYear));
      } catch (error) {
        const message = error instanceof Error ? error.message : String(error);
        this.logger.error(`FBref scrape failed for ${league.key}: ${message}`);
        errors.push({ slug: league.fbrefSlug, message });
      }
      await sleep(3000);
    }

    return { season: seasonYear, scrapedAt: new Date().toISOString(), leagues, errors };
  }

  async syncAllLeagues(season?: number) {
    const result = await this.scrapeAllLeagues(season);
    let totalSynced = 0;
    for (const payload of result.leagues) {
      const rows: PlayerStatRow[] = payload.players.map((p) => ({
        externalId: p.externalId,
        playerName: p.playerName,
        teamName: p.teamName,
        league: payload.league.name,
        season: String(payload.season),
        position: p.position,
        minutes: p.minutes,
        metrics: p.metrics,
        source: 'fbref',
      }));
      const { synced } = await this.playerStats.upsertBatch(rows);
      totalSynced += synced;
    }
    return { ...result, totalSynced };
  }

  private parseStatsTable(
    html: string,
    league: LeagueDefinition,
    tableId: string,
    metricStats: string[],
  ): FbrefPlayerDto[] {
    const $ = cheerio.load(html);
    const table = $(`#${tableId}`);
    if (!table.length) {
      this.logger.warn(`FBref table #${tableId} not found for ${league.key}`);
      return [];
    }

    const players: FbrefPlayerDto[] = [];
    table.find('tbody tr').each((_, row) => {
      const $row = $(row);
      if ($row.hasClass('thead') || $row.hasClass('spacer')) return;

      const playerCell = $row.find('[data-stat="player"] a').first();
      const name = playerCell.text().trim();
      if (!name) return;

      const href = playerCell.attr('href') || '';
      const idMatch = href.match(/\/players\/([a-f0-9]+)\//i);
      const externalId = idMatch ? idMatch[1] : `fbref_${name.toLowerCase().replace(/\s+/g, '_')}`;

      const team = $row.find('[data-stat="team"] a').text().trim() || $row.find('[data-stat="team"]').text().trim();
      const pos = $row.find('[data-stat="position"]').text().trim() || 'Unknown';
      const minutes = parseNum($row.find('[data-stat="minutes"]').text()) ?? 0;

      const metrics: Record<string, number> = {};
      for (const stat of metricStats) {
        const val = parseNum($row.find(`[data-stat="${stat}"]`).text());
        if (val != null) metrics[stat] = val;
      }

      if (minutes > 0) {
        for (const key of ['goals', 'assists', 'xg', 'xa', 'progressive_passes', 'pressures']) {
          if (metrics[key] != null) {
            metrics[`${key}_per90`] = round((metrics[key] / minutes) * 90, 3);
          }
        }
      }

      players.push({
        externalId,
        playerName: name,
        teamName: team,
        position: pos.split(',')[0].trim(),
        minutes,
        metrics,
      });
    });

    return players;
  }
}

function round(n: number, d: number): number {
  const f = 10 ** d;
  return Math.round(n * f) / f;
}

function capitalize(s: string): string {
  return s.charAt(0).toUpperCase() + s.slice(1);
}
