import {
  Body,
  Controller,
  Get,
  HttpCode,
  HttpStatus,
  Param,
  Post,
  UseGuards,
} from '@nestjs/common';
import { ApiOperation, ApiParam, ApiTags } from '@nestjs/swagger';
import { QStashSignatureGuard } from '../qstash/qstash-signature.guard';
import {
  EnqueueAllJobsDto,
  EnqueueLeagueJobDto,
  ScheduleUnderstatJobsDto,
  UnderstatJobRunDto,
} from './dto/understat-job.dto';
import { UnderstatJobsService } from './understat-jobs.service';

@ApiTags('Understat xG Jobs (QStash)')
@Controller('understat/jobs')
export class UnderstatJobsController {
  constructor(private readonly jobsService: UnderstatJobsService) {}

  @Get('status')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ summary: 'QStash configuration status (no secrets)' })
  async status() {
    const callbackBase = this.jobsService.getCallbackBaseUrl();
    let schedules: unknown[] = [];
    try {
      schedules = await this.jobsService.listSchedules();
    } catch {
      /* token may be invalid */
    }
    return {
      qstashEnabled: this.jobsService.isQStashEnabled(),
      callbackBaseUrl: callbackBase ?? null,
      schedules: schedules.map((s: { scheduleId?: string; cron?: string; destination?: string }) => ({
        scheduleId: s.scheduleId,
        cron: s.cron,
        destination: s.destination,
      })),
    };
  }

  @Post('enqueue/league/:slug')
  @HttpCode(HttpStatus.ACCEPTED)
  @ApiOperation({
    summary: 'Queue a single-league Understat scrape via QStash (non-blocking)',
  })
  @ApiParam({ name: 'slug', example: 'EPL' })
  enqueueLeague(@Param('slug') slug: string, @Body() dto: EnqueueLeagueJobDto) {
    return this.jobsService.enqueueLeague(slug, dto.season);
  }

  @Post('enqueue/all')
  @HttpCode(HttpStatus.ACCEPTED)
  @ApiOperation({
    summary:
      'Queue all top-5 league scrapes via QStash with staggered delays (recommended)',
  })
  enqueueAll(@Body() dto: EnqueueAllJobsDto) {
    return this.jobsService.enqueueAll(dto.season, dto.staggerSeconds);
  }

  @Post('enqueue/sync-all')
  @HttpCode(HttpStatus.ACCEPTED)
  @ApiOperation({
    summary: 'Queue one QStash job that runs sync-all in-process (heavy)',
  })
  enqueueSyncAll(@Body() dto: EnqueueLeagueJobDto) {
    return this.jobsService.enqueueSyncAllSingleMessage(dto.season);
  }

  @Post('schedule')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({
    summary: 'Create or replace a QStash cron schedule for Understat sync',
  })
  schedule(@Body() dto: ScheduleUnderstatJobsDto) {
    return this.jobsService.upsertSchedule(
      dto.cron,
      dto.type ?? 'sync-all',
      dto.slug,
      dto.season,
    );
  }

  @Post('run')
  @HttpCode(HttpStatus.OK)
  @UseGuards(QStashSignatureGuard)
  @ApiOperation({
    summary: 'QStash webhook — executes queued scrape jobs (do not call manually)',
  })
  run(@Body() payload: UnderstatJobRunDto) {
    return this.jobsService.runJob(payload);
  }
}
