import { Injectable, Logger, OnModuleInit } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { QStashService } from './qstash.service';

@Injectable()
export class QStashBootstrapService implements OnModuleInit {
  private readonly logger = new Logger(QStashBootstrapService.name);

  constructor(
    private readonly qstash: QStashService,
    private readonly configService: ConfigService,
  ) {}

  async onModuleInit() {
    if (!this.qstash.isEnabled()) {
      this.logger.debug('QStash disabled or QSTASH_TOKEN missing — skipping bootstrap');
      return;
    }

    try {
      const keys = await this.qstash.ensureSigningKeys();
      if (keys) {
        this.logger.log('QStash signing keys ready');
      }
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error);
      this.logger.warn(`QStash signing key bootstrap failed: ${message}`);
    }

    if (this.configService.get<boolean>('qstash.scheduleOnBoot') === false) {
      return;
    }

    const callbackBase = this.qstash.resolveCallbackBaseUrl();
    if (!callbackBase || this.isLocalUrl(callbackBase)) {
      this.logger.log(
        'QStash schedule skipped — set PUBLIC_API_URL to a reachable HTTPS URL to enable remote job callbacks',
      );
      return;
    }

    const cron =
      this.configService.get<string>('ingestion.defaultCron') ??
      this.configService.get<string>('qstash.defaultCron');
    if (!cron) {
      return;
    }

    try {
      const schedule = await this.qstash.upsertSchedule('/stats/jobs/run', cron, {
        type: 'sync-all',
        source: 'all',
      });
      this.logger.log(
        `Ingestion QStash schedule active: ${schedule.scheduleId} (${cron}) → ${callbackBase}/stats/jobs/run`,
      );
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error);
      this.logger.warn(`QStash schedule bootstrap failed: ${message}`);
    }
  }

  private isLocalUrl(url: string) {
    return /localhost|127\.0\.0\.1|0\.0\.0\.0/i.test(url);
  }
}
