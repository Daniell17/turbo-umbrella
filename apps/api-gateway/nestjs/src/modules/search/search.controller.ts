import { 
  Controller, 
  Get, 
  Query, 
  UseGuards,
} from '@nestjs/common';
import { ApiTags, ApiOperation, ApiResponse, ApiBearerAuth, ApiQuery } from '@nestjs/swagger';
import { JwtAuthGuard } from '../auth/guards/auth.guards';
import { SearchService } from './search.service';

@ApiTags('Search')
@Controller('search')
export class SearchController {
  constructor(private readonly searchService: SearchService) {}

  @Get()
  @ApiOperation({ summary: 'Unified search across players, teams, and analyses (Public)' })
  @ApiQuery({ name: 'q', required: true, type: String, description: 'Search query' })
  @ApiQuery({ name: 'limit', required: false, type: Number, description: 'Max results per type' })
  @ApiQuery({
    name: 'type',
    required: false,
    enum: ['players', 'teams', 'analyses'],
    description: 'Filter results to a single entity type',
  })
  @ApiResponse({ status: 200, description: 'Unified search results' })
  async searchAll(
    @Query('q') q: string,
    @Query('limit') limitRaw?: string,
    @Query('type') type?: 'players' | 'teams' | 'analyses',
  ) {
    const parsed = limitRaw != null && String(limitRaw).trim() !== ''
      ? parseInt(String(limitRaw), 10)
      : NaN;
    const limit = Number.isFinite(parsed) && parsed > 0 ? parsed : 5;
    return await this.searchService.searchAll(q, limit, type);
  }

  @Get('teams')
  @ApiOperation({ summary: 'Search teams with pagination (Public)' })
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
  @ApiOperation({ summary: 'Search players with pagination (Public)' })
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
  @ApiOperation({ summary: 'Search tactical insights with pagination (Public)' })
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
  @ApiOperation({ summary: 'Search analyses with pagination (Public)' })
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

  @Get('suggestions')
  @ApiOperation({ summary: 'Get search suggestions/autocomplete (Public)' })
  @ApiQuery({ name: 'q', required: true, type: String, description: 'Search query' })
  @ApiQuery({ name: 'type', required: false, enum: ['teams', 'players', 'analyses'], description: 'Type of suggestions' })
  @ApiResponse({ status: 200, description: 'Search suggestions retrieved successfully' })
  async getSearchSuggestions(
    @Query('q') query: string,
    @Query('type') type?: 'teams' | 'players' | 'analyses',
  ) {
    return await this.searchService.getSearchSuggestions(query, type);
  }

  @Get('popular')
  @ApiOperation({ summary: 'Get popular searches (Public)' })
  @ApiQuery({ name: 'limit', required: false, type: Number, description: 'Number of popular searches to return' })
  @ApiResponse({ status: 200, description: 'Popular searches retrieved successfully' })
  async getPopularSearches(@Query('limit') limit: number = 10) {
    return await this.searchService.getPopularSearches(limit);
  }

  @Get('teams/advanced')
  @ApiOperation({ summary: 'Advanced team search with date ranges and fuzzy matching (Public)' })
  @ApiQuery({ name: 'limit', required: false, type: Number })
  @ApiQuery({ name: 'skip', required: false, type: Number })
  @ApiQuery({ name: 'search', required: false, type: String })
  @ApiQuery({ name: 'league', required: false, type: String })
  @ApiQuery({ name: 'country', required: false, type: String })
  @ApiQuery({ name: 'dateFrom', required: false, type: String })
  @ApiQuery({ name: 'dateTo', required: false, type: String })
  @ApiResponse({ status: 200, description: 'Teams retrieved successfully' })
  async searchTeamsAdvanced(
    @Query('limit') limit: number = 10,
    @Query('skip') skip: number = 0,
    @Query('search') search?: string,
    @Query('league') league?: string,
    @Query('country') country?: string,
    @Query('dateFrom') dateFrom?: string,
    @Query('dateTo') dateTo?: string,
  ) {
    return await this.searchService.searchTeamsAdvanced(
      skip,
      limit,
      search,
      league,
      country,
      dateFrom,
      dateTo,
    );
  }
}
