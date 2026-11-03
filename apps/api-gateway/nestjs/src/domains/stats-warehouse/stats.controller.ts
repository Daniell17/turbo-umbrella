import { Body, Controller, Get, Header, HttpCode, HttpStatus, Options, Param, Post, Query, UseGuards } from '@nestjs/common';
import { ApiBearerAuth, ApiOperation, ApiQuery, ApiTags } from '@nestjs/swagger';
import { JwtAuthGuard } from '../../modules/auth/guards/auth.guards';
import { RolesGuard } from '../../common/guards/roles.guard';
import { Roles } from '../../common/decorators/roles.decorator';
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

  @Options(['status', 'sync/status', 'sources', 'warehouse/summary', 'teams', 'players', 'nights', 'h2h', 'teams/:id/seasons', 'teams/:id/matches'])
  @HttpCode(HttpStatus.NO_CONTENT)
  @ApiOperation({ summary: 'CORS preflight for public stats GET routes' })
  preflightPublicStats() {
    return;
  }

  @Get('players')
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

  @Get('resolve')
  @UseGuards(JwtAuthGuard)
  @ApiBearerAuth()
  @ApiOperation({
    summary: 'Resolve warehouse entities by name / external id (alias map + PlayerSeasonStats)',
  })
  @ApiQuery({ name: 'q', required: true, description: 'Name or external id to resolve' })
  @ApiQuery({ name: 'source', required: false, description: 'e.g. understat, fbref' })
  @ApiQuery({ name: 'entityType', required: false, description: 'Default: player' })
  @ApiQuery({ name: 'limit', required: false, type: Number })
  async resolveEntities(
    @Query('q') q?: string,
    @Query('source') source?: string,
    @Query('entityType') entityType?: string,
    @Query('limit') limit?: string,
  ) {
    const parsedLimit = limit ? parseInt(limit, 10) : undefined;
    return this.statsQuery.resolveEntities({
      q: q ?? '',
      source,
      entityType,
      limit: Number.isFinite(parsedLimit) ? parsedLimit : undefined,
    });
  }

  @Get('players/:id')
  @ApiOperation({ summary: 'Full warehouse player row with market value and season history (Public)' })
  async getPlayer(@Param('id') id: string) {
    const player = await this.statsQuery.getPlayerById(id);
    return { player };
  }

  @Get('teams')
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
  @ApiOperation({ summary: 'Warehouse team season stats with top players' })
  async getTeam(@Param('id') id: string) {
    const team = await this.statsQuery.getTeamById(id);
    return { team };
  }

  @Get('teams/:id/matches')
  @Header('Cache-Control', 'public, max-age=60, stale-while-revalidate=120')
  @ApiOperation({ summary: 'Warehouse match history for a team (DNA / Record)' })
  @ApiQuery({ name: 'limit', required: false, type: Number })
  @ApiQuery({ name: 'season', required: false })
  async getTeamMatches(
    @Param('id') id: string,
    @Query('limit') limit?: string,
    @Query('season') season?: string,
  ) {
    const parsed = limit ? parseInt(limit, 10) : 12;
    return this.statsQuery.getTeamMatchHistory(
      id,
      Number.isFinite(parsed) ? parsed : 12,
      season,
    );
  }

  @Get('teams/:id/seasons')
  @Header('Cache-Control', 'public, max-age=120, stale-while-revalidate=300')
  @ApiOperation({ summary: 'Warehouse season series for a team (The Record)' })
  async getTeamSeasons(@Param('id') id: string) {
    return this.statsQuery.getTeamSeasons(id);
  }

  @Get('nights')
  @Header('Cache-Control', 'public, max-age=120, stale-while-revalidate=300')
  @ApiOperation({ summary: 'Warehouse matches on a calendar month/day across seasons' })
  @ApiQuery({ name: 'month', required: false, type: Number })
  @ApiQuery({ name: 'day', required: false, type: Number })
  @ApiQuery({ name: 'teams', required: false, description: 'Comma-separated team names to prefer' })
  @ApiQuery({ name: 'limit', required: false, type: Number })
  async getNights(
    @Query('month') month?: string,
    @Query('day') day?: string,
    @Query('teams') teams?: string,
    @Query('limit') limit?: string,
  ) {
    const now = new Date();
    const parsedMonth = month ? parseInt(month, 10) : now.getUTCMonth() + 1;
    const parsedDay = day ? parseInt(day, 10) : now.getUTCDate();
    const parsedLimit = limit ? parseInt(limit, 10) : undefined;
    return this.statsQuery.getNights({
      month: Number.isFinite(parsedMonth) ? parsedMonth : now.getUTCMonth() + 1,
      day: Number.isFinite(parsedDay) ? parsedDay : now.getUTCDate(),
      teams: teams ? teams.split(',').map((t) => t.trim()).filter(Boolean) : undefined,
      limit: Number.isFinite(parsedLimit) ? parsedLimit : undefined,
    });
  }

  @Get('h2h')
  @Header('Cache-Control', 'public, max-age=120, stale-while-revalidate=300')
  @ApiOperation({ summary: 'Warehouse head-to-head meetings across seasons' })
  @ApiQuery({ name: 'teamA', required: true })
  @ApiQuery({ name: 'teamB', required: true })
  @ApiQuery({ name: 'limit', required: false, type: Number })
  async getHeadToHead(
    @Query('teamA') teamA?: string,
    @Query('teamB') teamB?: string,
    @Query('limit') limit?: string,
  ) {
    const parsedLimit = limit ? parseInt(limit, 10) : undefined;
    return this.statsQuery.getHeadToHead({
      teamA: teamA ?? '',
      teamB: teamB ?? '',
      limit: Number.isFinite(parsedLimit) ? parsedLimit : undefined,
    });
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
  @UseGuards(JwtAuthGuard, RolesGuard)
  @Roles('admin')
  @ApiBearerAuth()
  @HttpCode(HttpStatus.OK)
  sync(@Body() body: { source?: IngestionSource; season?: number }) {
    return this.orchestrator.syncSource(body.source ?? 'all', body.season);
  }

  @Post('sync/understat')
  @UseGuards(JwtAuthGuard, RolesGuard)
  @Roles('admin')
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
  @UseGuards(JwtAuthGuard, RolesGuard)
  @Roles('admin')
  @ApiBearerAuth()
  @HttpCode(HttpStatus.ACCEPTED)
  enqueue(@Body() body: { source?: IngestionSource; season?: number }) {
    return this.jobs.enqueueSync(body.source ?? 'all', body.season);
  }

  @Post('jobs/enqueue/staggered')
  @UseGuards(JwtAuthGuard, RolesGuard)
  @Roles('admin')
  @ApiBearerAuth()
  @HttpCode(HttpStatus.ACCEPTED)
  enqueueStaggered(@Body() body: { season?: number }) {
    return this.jobs.enqueueAllStaggered(body.season);
  }

  @Post('jobs/schedule')
  @UseGuards(JwtAuthGuard, RolesGuard)
  @Roles('admin')
  @ApiBearerAuth()
  @HttpCode(HttpStatus.OK)
  schedule(@Body() body: { cron?: string }) {
    return this.jobs.upsertSchedule(body.cron);
  }

  @Post('sync/schedule')
  @UseGuards(JwtAuthGuard, RolesGuard)
  @Roles('admin')
  @ApiBearerAuth()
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
