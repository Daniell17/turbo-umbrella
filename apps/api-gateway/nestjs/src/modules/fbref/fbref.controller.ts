import { Controller, Get, Post, Body, Param } from '@nestjs/common';
import { ApiBearerAuth, ApiOperation, ApiTags } from '@nestjs/swagger';
import { JwtAuthGuard } from '../auth/guards/auth.guards';
import { UseGuards } from '@nestjs/common';
import { FbrefScraperService } from './fbref-scraper.service';

@ApiTags('FBref')
@Controller('fbref')
export class FbrefController {
  constructor(private readonly fbref: FbrefScraperService) {}

  @Get('leagues')
  @ApiOperation({ summary: 'List leagues available for FBref scraping' })
  listLeagues() {
    return { source: 'fbref', leagues: this.fbref.listLeagues() };
  }

  @Post('scrape/:slug')
  @UseGuards(JwtAuthGuard)
  @ApiBearerAuth()
  @ApiOperation({ summary: 'Scrape a league from FBref (cached)' })
  scrape(@Param('slug') slug: string, @Body() body: { season?: number }) {
    return this.fbref.scrapeLeague(slug, body.season);
  }

  @Post('sync/:slug')
  @UseGuards(JwtAuthGuard)
  @ApiBearerAuth()
  @ApiOperation({ summary: 'Scrape and persist player stats from FBref' })
  sync(@Param('slug') slug: string, @Body() body: { season?: number }) {
    return this.fbref.syncLeague(slug, body.season);
  }

  @Post('sync-all')
  @UseGuards(JwtAuthGuard)
  @ApiBearerAuth()
  @ApiOperation({ summary: 'Scrape and persist all top-5 leagues from FBref' })
  syncAll(@Body() body: { season?: number }) {
    return this.fbref.syncAllLeagues(body.season);
  }
}
