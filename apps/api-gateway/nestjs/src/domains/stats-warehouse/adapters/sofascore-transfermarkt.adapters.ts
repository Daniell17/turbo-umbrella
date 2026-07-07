import { Injectable, Logger, OnModuleInit } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import * as cheerio from 'cheerio';
import {
  SOFASCORE_LEAGUES,
  TRANSFERMARKT_LEAGUES,
  type LeagueDefinition,
} from '../../../shared/config/leagues.config';
import type { ScraperAdapter, ScrapePayload, SyncResult } from '../scraper.adapter';
import { ScraperRegistry } from '../scraper.registry';
import {
  MatchSeasonStatsRepository,
  PlayerMarketValueRepository,
  type MarketValueRow,
  type MatchStatRow,
} from '../repositories/warehouse.repositories';
import { fetchHtml, parseNum, sleep, launchStealthBrowser } from '../../../common/scraper/scraper-http';

@Injectable()
export class SofaScoreAdapter implements ScraperAdapter, OnModuleInit {
  readonly source = 'sofascore';
  private readonly logger = new Logger(SofaScoreAdapter.name);

  constructor(
    private readonly config: ConfigService,
    private readonly registry: ScraperRegistry,
    private readonly matchStats: MatchSeasonStatsRepository,
  ) {}

  onModuleInit() {
    this.registry.register(this);
  }

  isEnabled() {
    return this.config.get<boolean>('sofascore.enabled') !== false;
  }

  supportedLeagues() {
    return SOFASCORE_LEAGUES;
  }

  async scrapeLeague(league: LeagueDefinition, season: number): Promise<ScrapePayload> {
    const tournamentId = league.sofascoreTournamentId;
    if (!tournamentId) {
      return { league, season, scrapedAt: new Date().toISOString(), source: this.source, matches: [] };
    }

    const browser = await launchStealthBrowser(true);

    const matches: MatchStatRow[] = [];
    try {
      const page = await browser.newPage();
      await page.setViewport({ width: 1366, height: 768 });

      type SofaEvent = {
        id: number;
        homeTeam?: { name?: string };
        awayTeam?: { name?: string };
        homeScore?: { current?: number };
        awayScore?: { current?: number };
        startTimestamp?: number;
      };

      let events: SofaEvent[] = [];
      page.on('response', async (response) => {
        const url = response.url();
        if (!url.includes('api.sofascore.com') || response.status() !== 200) return;
        if (!url.includes('/events')) return;
        try {
          const json = (await response.json()) as { events?: SofaEvent[] };
          if (json.events?.length) events = json.events;
        } catch {
          /* ignore */
        }
      });

      await page.goto(
        `https://www.sofascore.com/tournament/football/-/-/${tournamentId}`,
        { waitUntil: 'networkidle2', timeout: 60000 },
      );
      await sleep(3000);

      if (!events.length) {
        events = await page.evaluate(async (tid) => {
          const seasonsRes = await fetch(`https://api.sofascore.com/api/v1/unique-tournament/${tid}/seasons`);
          if (!seasonsRes.ok) return [] as SofaEvent[];
          const seasonsJson = (await seasonsRes.json()) as {
            seasons?: Array<{ id: number }>;
          };
          const seasonId = seasonsJson.seasons?.[0]?.id;
          if (!seasonId) return [] as SofaEvent[];
          const eventsRes = await fetch(
            `https://api.sofascore.com/api/v1/unique-tournament/${tid}/season/${seasonId}/events/last/0`,
          );
          if (!eventsRes.ok) return [] as SofaEvent[];
          const eventsJson = (await eventsRes.json()) as { events?: SofaEvent[] };
          return eventsJson.events ?? [];
        }, tournamentId);
      }

      for (const e of events.slice(0, 100)) {
        matches.push({
          externalId: `sf_${e.id}`,
          competition: league.name,
          season: String(season),
          homeTeam: e.homeTeam?.name ?? 'Home',
          awayTeam: e.awayTeam?.name ?? 'Away',
          homeGoals: e.homeScore?.current,
          awayGoals: e.awayScore?.current,
          playedAt: e.startTimestamp ? new Date(e.startTimestamp * 1000) : undefined,
          metrics: {},
          source: 'sofascore',
        });
      }
    } finally {
      await browser.close();
    }

    this.logger.log(`SofaScore ${league.key}: ${matches.length} matches`);
    return { league, season, scrapedAt: new Date().toISOString(), source: this.source, matches };
  }

  async syncToWarehouse(payload: ScrapePayload): Promise<SyncResult> {
    const rows = (payload.matches ?? []) as MatchStatRow[];
    const { synced } = await this.matchStats.upsertBatch(rows);
    return { synced, recordsRead: rows.length };
  }
}

@Injectable()
export class TransfermarktAdapter implements ScraperAdapter, OnModuleInit {
  readonly source = 'transfermarkt';
  private readonly logger = new Logger(TransfermarktAdapter.name);

  constructor(
    private readonly config: ConfigService,
    private readonly registry: ScraperRegistry,
    private readonly marketValues: PlayerMarketValueRepository,
  ) {}

  onModuleInit() {
    this.registry.register(this);
  }

  isEnabled() {
    return this.config.get<boolean>('transfermarkt.enabled') !== false;
  }

  supportedLeagues() {
    return TRANSFERMARKT_LEAGUES;
  }

  async scrapeLeague(league: LeagueDefinition, season: number): Promise<ScrapePayload> {
    if (!league.transfermarktLeagueId) {
      return { league, season, scrapedAt: new Date().toISOString(), source: this.source, marketValues: [] };
    }

    const url = `https://www.transfermarkt.com/premier-league/startseite/wettbewerb/${league.transfermarktLeagueId}`;
    const html = await fetchHtml(url, { timeoutMs: 45000 });
    const $ = cheerio.load(html);
    const marketValues: MarketValueRow[] = [];

    $('table.items tbody tr').each((_, row) => {
      const $row = $(row);
      const name = $row.find('.hauptlink a').first().text().trim();
      if (!name) return;
      const team = $row.find('img[title]').attr('title') || '';
      const valueText = $row.find('.rechts.hauptlink').text().trim();
      const href = $row.find('.hauptlink a').first().attr('href') || '';
      const idMatch = href.match(/spieler\/(\d+)/);
      marketValues.push({
        externalId: idMatch ? idMatch[1] : `tm_${name.replace(/\s+/g, '_')}`,
        playerName: name,
        teamName: team || undefined,
        league: league.name,
        marketValueEur: parseMarketValue(valueText),
        source: 'transfermarkt',
      });
    });

    this.logger.log(`Transfermarkt ${league.key}: ${marketValues.length} players`);
    return { league, season, scrapedAt: new Date().toISOString(), source: this.source, marketValues };
  }

  async syncToWarehouse(payload: ScrapePayload): Promise<SyncResult> {
    const rows = (payload.marketValues ?? []) as MarketValueRow[];
    const { synced } = await this.marketValues.upsertBatch(rows);
    return { synced, recordsRead: rows.length };
  }
}

function parseMarketValue(text: string): number | undefined {
  if (!text) return undefined;
  const cleaned = text.replace(/€/g, '').trim();
  if (cleaned.endsWith('m')) return Math.round(parseFloat(cleaned) * 1_000_000);
  if (cleaned.endsWith('k')) return Math.round(parseFloat(cleaned) * 1_000);
  const n = Number(cleaned.replace(/,/g, ''));
  return Number.isFinite(n) ? n : undefined;
}
