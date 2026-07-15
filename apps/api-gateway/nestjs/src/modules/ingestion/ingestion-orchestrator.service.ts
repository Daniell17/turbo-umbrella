import { Injectable, Logger } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { UnderstatService } from '../understat/understat.service';
import { FbrefScraperService } from '../fbref/fbref-scraper.service';
import { FootballDataIngestionService } from './football-data-ingestion.service';
import { ScraperRunService } from './scraper-run.service';
import { ScraperRegistry } from '../../domains/stats-warehouse/scraper.registry';
import {
  ALL_INGESTION_LEAGUES,
  currentFootballSeasonStartYear,
} from '../../shared/config/leagues.config';
import { sleep } from '../../common/scraper/scraper-http';

export type IngestionSource =
  | 'understat'
  | 'fbref'
  | 'football-data'
  | 'sofascore'
  | 'transfermarkt'
  | 'all';

type SourceProgress = {
  status: 'pending' | 'running' | 'completed' | 'failed' | 'partial';
  recordsRead?: number;
  recordsSynced?: number;
  startedAt?: string;
  finishedAt?: string;
  error?: string;
};

@Injectable()
export class IngestionOrchestratorService {
  private readonly logger = new Logger(IngestionOrchestratorService.name);
  private activeSync: {
    runId: string;
    source: IngestionSource;
    season: number;
    startedAt: Date;
    sources: Record<string, SourceProgress>;
  } | null = null;

  constructor(
    private readonly configService: ConfigService,
    private readonly understat: UnderstatService,
    private readonly fbref: FbrefScraperService,
    private readonly footballData: FootballDataIngestionService,
    private readonly scraperRuns: ScraperRunService,
    private readonly registry: ScraperRegistry,
  ) {}

  isEnabled(): boolean {
    return this.configService.get<boolean>('ingestion.enabled') !== false;
  }

  getSeasonYear(override?: number): number {
    if (override != null && Number.isFinite(override)) return override;
    return currentFootballSeasonStartYear();
  }

  listSources() {
    const registered = this.registry.listEnabled();
    return {
      sources: registered.map((a) => ({
        key: a.source,
        leagues: a.supportedLeagues().map((l) => l.key),
      })),
      legacy: [
        {
          key: 'understat',
          leagues: ALL_INGESTION_LEAGUES.filter((l) => l.understatSlug).map((l) => l.key),
        },
        {
          key: 'fbref',
          leagues: ALL_INGESTION_LEAGUES.filter((l) => l.fbrefCompId > 0).map((l) => l.key),
        },
        {
          key: 'football-data',
          leagues: ALL_INGESTION_LEAGUES.map((l) => l.key),
        },
      ],
      totalLeagues: ALL_INGESTION_LEAGUES.length,
    };
  }

  private async syncAdapterSource(source: string, seasonYear: number) {
    const adapter = this.registry.get(source);
    if (!adapter?.isEnabled()) return { synced: 0, recordsRead: 0, errors: [] as unknown[] };

    const errors: unknown[] = [];
    let synced = 0;
    let recordsRead = 0;

    for (const league of adapter.supportedLeagues()) {
      try {
        const payload = await adapter.scrapeLeague(league, seasonYear);
        const result = await adapter.syncToWarehouse(payload);
        synced += result.synced;
        recordsRead += result.recordsRead ?? 0;

        if (source === 'sofascore' && result.synced === 0 && league.footballDataCode) {
          this.logger.warn(`SofaScore returned no matches for ${league.key}, falling back to Football-Data`);
          const fdMatches = await this.footballData.syncLeagueMatches(league, seasonYear);
          synced += fdMatches.synced;
          recordsRead += fdMatches.matches;
        }
      } catch (error) {
        const message = error instanceof Error ? error.message : String(error);
        errors.push({ league: league.key, message });
      }
      await sleep(2000);
    }

    return { synced, recordsRead, errors };
  }

  private initSourceProgress(sourceKeys: string[]) {
    const sources: Record<string, SourceProgress> = {};
    for (const key of sourceKeys) {
      sources[key] = { status: 'pending' };
    }
    return sources;
  }

  private markSourceRunning(key: string) {
    if (!this.activeSync) return;
    this.activeSync.sources[key] = {
      ...this.activeSync.sources[key],
      status: 'running',
      startedAt: new Date().toISOString(),
    };
  }

