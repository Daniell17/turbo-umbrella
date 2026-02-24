import { 
  Controller, 
  Get, 
  Query, 
  Param, 
  ParseIntPipe, 
  UseGuards,
  HttpStatus,
  HttpCode
} from '@nestjs/common';
import { 
  ApiTags, 
  ApiOperation, 
  ApiResponse, 
  ApiQuery, 
  ApiParam,
  ApiBearerAuth 
} from '@nestjs/swagger';
import { ThrottlerGuard } from '@nestjs/throttler';
import { FootballService } from './football.service';
import { 
  LiveMatchesResponseDto,
  GetLiveMatchesQueryDto,
  GetMatchesByDateQueryDto,
  GetTeamMatchesQueryDto,
  GetMatchByIdParamsDto,
  GetTeamMatchesParamsDto
} from './dto/football.dto';

@ApiTags('Football')
@Controller('football')
@UseGuards(ThrottlerGuard)
export class FootballController {
  constructor(private readonly footballService: FootballService) {}

  @Get('live')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ 
    summary: 'Get live football matches',
    description: 'Retrieve all currently live football matches from various leagues'
  })
  @ApiResponse({ 
    status: 200, 
    description: 'Live matches retrieved successfully',
    type: LiveMatchesResponseDto
  })
  @ApiResponse({ 
    status: 400, 
    description: 'Bad request - invalid parameters' 
  })
  @ApiResponse({ 
    status: 500, 
    description: 'Internal server error' 
  })
  @ApiQuery({ 
    name: 'league', 
    required: false, 
    description: 'Filter by league ID',
    example: '39'
  })
  @ApiQuery({ 
    name: 'season', 
    required: false, 
    description: 'Filter by season year',
    example: '2023'
  })
  @ApiQuery({ 
    name: 'timezone', 
    required: false, 
    description: 'Timezone for match times',
    example: 'Europe/London'
  })
  async getLiveMatches(@Query() query: GetLiveMatchesQueryDto): Promise<LiveMatchesResponseDto> {
    return this.footballService.getLiveMatches(query);
  }

  @Get('matches')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ 
    summary: 'Get matches by date',
    description: 'Retrieve football matches for a specific date or today if no date provided'
  })
  @ApiResponse({ 
    status: 200, 
    description: 'Matches retrieved successfully',
    type: LiveMatchesResponseDto
  })
  @ApiResponse({ 
    status: 400, 
    description: 'Bad request - invalid parameters' 
  })
  @ApiResponse({ 
    status: 500, 
    description: 'Internal server error' 
  })
  @ApiQuery({ 
    name: 'date', 
    required: false, 
    description: 'Date in YYYY-MM-DD format',
    example: '2023-12-25'
  })
  @ApiQuery({ 
    name: 'league', 
    required: false, 
    description: 'Filter by league ID',
    example: '39'
  })
  @ApiQuery({ 
    name: 'season', 
    required: false, 
    description: 'Filter by season year',
    example: '2023'
  })
  @ApiQuery({ 
    name: 'timezone', 
    required: false, 
    description: 'Timezone for match times',
    example: 'Europe/London'
  })
  async getMatchesByDate(@Query() query: GetMatchesByDateQueryDto): Promise<LiveMatchesResponseDto> {
    return this.footballService.getMatchesByDate(query);
  }

  @Get('matches/:id')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ 
    summary: 'Get match by ID',
    description: 'Retrieve detailed information about a specific football match'
  })
  @ApiResponse({ 
    status: 200, 
    description: 'Match retrieved successfully',
    type: LiveMatchesResponseDto
  })
  @ApiResponse({ 
    status: 400, 
    description: 'Bad request - invalid match ID' 
  })
  @ApiResponse({ 
    status: 404, 
    description: 'Match not found' 
  })
  @ApiResponse({ 
    status: 500, 
    description: 'Internal server error' 
  })
  @ApiParam({ 
    name: 'id', 
    description: 'Match ID',
    example: 1035120
  })
  async getMatchById(@Param('id', ParseIntPipe) id: number): Promise<LiveMatchesResponseDto> {
    return this.footballService.getMatchById(id);
  }

  @Get('teams/:teamId/matches')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ 
    summary: 'Get team matches',
    description: 'Retrieve matches for a specific team (last, next, or all)'
  })
  @ApiResponse({ 
    status: 200, 
    description: 'Team matches retrieved successfully',
    type: LiveMatchesResponseDto
  })
  @ApiResponse({ 
    status: 400, 
    description: 'Bad request - invalid parameters' 
  })
  @ApiResponse({ 
    status: 500, 
    description: 'Internal server error' 
  })
  @ApiParam({ 
    name: 'teamId', 
    description: 'Team ID',
    example: 33
  })
  @ApiQuery({ 
    name: 'season', 
    required: false, 
    description: 'Filter by season year',
    example: '2023'
  })
  @ApiQuery({ 
    name: 'last', 
    required: false, 
    description: 'Number of last matches to retrieve',
    example: '10'
  })
  @ApiQuery({ 
    name: 'next', 
    required: false, 
    description: 'Number of next matches to retrieve',
    example: '5'
  })
  async getTeamMatches(
    @Param('teamId', ParseIntPipe) teamId: number,
    @Query() query: GetTeamMatchesQueryDto
  ): Promise<LiveMatchesResponseDto> {
    return this.footballService.getTeamMatches(teamId, query);
  }

  @Get('teams/:teamId')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({
    summary: 'Get team by ID',
    description: 'Retrieve team detail including squad (Football-Data.org)',
  })
  @ApiResponse({ status: 200, description: 'Team retrieved successfully' })
  @ApiParam({ name: 'teamId', description: 'Team ID (Football-Data.org)', example: 61 })
  async getTeamById(@Param('teamId', ParseIntPipe) teamId: number): Promise<any> {
    return this.footballService.getTeamById(teamId);
  }

  @Get('leagues')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ 
    summary: 'Get available leagues',
    description: 'Retrieve all available football leagues'
  })
  @ApiResponse({ 
    status: 200, 
    description: 'Leagues retrieved successfully'
  })
  @ApiResponse({ 
    status: 500, 
    description: 'Internal server error' 
  })
  async getLeagues(): Promise<any> {
    return this.footballService.getLeagues();
  }

  @Get('teams')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ 
    summary: 'Get teams',
    description: 'Retrieve teams from a specific league or all teams'
  })
  @ApiResponse({ 
    status: 200, 
    description: 'Teams retrieved successfully'
  })
  @ApiResponse({ 
    status: 500, 
    description: 'Internal server error' 
  })
  @ApiQuery({ 
    name: 'league', 
    required: false, 
    description: 'Filter by league ID',
    example: '39'
  })
  @ApiQuery({ 
    name: 'season', 
    required: false, 
    description: 'Filter by season year',
    example: '2023'
  })
  async getTeams(
    @Query('league') leagueId?: number,
    @Query('season') season?: number
  ): Promise<any> {
    return this.footballService.getTeams(leagueId, season);
  }

  @Get('standings/:leagueId/:season')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ 
    summary: 'Get league standings',
    description: 'Retrieve league standings for a specific league and season'
  })
  @ApiResponse({ 
    status: 200, 
    description: 'Standings retrieved successfully'
  })
  @ApiResponse({ 
    status: 400, 
    description: 'Bad request - invalid parameters' 
  })
  @ApiResponse({ 
    status: 500, 
    description: 'Internal server error' 
  })
  @ApiParam({ 
    name: 'leagueId', 
    description: 'League ID',
    example: 39
  })
  @ApiParam({ 
    name: 'season', 
    description: 'Season year',
    example: 2023
  })
  async getStandings(
    @Param('leagueId', ParseIntPipe) leagueId: number,
    @Param('season', ParseIntPipe) season: number
  ): Promise<any> {
    return this.footballService.getStandings(leagueId, season);
  }

  @Get('top-scorers/:leagueId/:season')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ 
    summary: 'Get top scorers',
    description: 'Retrieve top goal scorers for a specific league and season'
  })
  @ApiResponse({ 
    status: 200, 
    description: 'Top scorers retrieved successfully'
  })
  @ApiResponse({ 
    status: 400, 
    description: 'Bad request - invalid parameters' 
  })
  @ApiResponse({ 
    status: 500, 
    description: 'Internal server error' 
  })
  @ApiParam({ 
    name: 'leagueId', 
    description: 'League ID',
    example: 39
  })
  @ApiParam({ 
    name: 'season', 
    description: 'Season year',
    example: 2023
  })
  async getTopScorers(
    @Param('leagueId', ParseIntPipe) leagueId: number,
    @Param('season', ParseIntPipe) season: number
  ): Promise<any> {
    return this.footballService.getTopScorers(leagueId, season);
  }

  @Get('top-assists/:leagueId/:season')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ 
    summary: 'Get top assists',
    description: 'Retrieve top assist providers for a specific league and season'
  })
  @ApiResponse({ 
    status: 200, 
    description: 'Top assists retrieved successfully'
  })
  @ApiResponse({ 
    status: 400, 
    description: 'Bad request - invalid parameters' 
  })
  @ApiResponse({ 
    status: 500, 
    description: 'Internal server error' 
  })
  @ApiParam({ 
    name: 'leagueId', 
    description: 'League ID',
    example: 39
  })
  @ApiParam({ 
    name: 'season', 
    description: 'Season year',
    example: 2023
  })
  async getTopAssists(
    @Param('leagueId', ParseIntPipe) leagueId: number,
    @Param('season', ParseIntPipe) season: number
  ): Promise<any> {
    return this.footballService.getTopAssists(leagueId, season);
  }
}
