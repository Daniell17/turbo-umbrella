import { Body, Controller, Get, Header, HttpCode, HttpStatus, Options, Param, Post, Query, UseGuards } from '@nestjs/common';
import { ApiBearerAuth, ApiOperation, ApiQuery, ApiTags } from '@nestjs/swagger';
import { JwtAuthGuard } from '../../modules/auth/guards/auth.guards';
import { QStashSignatureGuard } from '../../modules/qstash/qstash-signature.guard';
import {
  IngestionOrchestratorService,
  type IngestionSource,
} from '../../modules/ingestion/ingestion-orchestrator.service';
import {
  IngestionJobsService,
  type IngestionJobRunDto,
} from '../../modules/ingestion/ingestion-jobs.service';
import { ScraperRunService } from '../../modules/ingestion/scraper-run.service';
import { UnderstatService } from '../../modules/understat/understat.service';
import { StatsQueryService } from './stats-query.service';

@ApiTags('Stats Warehouse')
@Controller('stats')
export class StatsController {
  constructor(
    private readonly orchestrator: IngestionOrchestratorService,
    private readonly jobs: IngestionJobsService,
    private readonly scraperRuns: ScraperRunService,
    private readonly statsQuery: StatsQueryService,
    private readonly understat: UnderstatService,
  ) {}

  @Options(['status', 'sync/status', 'sources', 'warehouse/summary'])
  @HttpCode(HttpStatus.NO_CONTENT)
  @ApiOperation({ summary: 'CORS preflight for public stats GET routes' })
  preflightPublicStats() {
    return;
  }

  @Get('players')
  @UseGuards(JwtAuthGuard)
  @ApiBearerAuth()
  @ApiOperation({ summary: 'Search PlayerSeasonStats by name for player compare' })
  @ApiQuery({ name: 'q', required: false, description: 'Player name search term' })
  @ApiQuery({ name: 'search', required: false, description: 'Alias for q (frontend compat)' })
  @ApiQuery({ name: 'limit', required: false, type: Number })
  @ApiQuery({ name: 'league', required: false })
  @ApiQuery({ name: 'position', required: false })
  @ApiQuery({ name: 'season', required: false })
  async searchPlayers(
    @Query('q') q?: string,
    @Query('search') search?: string,
    @Query('limit') limit?: string,
    @Query('league') league?: string,
    @Query('position') position?: string,
    @Query('season') season?: string,
  ) {
    const parsedLimit = limit ? parseInt(limit, 10) : undefined;
    const result = await this.statsQuery.searchPlayers({
      q,
      search,
      limit: Number.isFinite(parsedLimit) ? parsedLimit : undefined,
      league,
      position,
      season,
    });
    return { players: result.players, total: result.total };
  }

  @Get('players/:id')
  @UseGuards(JwtAuthGuard)
  @ApiBearerAuth()
  @ApiOperation({ summary: 'Full warehouse player row with market value and season history' })
  async getPlayer(@Param('id') id: string) {
    const player = await this.statsQuery.getPlayerById(id);
    return { player };
  }

  @Get('teams')
  @UseGuards(JwtAuthGuard)
  @ApiBearerAuth()
  @ApiOperation({ summary: 'Browse TeamSeasonStats warehouse for teams page' })
  @ApiQuery({ name: 'q', required: false, description: 'Team name search term' })
  @ApiQuery({ name: 'search', required: false, description: 'Alias for q (frontend compat)' })
  @ApiQuery({ name: 'limit', required: false, type: Number })
  @ApiQuery({ name: 'league', required: false })
  @ApiQuery({ name: 'season', required: false })
  async searchTeams(
    @Query('q') q?: string,
    @Query('search') search?: string,
    @Query('limit') limit?: string,
    @Query('league') league?: string,
    @Query('season') season?: string,
  ) {
    const parsedLimit = limit ? parseInt(limit, 10) : undefined;
    const result = await this.statsQuery.searchTeams({
      q,
      search,
      limit: Number.isFinite(parsedLimit) ? parsedLimit : undefined,
      league,
      season,
    });
    return { teams: result.teams, total: result.total };
  }

  @Get('teams/:id')
  @UseGuards(JwtAuthGuard)
  @ApiBearerAuth()
  @ApiOperation({ summary: 'Warehouse team season stats with top players' })
  async getTeam(@Param('id') id: string) {
    const team = await this.statsQuery.getTeamById(id);
    return { team };
  }

