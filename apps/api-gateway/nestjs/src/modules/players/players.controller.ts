import {
  Controller,
  Get,
  Post,
  Query,
  Param,
  Body,
  UseGuards,
  ParseUUIDPipe,
} from '@nestjs/common';
import {
  ApiTags,
  ApiOperation,
  ApiResponse,
  ApiBearerAuth,
  ApiQuery,
} from '@nestjs/swagger';
import { JwtAuthGuard } from '../auth/guards/auth.guards';
import { PlayersService } from './players.service';

@ApiTags('Players')
@Controller('players')
export class PlayersController {
  constructor(private readonly playersService: PlayersService) {}

  @Get()
  @ApiOperation({
    summary: 'List players with filtering and pagination (Public)',
  })
  @ApiQuery({ name: 'skip', required: false, type: Number })
  @ApiQuery({ name: 'limit', required: false, type: Number })
  @ApiQuery({ name: 'search', required: false, type: String })
  @ApiQuery({ name: 'position', required: false, type: String })
  @ApiQuery({ name: 'teamId', required: false, type: String })
  @ApiQuery({ name: 'nationality', required: false, type: String })
  @ApiResponse({ status: 200, description: 'Players retrieved successfully' })
  async findAll(
    @Query('skip') skip: number = 0,
    @Query('limit') limit: number = 50,
    @Query('search') search?: string,
    @Query('position') position?: string,
    @Query('teamId') teamId?: string,
    @Query('nationality') nationality?: string,
  ) {
    return await this.playersService.findAll(
      skip,
      limit,
      search,
      position,
      teamId,
      nationality,
    );
  }

  // Static paths must be registered before `:id` or Nest treats "position" / "compare" as UUIDs.
  @Get('position/:position/metrics')
  @ApiOperation({ summary: 'Get position-specific metrics (Public)' })
  @ApiQuery({ name: 'teamId', required: false, type: String })
  @ApiResponse({
    status: 200,
    description: 'Position metrics retrieved successfully',
  })
  async getPositionSpecificMetrics(
    @Param('position') position: string,
    @Query('teamId') teamId?: string,
  ) {
    return {
      data: await this.playersService.getPositionSpecificMetrics(
        position,
        teamId,
      ),
    };
  }

  @Post('compare')
  @UseGuards(JwtAuthGuard)
  @ApiBearerAuth()
  @ApiOperation({ summary: 'Compare multiple players (Auth Required)' })
  @ApiResponse({ status: 200, description: 'Players compared successfully' })
  @ApiResponse({ status: 400, description: 'At least 2 players required' })
  async comparePlayers(@Body() body: { playerIds: string[] }) {
    return {
      data: await this.playersService.comparePlayers(body.playerIds),
    };
  }

  @Get(':id')
  @ApiOperation({ summary: 'Get player details (Public)' })
  @ApiResponse({ status: 200, description: 'Player retrieved successfully' })
  @ApiResponse({ status: 404, description: 'Player not found' })
  async findOne(@Param('id', ParseUUIDPipe) id: string) {
    return await this.playersService.findOne(id);
  }

  @Get(':id/statistics')
  @ApiOperation({ summary: 'Get player statistics (Public)' })
  @ApiResponse({
    status: 200,
    description: 'Player statistics retrieved successfully',
  })
  @ApiResponse({ status: 404, description: 'Player not found' })
  async getPlayerStatistics(@Param('id', ParseUUIDPipe) id: string) {
    return {
      data: await this.playersService.getPlayerStatistics(id),
    };
  }

  @Get(':id/performance-trends')
  @ApiOperation({ summary: 'Get player performance trends (Public)' })
  @ApiQuery({
    name: 'days',
    required: false,
    type: Number,
    description: 'Number of days to look back (default: 30)',
  })
  @ApiResponse({
    status: 200,
    description: 'Performance trends retrieved successfully',
  })
  @ApiResponse({ status: 404, description: 'Player not found' })
  async getPerformanceTrends(
    @Param('id', ParseUUIDPipe) id: string,
    @Query('days') days?: number,
  ) {
    return {
      data: await this.playersService.getPerformanceTrends(id, days || 30),
    };
  }
}
