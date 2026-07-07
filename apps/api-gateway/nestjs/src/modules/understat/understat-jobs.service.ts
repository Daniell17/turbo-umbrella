import {
  BadRequestException,
  Injectable,
  ServiceUnavailableException,
} from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { QStashService } from '../qstash/qstash.service';
import { TOP_5_LEAGUES } from './top-leagues.config';
import { UnderstatScraperService } from './understat-scraper.service';

const STATS_JOBS_RUN_PATH = '/stats/jobs/run';

@Injectable()
export class UnderstatJobsService {
  constructor(
    private readonly qstash: QStashService,
    private readonly scraper: UnderstatScraperService,
    private readonly configService: ConfigService,
  ) {}

  private assertQStashReady() {
    if (!this.qstash.isEnabled()) {
      throw new ServiceUnavailableException(
        'QStash is not configured — set QSTASH_TOKEN and QSTASH_CALLBACK_BASE_URL',
      );
    }
  }

  isQStashEnabled() {
    return this.qstash.isEnabled();
  }

  getCallbackBaseUrl() {
    return this.qstash.resolveCallbackBaseUrl();
  }

  listSchedules() {
    this.assertQStashReady();
    return this.qstash.listSchedules();
  }

  async enqueueLeague(slug: string, season?: number) {
    this.assertQStashReady();
    this.scraper.resolveLeague(slug);
    const seasonYear = this.scraper.getSeasonYear(season);

    const result = await this.qstash.publishJson(
      STATS_JOBS_RUN_PATH,
      { type: 'sync-source', source: 'understat', slug, season: seasonYear },
      { deduplicationId: `understat-sync-${slug}-${seasonYear}` },
    );

    return {
      queued: true,
      messageId: result.messageId,
      type: 'sync-league',
      slug,
      season: seasonYear,
    };
  }

  async enqueueAll(season?: number, staggerSeconds?: number) {
    this.assertQStashReady();
    const seasonYear = this.scraper.getSeasonYear(season);
    const stagger =
      staggerSeconds ??
      this.configService.get<number>('qstash.leagueStaggerSeconds') ??
      120;

    const jobs: Array<{
      slug: string;
      messageId: string;
      delaySeconds: number;
    }> = [];

    for (let i = 0; i < TOP_5_LEAGUES.length; i++) {
      const league = TOP_5_LEAGUES[i];
      const delay = i * stagger;
      const result = await this.qstash.publishJson(
        STATS_JOBS_RUN_PATH,
        {
          type: 'sync-source',
          source: 'understat',
          slug: league.understatSlug,
          season: seasonYear,
        },
        {
          delay,
          deduplicationId: `understat-sync-${league.understatSlug}-${seasonYear}`,
        },
      );
      jobs.push({
        slug: league.understatSlug,
        messageId: result.messageId,
        delaySeconds: delay,
      });
    }

    return {
      queued: true,
      type: 'sync-all-staggered',
      season: seasonYear,
      staggerSeconds: stagger,
      jobs,
    };
  }

  async enqueueSyncAllSingleMessage(season?: number) {
    this.assertQStashReady();
    const seasonYear = this.scraper.getSeasonYear(season);
    const result = await this.qstash.publishJson(
      STATS_JOBS_RUN_PATH,
      { type: 'sync-source', source: 'understat', season: seasonYear },
      { deduplicationId: `understat-sync-all-${seasonYear}` },
    );

    return {
      queued: true,
      messageId: result.messageId,
      type: 'sync-all',
      season: seasonYear,
    };
  }

  async upsertSchedule(
    cron: string,
    type: 'sync-all' | 'sync-league' = 'sync-all',
    slug?: string,
    season?: number,
  ) {
    this.assertQStashReady();
    const seasonYear = season != null ? this.scraper.getSeasonYear(season) : undefined;

    const body: Record<string, unknown> = {
      type: 'sync-source',
      source: 'understat',
    };
    if (type === 'sync-league') {
      if (!slug) {
        throw new BadRequestException('sync-league schedule requires slug');
      }
      body.slug = slug;
    }
    if (seasonYear != null) {
      body.season = seasonYear;
    }

    const schedule = await this.qstash.upsertSchedule(STATS_JOBS_RUN_PATH, cron, body);
    return {
      ok: true,
      scheduleId: schedule.scheduleId,
      cron,
      body,
    };
  }
}
