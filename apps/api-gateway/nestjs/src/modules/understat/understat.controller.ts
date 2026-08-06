import {
  Controller,
  Get,
  HttpCode,
  HttpStatus,
  Param,
  Post,
  Query,
  UseGuards,
} from '@nestjs/common';
import { ApiBearerAuth, ApiOperation, ApiParam, ApiQuery, ApiTags } from '@nestjs/swagger';
import { ThrottlerGuard } from '@nestjs/throttler';
import { Roles } from '../../common/decorators/roles.decorator';
import { RolesGuard } from '../../common/guards/roles.guard';
import { JwtAuthGuard } from '../auth/guards/auth.guards';
import { UnderstatService } from './understat.service';
import { UnderstatJobsService } from './understat-jobs.service';

@ApiTags('Understat xG')
@Controller('understat')
@UseGuards(ThrottlerGuard)
export class UnderstatController {
  constructor(
    private readonly understatService: UnderstatService,
    private readonly understatJobsService: UnderstatJobsService,
  ) {}

  @Get('leagues')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ summary: 'List top-5 leagues available for Understat scraping' })
  listLeagues() {
    return this.understatService.listLeagues();
  }

  @Get('league/:slug')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ summary: 'League bundle - matches + team xG tables (cached)' })
  @ApiParam({ name: 'slug', example: 'EPL' })
  @ApiQuery({ name: 'season', required: false, example: '2025' })
  @ApiQuery({ name: 'refresh', required: false, example: 'false' })
  getLeague(
    @Param('slug') slug: string,
    @Query('season') season?: string,
    @Query('refresh') refresh?: string,
  ) {
    const seasonNum = season ? Number(season) : undefined;
    return this.understatService.getLeague(slug, seasonNum, refresh === 'true');
  }

  @Get('league/:slug/matches')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ summary: 'Fixture list with xG from Understat' })
  @ApiParam({ name: 'slug', example: 'EPL' })
  @ApiQuery({ name: 'season', required: false })
  getMatches(@Param('slug') slug: string, @Query('season') season?: string) {
    const seasonNum = season ? Number(season) : undefined;
    return this.understatService.getMatches(slug, seasonNum);
  }

  @Get('league/:slug/teams')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ summary: 'Team season xG table from Understat' })
  @ApiParam({ name: 'slug', example: 'EPL' })
  @ApiQuery({ name: 'season', required: false })
  getTeams(@Param('slug') slug: string, @Query('season') season?: string) {
    const seasonNum = season ? Number(season) : undefined;
    return this.understatService.getTeams(slug, seasonNum);
  }

  @Get('league/:slug/matches/:matchId')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ summary: 'Single match xG row' })
  getMatch(
    @Param('slug') slug: string,
    @Param('matchId') matchId: string,
    @Query('season') season?: string,
  ) {
    const seasonNum = season ? Number(season) : undefined;
    return this.understatService.getMatchById(slug, matchId, seasonNum);
  }

  @Post('sync')
  @UseGuards(JwtAuthGuard, RolesGuard)
  @Roles('admin')
  @ApiBearerAuth()
  @HttpCode(HttpStatus.OK)
  @ApiOperation({
    summary: 'Scrape all top-5 leagues via Puppeteer and refresh cache (Admin)',
  })
  @ApiQuery({ name: 'season', required: false })
  @ApiQuery({
    name: 'async',
    required: false,
    description: 'If true, enqueue via QStash instead of blocking',
  })
  syncAll(@Query('season') season?: string, @Query('async') asyncMode?: string) {
    const seasonNum = season ? Number(season) : undefined;
    if (asyncMode === 'true') {
      return this.understatJobsService.enqueueAll(seasonNum);
    }
    return this.understatService.syncAll(seasonNum);
  }

  @Post('sync/:slug')
  @UseGuards(JwtAuthGuard, RolesGuard)
  @Roles('admin')
  @ApiBearerAuth()
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ summary: 'Scrape one league and refresh cache (Admin)' })
  @ApiParam({ name: 'slug', example: 'EPL' })
  @ApiQuery({ name: 'season', required: false })
  @ApiQuery({
    name: 'async',
    required: false,
    description: 'If true, enqueue via QStash instead of blocking',
  })
  syncLeague(
    @Param('slug') slug: string,
    @Query('season') season?: string,
    @Query('async') asyncMode?: string,
  ) {
    const seasonNum = season ? Number(season) : undefined;
    if (asyncMode === 'true') {
      return this.understatJobsService.enqueueLeague(slug, seasonNum);
    }
    return this.understatService.syncLeague(slug, seasonNum);
  }
}
