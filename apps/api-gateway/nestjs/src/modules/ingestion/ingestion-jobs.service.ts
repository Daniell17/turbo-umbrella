import {
  Injectable,
  Logger,
  ServiceUnavailableException,
} from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { QStashService } from '../qstash/qstash.service';
import { UnderstatService } from '../understat/understat.service';
import {
  IngestionOrchestratorService,
  type IngestionSource,
} from './ingestion-orchestrator.service';

export type IngestionJobRunDto = {
  type: 'sync-source' | 'sync-all';
  source?: IngestionSource;
  season?: number;
  /** Understat league slug (e.g. EPL) — sync one league instead of all top-5 */
  slug?: string;
};

@Injectable()
export class IngestionJobsService {
  private readonly logger = new Logger(IngestionJobsService.name);

  constructor(
    private readonly qstash: QStashService,
    private readonly orchestrator: IngestionOrchestratorService,
    private readonly understat: UnderstatService,
    private readonly configService: ConfigService,
  ) {}

  private assertQStashReady() {
    if (!this.qstash.isEnabled()) {
      throw new ServiceUnavailableException(
        'QStash is not configured — set QSTASH_TOKEN and QSTASH_CALLBACK_BASE_URL',
      );
    }
  }

  async enqueueSync(source: IngestionSource = 'all', season?: number) {
    this.assertQStashReady();
    const seasonYear = this.orchestrator.getSeasonYear(season);

    const result = await this.qstash.publishJson(
      '/stats/jobs/run',
      { type: 'sync-source', source, season: seasonYear },
      { deduplicationId: `ingestion-${source}-${seasonYear}` },
    );

    return {
      queued: true,
      messageId: result.messageId,
      source,
      season: seasonYear,
    };
  }

  async enqueueAllStaggered(season?: number) {
    this.assertQStashReady();
    const seasonYear = this.orchestrator.getSeasonYear(season);
    const stagger =
      this.configService.get<number>('ingestion.sourceStaggerSeconds') ?? 300;

    const sources: IngestionSource[] = [
      'understat',
      'fbref',
      'football-data',
      'sofascore',
      'transfermarkt',
    ];
    const jobs: Array<{ source: IngestionSource; messageId: string; delaySeconds: number }> = [];

    for (let i = 0; i < sources.length; i++) {
      const source = sources[i];
      const delay = i * stagger;
      const result = await this.qstash.publishJson(
        '/stats/jobs/run',
        { type: 'sync-source', source, season: seasonYear },
        {
          delay,
          deduplicationId: `ingestion-${source}-${seasonYear}`,
        },
      );
      jobs.push({ source, messageId: result.messageId, delaySeconds: delay });
    }

    return { queued: true, season: seasonYear, staggerSeconds: stagger, jobs };
  }

  async runJob(payload: IngestionJobRunDto) {
    this.logger.log(
      `Running ingestion job: ${payload.type} ${payload.source ?? 'all'} ${payload.slug ?? ''}`,
    );

    if (payload.type === 'sync-source') {
      const source = payload.source ?? 'all';
      if (source === 'understat' && payload.slug) {
        return this.understat.syncLeague(payload.slug, payload.season);
      }
      return this.orchestrator.syncSource(source, payload.season);
    }

    return this.orchestrator.syncSource('all', payload.season);
  }

  async upsertSchedule(cron?: string) {
    this.assertQStashReady();
    const scheduleCron =
      cron ?? this.configService.get<string>('ingestion.defaultCron') ?? '0 4 * * *';

    const schedule = await this.qstash.upsertSchedule(
      '/stats/jobs/run',
      scheduleCron,
      { type: 'sync-all', source: 'all' },
    );

    return { ok: true, scheduleId: schedule.scheduleId, cron: scheduleCron };
  }
}
