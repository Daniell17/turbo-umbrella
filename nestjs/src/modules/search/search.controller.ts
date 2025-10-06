import { 
  Controller, 
  Get, 
  Query, 
  UseGuards,
  ParseIntPipe
} from '@nestjs/common';
import { ApiTags, ApiOperation, ApiResponse, ApiBearerAuth, ApiQuery } from '@nestjs/swagger';
import { JwtAuthGuard } from '../auth/guards/auth.guards';
import { SearchService } from './search.service';

@ApiTags('Search')
@Controller('search')
@UseGuards(JwtAuthGuard)
@ApiBearerAuth()
export class SearchController {
  constructor(private readonly searchService: SearchService) {}

  @Get('teams')
  @ApiOperation({ summary: 'Search teams with pagination' })
  @ApiQuery({ name: 'limit', required: false, type: Number, description: 'Number of results to return' })
  @ApiQuery({ name: 'skip', required: false, type: Number, description: 'Number of results to skip' })
  @ApiQuery({ name: 'search', required: false, type: String, description: 'Search term for team name' })
  @ApiQuery({ name: 'league', required: false, type: String, description: 'Filter by league' })
  @ApiQuery({ name: 'country', required: false, type: String, description: 'Filter by country' })
  @ApiResponse({ status: 200, description: 'Teams retrieved successfully' })
  async searchTeams(
    @Query('limit') limit: number = 10,
    @Query('skip') skip: number = 0,
    @Query('search') search?: string,
    @Query('league') league?: string,
    @Query('country') country?: string,
  ) {
    return await this.searchService.searchTeams(skip, limit, search, league, country);
  }

  @Get('players')
  @ApiOperation({ summary: 'Search players with pagination' })
  @ApiQuery({ name: 'limit', required: false, type: Number, description: 'Number of results to return' })
  @ApiQuery({ name: 'skip', required: false, type: Number, description: 'Number of results to skip' })
  @ApiQuery({ name: 'search', required: false, type: String, description: 'Search term for player name' })
  @ApiQuery({ name: 'position', required: false, type: String, description: 'Filter by position' })
  @ApiQuery({ name: 'teamId', required: false, type: String, description: 'Filter by team ID' })
  @ApiResponse({ status: 200, description: 'Players retrieved successfully' })
  async searchPlayers(
    @Query('limit') limit: number = 10,
    @Query('skip') skip: number = 0,
    @Query('search') search?: string,
    @Query('position') position?: string,
    @Query('teamId') teamId?: string,
  ) {
    return await this.searchService.searchPlayers(skip, limit, search, position, teamId);
  }

  @Get('insights')
  @ApiOperation({ summary: 'Search tactical insights with pagination' })
  @ApiQuery({ name: 'limit', required: false, type: Number, description: 'Number of results to return' })
  @ApiQuery({ name: 'skip', required: false, type: Number, description: 'Number of results to skip' })
  @ApiQuery({ name: 'search', required: false, type: String, description: 'Search term for insight title or description' })
  @ApiQuery({ name: 'insightType', required: false, type: String, description: 'Filter by insight type' })
  @ApiQuery({ name: 'confidenceLevel', required: false, type: String, description: 'Filter by confidence level' })
  @ApiResponse({ status: 200, description: 'Tactical insights retrieved successfully' })
  async searchInsights(
    @Query('limit') limit: number = 10,
    @Query('skip') skip: number = 0,
    @Query('search') search?: string,
    @Query('insightType') insightType?: string,
    @Query('confidenceLevel') confidenceLevel?: string,
  ) {
    return await this.searchService.searchInsights(skip, limit, search, insightType, confidenceLevel);
  }

  @Get('analyses')
  @ApiOperation({ summary: 'Search analyses with pagination' })
  @ApiQuery({ name: 'limit', required: false, type: Number, description: 'Number of results to return' })
  @ApiQuery({ name: 'skip', required: false, type: Number, description: 'Number of results to skip' })
  @ApiQuery({ name: 'search', required: false, type: String, description: 'Search term for analysis title or description' })
  @ApiQuery({ name: 'status', required: false, type: String, description: 'Filter by analysis status' })
  @ApiQuery({ name: 'teamId', required: false, type: String, description: 'Filter by team ID' })
  @ApiResponse({ status: 200, description: 'Analyses retrieved successfully' })
  async searchAnalyses(
    @Query('limit') limit: number = 10,
    @Query('skip') skip: number = 0,
    @Query('search') search?: string,
    @Query('status') status?: string,
    @Query('teamId') teamId?: string,
  ) {
    return await this.searchService.searchAnalyses(skip, limit, search, status, teamId);
  }
}
