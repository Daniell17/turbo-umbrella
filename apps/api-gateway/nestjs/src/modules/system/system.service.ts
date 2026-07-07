import { Injectable } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { PrismaService } from '../../common/prisma/prisma.service';
import { PythonClientService } from '../../shared/integrations/python-client/python-client.service';
import { StatsQueryService } from '../../domains/stats-warehouse/stats-query.service';
import { ScraperRunService } from '../ingestion/scraper-run.service';

const GATEWAY_VERSION = '1.0.0';
const ML_CORE_VERSION = '1.0.0';
const KNOWN_SCRAPER_SOURCES = [
  'understat',
  'fbref',
  'football-data',
  'sofascore',
  'transfermarkt',
];

@Injectable()
export class SystemService {
  constructor(
    private readonly prisma: PrismaService,
    private readonly python: PythonClientService,
    private readonly statsQuery: StatsQueryService,
    private readonly scraperRuns: ScraperRunService,
    private readonly configService: ConfigService,
  ) {}

  async getStatus() {
    let database: 'connected' | 'disconnected' = 'disconnected';
    try {
      await this.prisma.$queryRaw`SELECT 1`;
      database = 'connected';
    } catch {
      database = 'disconnected';
    }

    const ml = await this.python.checkHealth();

    const modulesAvailable = ml.modules_available ?? {
      analysis: ml.analysis_modules_available ?? false,
    };
    const degradedMode =
      ml.degraded_mode ?? !(ml.analysis_modules_available ?? false);

    const [warehouse, recentRuns, perSource] = await Promise.all([
      this.statsQuery.getWarehouseCounts(),
      this.scraperRuns.listRecent(5),
      this.scraperRuns.getPerSourceHealth(KNOWN_SCRAPER_SOURCES),
    ]);

    const lastScraperRun = recentRuns[0] ?? null;
    const scraperBySource = recentRuns.reduce<
      Record<string, { status: string; finishedAt: string | null; startedAt: string }>
    >((acc, run) => {
      if (!acc[run.source]) {
        acc[run.source] = {
          status: run.status,
          startedAt: run.startedAt.toISOString(),
          finishedAt: run.finishedAt?.toISOString() ?? null,
        };
      }
      return acc;
    }, {});

    return {
      status: database === 'connected' && ml.status === 'healthy' ? 'ok' : 'degraded',
      timestamp: new Date().toISOString(),
      database,
      ml_core: {
        status: ml.status ?? 'unavailable',
        reachable: ml.reachable,
        latency_ms: ml.latencyMs,
        timeout_ms: this.python.getTimeout(),
        analysis_timeout_ms: this.python.getAnalysisTimeout(),
        version: ml.version ?? ML_CORE_VERSION,
        url: this.python.getBaseUrl(),
      },
      gateway: {
        version: GATEWAY_VERSION,
      },
      rate_limits: {
        global: {
          ttl_ms: this.configService.get<number>('rateLimit.ttlMs'),
          max_requests: this.configService.get<number>('rateLimit.max'),
        },
        api_key: {
          max_requests: this.configService.get<number>('rateLimit.apiKeyMax'),
          window_ms: this.configService.get<number>('rateLimit.apiKeyWindowMs'),
        },
        env_keys: [
          'RATE_LIMIT_TTL_MS',
          'RATE_LIMIT_MAX',
          'RATE_LIMIT_API_KEY_MAX',
          'RATE_LIMIT_API_KEY_WINDOW_MS',
        ],
      },
      degraded_mode: degradedMode,
      modules_available: modulesAvailable,
      warehouse,
      scrapers: {
        lastRun: lastScraperRun
          ? {
              id: lastScraperRun.id,
              source: lastScraperRun.source,
              jobType: lastScraperRun.jobType,
              status: lastScraperRun.status,
              startedAt: lastScraperRun.startedAt.toISOString(),
              finishedAt: lastScraperRun.finishedAt?.toISOString() ?? null,
              recordsSynced: lastScraperRun.recordsSynced,
            }
          : null,
        bySource: scraperBySource,
        perSource,
        recent: recentRuns.map((run) => ({
          id: run.id,
          source: run.source,
          jobType: run.jobType,
          status: run.status,
          startedAt: run.startedAt.toISOString(),
          finishedAt: run.finishedAt?.toISOString() ?? null,
        })),
      },
    };
  }

  async getDeepStatus() {
    const [databaseResult, ml, warehousePlayers] = await Promise.all([
      this.prisma.$queryRaw`SELECT 1`
        .then(() => 'connected' as const)
        .catch(() => 'disconnected' as const),
      this.python.checkHealth(),
      this.prisma.playerSeasonStats.count({ where: { position: { not: 'TEAM' } } }),
    ]);

    const healthy = databaseResult === 'connected' && ml.status === 'healthy';

    return {
      status: healthy ? 'ok' : 'degraded',
      timestamp: new Date().toISOString(),
      database: databaseResult,
      ml_core: {
        status: ml.status ?? 'unavailable',
        reachable: ml.reachable,
        latency_ms: ml.latencyMs,
        version: ml.version ?? ML_CORE_VERSION,
      },
      warehouse: {
        players: warehousePlayers,
      },
    };
  }
}
