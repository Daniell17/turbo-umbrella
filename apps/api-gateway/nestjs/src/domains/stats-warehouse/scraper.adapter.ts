import type { LeagueDefinition } from '../../shared/config/leagues.config';

export type ScrapePayload = {
  league: LeagueDefinition;
  season: number;
  scrapedAt: string;
  source: string;
  players?: unknown[];
  teams?: unknown[];
  matches?: unknown[];
  marketValues?: unknown[];
};

export type SyncResult = {
  synced: number;
  recordsRead?: number;
};

export interface ScraperAdapter {
  readonly source: string;
  isEnabled(): boolean;
  supportedLeagues(): LeagueDefinition[];
  scrapeLeague(league: LeagueDefinition, season: number): Promise<ScrapePayload>;
  syncToWarehouse(payload: ScrapePayload): Promise<SyncResult>;
}
