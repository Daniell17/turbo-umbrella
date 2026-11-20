import { 
  BadRequestException,
  Controller, 
  Get, 
  Post, 
  Put, 
  Delete, 
  Body, 
  Param, 
  Query, 
  UseFilters,
  UseGuards,
  Request,
  ParseUUIDPipe,
  HttpCode,
  HttpStatus 
} from '@nestjs/common';
import { ApiTags, ApiOperation, ApiResponse, ApiBearerAuth, ApiQuery } from '@nestjs/swagger';
import { TeamsService } from './teams.service';
import { CreateTeamDto, UpdateTeamDto } from './dto/team.dto';
import { JwtAuthGuard } from '../auth/guards/auth.guards';
import { TeamPersistenceExceptionFilter } from './team-persistence.filter';

const teamUuidPipe = new ParseUUIDPipe({
  exceptionFactory: () =>
    new BadRequestException(
      'Team id must be a UUID. Numeric Football-Data club ids are available at /football/teams/:id.',
    ),
});

@ApiTags('Teams')
@Controller('teams')
@UseFilters(TeamPersistenceExceptionFilter)
export class TeamsController {
  constructor(private readonly teamsService: TeamsService) {}

  @Get()
  @ApiOperation({ summary: 'List teams with filtering and pagination (Public)' })
  @ApiQuery({ name: 'skip', required: false, type: Number })
  @ApiQuery({ name: 'limit', required: false, type: Number })
  @ApiQuery({ name: 'search', required: false, type: String })
  @ApiQuery({ name: 'league', required: false, type: String })
  @ApiQuery({ name: 'country', required: false, type: String })
  @ApiResponse({ status: 200, description: 'Teams retrieved successfully' })
  async findAll(
    @Query('skip') skip: number = 0,
    @Query('limit') limit: number = 100,
    @Query('search') search?: string,
    @Query('league') league?: string,
    @Query('country') country?: string,
  ) {
    return await this.teamsService.findAll(skip, limit, search, league, country);
  }

  @Post()
  @UseGuards(JwtAuthGuard)
  @ApiBearerAuth()
  @ApiOperation({ summary: 'Create a new team (Auth Required)' })
  @ApiResponse({ status: 201, description: 'Team created successfully' })
  @ApiResponse({ status: 400, description: 'Bad request' })
  @ApiResponse({ status: 401, description: 'Unauthorized' })
  @ApiResponse({ status: 409, description: 'Team name already exists' })
  async create(@Body() createTeamDto: CreateTeamDto, @Request() req) {
    return await this.teamsService.create(createTeamDto, req.user.id);
  }

  @Post('compare')
  @UseGuards(JwtAuthGuard)
  @ApiBearerAuth()
  @ApiOperation({ summary: 'Compare multiple teams (Auth Required)' })
  @ApiResponse({ status: 200, description: 'Teams compared successfully' })
  @ApiResponse({ status: 400, description: 'At least 2 teams required' })
  async compareTeams(@Body() body: { teamIds?: unknown }) {
    const teamIds = body?.teamIds;
    if (!Array.isArray(teamIds) || !teamIds.every((id): id is string => typeof id === 'string')) {
      throw new BadRequestException('teamIds must be an array of team UUIDs');
    }
    return {
      data: await this.teamsService.compareTeams(teamIds),
    };
  }

  @Get(':id')
  @ApiOperation({ summary: 'Get team details (Public)' })
  @ApiResponse({ status: 200, description: 'Team retrieved successfully' })
  @ApiResponse({ status: 404, description: 'Team not found' })
  async findOne(@Param('id', teamUuidPipe) id: string) {
    return await this.teamsService.findOne(id);
  }

  @Put(':id')
  @UseGuards(JwtAuthGuard)
  @ApiBearerAuth()
  @ApiOperation({ summary: 'Update team (Auth Required)' })
  @ApiResponse({ status: 200, description: 'Team updated successfully' })
  @ApiResponse({ status: 401, description: 'Unauthorized' })
  @ApiResponse({ status: 404, description: 'Team not found' })
  @ApiResponse({ status: 403, description: 'Not authorized to update this team' })
  async update(
    @Param('id', teamUuidPipe) id: string,
    @Body() updateTeamDto: UpdateTeamDto,
    @Request() req,
  ) {
    return await this.teamsService.update(id, updateTeamDto, req.user.id, req.user.role);
  }