  @Get('leaders')
  @Header('Cache-Control', 'public, max-age=60, stale-while-revalidate=120')
  @UseGuards(JwtAuthGuard)
  @ApiBearerAuth()
  @ApiOperation({ summary: 'Top players by metric for dashboard leaderboards' })
  @ApiQuery({ name: 'metric', required: true, description: 'Metric key e.g. xg, goals, assists' })
  @ApiQuery({ name: 'league', required: false, description: 'League filter e.g. EPL' })
  @ApiQuery({ name: 'season', required: false })
  @ApiQuery({ name: 'limit', required: false, type: Number })
  async getLeaders(
    @Query('metric') metric: string,
    @Query('league') league?: string,
    @Query('season') season?: string,
    @Query('limit') limit?: string,
  ) {
    const parsedLimit = limit ? parseInt(limit, 10) : undefined;
    return this.statsQuery.getLeaders({
      metric,
      league,
      season,
      limit: Number.isFinite(parsedLimit) ? parsedLimit : undefined,
    });
  }

  @Get('warehouse/summary')
  @Header('Cache-Control', 'public, max-age=30, stale-while-revalidate=60')
  @ApiOperation({
    summary: 'Warehouse row counts and empty-state flag for frontend CTAs',
  })
  async warehouseSummary() {
    const counts = await this.statsQuery.getWarehouseCounts();
    const total =
      counts.players + counts.teams + counts.matches + counts.marketValues;
    return {
      ...counts,
      total,
      isEmpty: total === 0,
    };
  }

  @Get('status')
  status() {
    return this.orchestrator.getStatus();
  }

  @Get('sync/status')
  @ApiOperation({ summary: 'Per-source sync progress while ingestion is running' })
  syncStatus() {
    return this.orchestrator.getSyncStatus();
  }

  @Get('sources')
  sources() {
    return this.orchestrator.listSources();
  }

  @Get('jobs/runs')
  @UseGuards(JwtAuthGuard)
  @ApiBearerAuth()
  @ApiOperation({ summary: 'List recent scraper run history' })
  @ApiQuery({ name: 'limit', required: false, type: Number })
  listRuns(@Query('limit') limit?: string) {
    const parsed = limit ? parseInt(limit, 10) : 20;
    return this.scraperRuns.listRecent(Number.isFinite(parsed) ? parsed : 20);
  }

  @Post('sync')
  @UseGuards(JwtAuthGuard)
  @ApiBearerAuth()
  @HttpCode(HttpStatus.OK)
  sync(@Body() body: { source?: IngestionSource; season?: number }) {
    return this.orchestrator.syncSource(body.source ?? 'all', body.season);
  }

  @Post('sync/understat')
  @UseGuards(JwtAuthGuard)
  @ApiBearerAuth()
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ summary: 'Sync a single Understat league into the warehouse' })
  @ApiQuery({ name: 'league', required: true, description: 'League slug e.g. EPL, La_Liga' })
  @ApiQuery({ name: 'season', required: false, type: Number })
  syncUnderstatLeague(
    @Query('league') league: string,
    @Query('season') season?: string,
  ) {
    const seasonNum = season ? Number(season) : undefined;
    return this.understat.syncLeague(league, seasonNum);
  }

  @Post('jobs/enqueue')
  @HttpCode(HttpStatus.ACCEPTED)
  enqueue(@Body() body: { source?: IngestionSource; season?: number }) {
    return this.jobs.enqueueSync(body.source ?? 'all', body.season);
  }

  @Post('jobs/enqueue/staggered')
  @HttpCode(HttpStatus.ACCEPTED)
  enqueueStaggered(@Body() body: { season?: number }) {
    return this.jobs.enqueueAllStaggered(body.season);
  }

  @Post('jobs/schedule')
  @HttpCode(HttpStatus.OK)
  schedule(@Body() body: { cron?: string }) {
    return this.jobs.upsertSchedule(body.cron);
  }

  @Post('sync/schedule')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({
    summary: 'Upsert daily stats sync cron via QStash (alias for POST /stats/jobs/schedule)',
  })
  syncSchedule(@Body() body: { cron?: string }) {
    return this.jobs.upsertSchedule(body.cron);
  }

  @Post('jobs/run')
  @HttpCode(HttpStatus.OK)
  @UseGuards(QStashSignatureGuard)
  run(@Body() payload: IngestionJobRunDto) {
    return this.jobs.runJob(payload);
  }
}
