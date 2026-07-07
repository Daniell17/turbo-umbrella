import { Injectable, Logger, OnModuleInit } from '@nestjs/common';
import type { LeagueDefinition } from '../../shared/config/leagues.config';
import type { ScraperAdapter, ScrapePayload, SyncResult } from './scraper.adapter';

@Injectable()
export class ScraperRegistry implements OnModuleInit {
  private readonly logger = new Logger(ScraperRegistry.name);
  private readonly adapters = new Map<string, ScraperAdapter>();

  onModuleInit() {
    this.logger.log(`Scraper registry ready (${this.adapters.size} adapters)`);
  }

  register(adapter: ScraperAdapter) {
    this.adapters.set(adapter.source, adapter);
    this.logger.log(`Registered scraper adapter: ${adapter.source}`);
  }

  get(source: string): ScraperAdapter | undefined {
    return this.adapters.get(source);
  }

  listEnabled(): ScraperAdapter[] {
    return [...this.adapters.values()].filter((a) => a.isEnabled());
  }

  listSources() {
    return this.listEnabled().map((a) => ({
      key: a.source,
      leagues: a.supportedLeagues().map((l) => l.key),
    }));
  }

  async scrapeLeague(source: string, league: LeagueDefinition, season: number): Promise<ScrapePayload> {
    const adapter = this.get(source);
    if (!adapter) throw new Error(`Unknown scraper source: ${source}`);
    return adapter.scrapeLeague(league, season);
  }

  async syncPayload(payload: ScrapePayload): Promise<SyncResult> {
    const adapter = this.get(payload.source);
    if (!adapter) throw new Error(`Unknown scraper source: ${payload.source}`);
    return adapter.syncToWarehouse(payload);
  }
}