  private markSourceFinished(
    key: string,
    result: {
      status: 'completed' | 'failed' | 'partial';
      recordsRead?: number;
      recordsSynced?: number;
      error?: string;
    },
  ) {
    if (!this.activeSync) return;
    this.activeSync.sources[key] = {
      status: result.status,
      recordsRead: result.recordsRead,
      recordsSynced: result.recordsSynced,
      startedAt: this.activeSync.sources[key]?.startedAt,
      finishedAt: new Date().toISOString(),
      error: result.error,
    };
  }

  private resolveSourcesForSync(source: IngestionSource): string[] {
    if (source !== 'all') return [source];
    return ['understat', 'fbref', 'football-data', 'sofascore', 'transfermarkt'];
  }

  async syncSource(source: IngestionSource, season?: number) {
    if (!this.isEnabled()) {
      throw new Error('Ingestion is disabled (INGESTION_ENABLED=false)');
    }

    const seasonYear = this.getSeasonYear(season);
    const run = await this.scraperRuns.startRun({
      source,
      jobType: 'sync-source',
      season: String(seasonYear),
    });

    const sourceKeys = this.resolveSourcesForSync(source);
    this.activeSync = {
      runId: run.id,
      source,
      season: seasonYear,
      startedAt: new Date(),
      sources: this.initSourceProgress(sourceKeys),
    };

    try {
      let result: Record<string, unknown> = {};
      let recordsRead = 0;
      let recordsSynced = 0;
      const errors: unknown[] = [];

      const runLegacy = async (key: string, fn: () => Promise<unknown>) => {
        if (source === key || source === 'all') {
          this.markSourceRunning(key);
          const data = await fn();
          result[key] = data;
          return data;
        }
        return null;
      };

      const us = await runLegacy('understat', () => this.understat.syncAll(seasonYear));
      if (us && typeof us === 'object' && us !== null && 'recordsRead' in us) {
        recordsRead += Number((us as { recordsRead?: number }).recordsRead ?? 0);
        recordsSynced += Number((us as { recordsSynced?: number }).recordsSynced ?? 0);
        const usErrors = (us as { errors?: unknown[] }).errors;
        if (usErrors?.length) errors.push(...usErrors);
        this.markSourceFinished('understat', {
          status: usErrors?.length ? 'partial' : 'completed',
          recordsRead: Number((us as { recordsRead?: number }).recordsRead ?? 0),
          recordsSynced: Number((us as { recordsSynced?: number }).recordsSynced ?? 0),
        });
      } else if (source === 'understat' || source === 'all') {
        this.markSourceFinished('understat', { status: 'completed' });
      }

      const fb = await runLegacy('fbref', () => this.fbref.syncAllLeagues(seasonYear));
      if (fb && typeof fb === 'object' && fb !== null) {
        const fbData = fb as { leagues?: Array<{ players: unknown[] }>; totalSynced?: number; errors?: unknown[] };
        const fbRead = (fbData.leagues ?? []).reduce((s, l) => s + l.players.length, 0);
        const fbSynced = fbData.totalSynced ?? 0;
        recordsRead += fbRead;
        recordsSynced += fbSynced;
        if (fbData.errors?.length) errors.push(...fbData.errors);
        this.markSourceFinished('fbref', {
          status: fbData.errors?.length ? 'partial' : 'completed',
          recordsRead: fbRead,
          recordsSynced: fbSynced,
        });
      } else if (source === 'fbref' || source === 'all') {
        this.markSourceFinished('fbref', { status: 'completed' });
      }

      const fd = await runLegacy('football-data', () => this.footballData.syncAllScorers(seasonYear));
      if (fd && typeof fd === 'object' && fd !== null && 'results' in fd) {
        const fdData = fd as { results: Array<{ scorers?: { synced?: number }; standings?: { synced?: number }; matches?: { synced?: number } }> };
        let fdSynced = 0;
        for (const r of fdData.results) {
          fdSynced += (r.scorers?.synced ?? 0) + (r.standings?.synced ?? 0) + (r.matches?.synced ?? 0);
        }
        recordsSynced += fdSynced;
        this.markSourceFinished('football-data', {
          status: 'completed',
          recordsSynced: fdSynced,
        });
      } else if (source === 'football-data' || source === 'all') {
        this.markSourceFinished('football-data', { status: 'completed' });
      }

      for (const adapterSource of ['sofascore', 'transfermarkt'] as const) {
        if (source === adapterSource || source === 'all') {
          this.markSourceRunning(adapterSource);
          const adapterResult = await this.syncAdapterSource(adapterSource, seasonYear);
          result[adapterSource] = adapterResult;
          recordsSynced += adapterResult.synced;
          recordsRead += adapterResult.recordsRead;
          if (adapterResult.errors.length) errors.push(...adapterResult.errors);
          this.markSourceFinished(adapterSource, {
            status: adapterResult.errors.length ? 'partial' : 'completed',
            recordsRead: adapterResult.recordsRead,
            recordsSynced: adapterResult.synced,
            error:
              adapterResult.errors.length > 0
                ? String((adapterResult.errors[0] as { message?: string })?.message ?? 'sync errors')
                : undefined,
          });
        }
      }

      const status = errors.length === 0 ? 'success' : 'partial';
      await this.scraperRuns.finishRun(run.id, { status, recordsRead, recordsSynced, errors });

      return {
        ok: errors.length === 0,
        source,
        season: seasonYear,
        runId: run.id,
        recordsRead,
        recordsSynced,
        errors,
        result,
        sourceProgress: this.activeSync?.sources ?? {},
      };
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error);
      for (const key of sourceKeys) {
        if (this.activeSync?.sources[key]?.status === 'running') {
          this.markSourceFinished(key, { status: 'failed', error: message });
        }
      }
      await this.scraperRuns.finishRun(run.id, { status: 'failed', errors: [{ message }] });
      throw error;
    } finally {
      this.activeSync = null;
    }
  }

  async getSyncStatus() {
    const [runningFromDb, recentRuns] = await Promise.all([
      this.scraperRuns.listRunning(),
      this.scraperRuns.listRecent(20),
    ]);

    const sources: Record<string, SourceProgress> = {};

    if (this.activeSync) {
      Object.assign(sources, this.activeSync.sources);
    }

    for (const run of recentRuns) {
      if (sources[run.source]?.status === 'running') continue;
      sources[run.source] = {
        status: (run.status as SourceProgress['status']) ?? 'completed',
        recordsRead: run.recordsRead ?? undefined,
        recordsSynced: run.recordsSynced ?? undefined,
        startedAt: run.startedAt.toISOString(),
        finishedAt: run.finishedAt?.toISOString(),
      };
    }

    const syncRunning = this.activeSync !== null || runningFromDb.length > 0;

    return {
      syncRunning,
      enabled: this.isEnabled(),
      activeRun: this.activeSync
        ? {
            runId: this.activeSync.runId,
            source: this.activeSync.source,
            season: this.activeSync.season,
            startedAt: this.activeSync.startedAt.toISOString(),
            sources: this.activeSync.sources,
          }
        : runningFromDb[0]
          ? {
              runId: runningFromDb[0].id,
              source: runningFromDb[0].source,
              season: runningFromDb[0].season,
              startedAt: runningFromDb[0].startedAt.toISOString(),
              status: runningFromDb[0].status,
            }
          : null,
      sources,
      recentRuns: recentRuns.slice(0, 10),
    };
  }

  async getStatus() {
    const footballDataApiKey = Boolean(
      this.configService.get<string>('footballData.apiKey')?.trim(),
    );
    const qstashToken = Boolean(this.configService.get<string>('qstash.token')?.trim());
    const callbackBase = this.configService.get<string>('qstash.callbackBaseUrl') || '';
    const callbackUrlReachable =
      Boolean(callbackBase) && !/localhost|127\.0\.0\.1|0\.0\.0\.0/i.test(callbackBase);
    const scheduleOnBoot = this.configService.get<boolean>('qstash.scheduleOnBoot') !== false;
    const defaultCron =
      this.configService.get<string>('ingestion.defaultCron') ||
      this.configService.get<string>('qstash.defaultCron') ||
      '0 4 * * *';

    return {
      enabled: this.isEnabled(),
      sources: this.listSources(),
      recentRuns: await this.scraperRuns.listRecent(10),
      ingestReadiness: {
        footballDataApiKey,
        qstashToken,
        callbackUrlReachable,
        callbackBaseUrl: callbackBase || null,
        scheduleOnBoot,
        defaultCron,
        readyForDailyRemote: footballDataApiKey && qstashToken && callbackUrlReachable,
        localHint: !footballDataApiKey
          ? 'Set FOOTBALL_DATA_API_KEY in Nest .env, restart, then Sync football-data.'
          : !callbackUrlReachable
            ? 'QStash daily cron needs PUBLIC_API_URL (public HTTPS). Locally use Sync now → football-data.'
            : null,
      },
    };
  }
}