  @Delete(':id')
  @UseGuards(JwtAuthGuard)
  @ApiBearerAuth()
  @HttpCode(HttpStatus.NO_CONTENT)
  @ApiOperation({ summary: 'Delete team - soft delete (Auth Required)' })
  @ApiResponse({ status: 204, description: 'Team deleted successfully' })
  @ApiResponse({ status: 401, description: 'Unauthorized' })
  @ApiResponse({ status: 404, description: 'Team not found' })
  @ApiResponse({ status: 403, description: 'Not authorized to delete this team' })
  async remove(@Param('id', teamUuidPipe) id: string, @Request() req) {
    return await this.teamsService.remove(id, req.user.id, req.user.role);
  }

  @Get(':id/players')
  @ApiOperation({ summary: 'Get team players (Public)' })
  @ApiQuery({ name: 'skip', required: false, type: Number })
  @ApiQuery({ name: 'limit', required: false, type: Number })
  @ApiQuery({ name: 'position', required: false, type: String })
  @ApiResponse({ status: 200, description: 'Team players retrieved successfully' })
  @ApiResponse({ status: 404, description: 'Team not found' })
  async getTeamPlayers(
    @Param('id', teamUuidPipe) id: string,
    @Query('skip') skip?: string,
    @Query('limit') limit?: string,
    @Query('position') position?: string,
  ) {
    const skipN = skip != null && String(skip).trim() !== '' ? parseInt(String(skip), 10) : 0;
    const limitN = limit != null && String(limit).trim() !== '' ? parseInt(String(limit), 10) : 100;
    return await this.teamsService.getTeamPlayers(
      id,
      Number.isFinite(skipN) ? skipN : 0,
      Number.isFinite(limitN) ? limitN : 100,
      position,
    );
  }

  @Get(':id/statistics')
  @ApiOperation({ summary: 'Get team statistics (Public)' })
  @ApiResponse({ status: 200, description: 'Team statistics retrieved successfully' })
  @ApiResponse({ status: 404, description: 'Team not found' })
  async getTeamStatistics(@Param('id', teamUuidPipe) id: string) {
    return {
      data: await this.teamsService.getTeamStatistics(id),
    };
  }

  @Get(':id/performance-metrics')
  @ApiOperation({ summary: 'Get team performance metrics (Public)' })
  @ApiResponse({ status: 200, description: 'Performance metrics retrieved successfully' })
  @ApiResponse({ status: 404, description: 'Team not found' })
  async getTeamPerformanceMetrics(@Param('id', teamUuidPipe) id: string) {
    return {
      data: await this.teamsService.getTeamPerformanceMetrics(id),
    };
  }

  @Get(':id/analytics')
  @UseGuards(JwtAuthGuard)
  @ApiBearerAuth()
  @ApiOperation({ summary: 'Get team analytics dashboard (Auth Required)' })
  @ApiResponse({ status: 200, description: 'Analytics dashboard retrieved successfully' })
  @ApiResponse({ status: 404, description: 'Team not found' })
  async getAnalyticsDashboard(@Param('id', teamUuidPipe) id: string, @Request() req) {
    return {
      data: await this.teamsService.getAnalyticsDashboard(id, req.user.id, req.user.role),
    };
  }

  @Post(':id/sync')
  @UseGuards(JwtAuthGuard)
  @ApiBearerAuth()
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ summary: 'Sync team with Football API (Auth Required)' })
  @ApiResponse({ status: 200, description: 'Team synced successfully' })
  @ApiResponse({ status: 404, description: 'Team not found' })
  async syncWithFootballAPI(@Param('id', teamUuidPipe) id: string) {
    return {
      message: 'Team synced successfully',
      data: await this.teamsService.syncWithFootballAPI(id),
    };
  }

}
