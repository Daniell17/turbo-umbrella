import { Injectable, Logger } from '@nestjs/common';
import { PrismaService } from '../../common/prisma/prisma.service';

@Injectable()
export class ScraperRunService {
  private readonly logger = new Logger(ScraperRunService.name);

  constructor(private readonly prisma: PrismaService) {}

  async startRun(params: {
    source: string;
    jobType: string;
    season?: string;
    league?: string;
  }) {
    return this.prisma.scraperRun.create({
      data: {
        source: params.source,
        jobType: params.jobType,
        season: params.season,
        league: params.league,
        status: 'running',
      },
    });
  }

  async finishRun(
    id: string,
    result: {
      status: 'success' | 'partial' | 'failed';
      recordsRead?: number;
      recordsSynced?: number;
      errors?: unknown[];
    },
  ) {
    return this.prisma.scraperRun.update({
      where: { id },
      data: {
        status: result.status,
        recordsRead: result.recordsRead,
        recordsSynced: result.recordsSynced,
        errors: result.errors?.length ? (result.errors as object) : undefined,
        finishedAt: new Date(),
      },
    });
  }

  async listRecent(limit = 20) {
    return this.prisma.scraperRun.findMany({
      orderBy: { startedAt: 'desc' },
      take: limit,
    });
  }

  async listRunning() {
    return this.prisma.scraperRun.findMany({
      where: { status: 'running' },
      orderBy: { startedAt: 'desc' },
    });
  }

  async getPerSourceHealth(sources: string[]) {
    const recentRuns = await this.prisma.scraperRun.findMany({
      where: { source: { in: sources } },
      orderBy: { startedAt: 'desc' },
      take: Math.max(sources.length * 5, 25),
    });

    const running = await this.listRunning();
    const runningSources = new Set(running.map((run) => run.source));

    return Object.fromEntries(
      sources.map((source) => {
        const sourceRuns = recentRuns.filter((run) => run.source === source);
        const lastSuccess = sourceRuns.find((run) => run.status === 'success' || run.status === 'partial') ?? null;
        const lastFailure = sourceRuns.find((run) => run.status === 'failed') ?? null;

        const errorSnippet = this.extractErrorSnippet(lastFailure?.errors);

        let health: 'healthy' | 'degraded' | 'failed' | 'unknown' = 'unknown';
        if (runningSources.has(source)) {
          health = 'degraded';
        } else if (lastSuccess && (!lastFailure || lastSuccess.startedAt >= lastFailure.startedAt)) {
          health = 'healthy';
        } else if (lastFailure) {
          health = 'failed';
        }

        return [
          source,
          {
            health,
            running: runningSources.has(source),
            lastSuccess: lastSuccess
              ? {
                  id: lastSuccess.id,
                  status: lastSuccess.status,
                  startedAt: lastSuccess.startedAt.toISOString(),
                  finishedAt: lastSuccess.finishedAt?.toISOString() ?? null,
                  recordsSynced: lastSuccess.recordsSynced,
                }
              : null,
            lastFailure: lastFailure
              ? {
                  id: lastFailure.id,
                  status: lastFailure.status,
                  startedAt: lastFailure.startedAt.toISOString(),
                  finishedAt: lastFailure.finishedAt?.toISOString() ?? null,
                  errorSnippet,
                }
              : null,
          },
        ];
      }),
    );
  }

  private extractErrorSnippet(errors: unknown): string | null {
    if (!errors) {
      return null;
    }

    if (typeof errors === 'string') {
      return errors.slice(0, 200);
    }

    if (Array.isArray(errors)) {
      const first = errors[0];
      if (typeof first === 'string') {
        return first.slice(0, 200);
      }
      if (first && typeof first === 'object') {
        const message = (first as { message?: string }).message;
        if (message) {
          return message.slice(0, 200);
        }
      }
      return JSON.stringify(first).slice(0, 200);
    }

    if (typeof errors === 'object') {
      const message = (errors as { message?: string }).message;
      if (message) {
        return message.slice(0, 200);
      }
      return JSON.stringify(errors).slice(0, 200);
    }

    return String(errors).slice(0, 200);
  }
}
