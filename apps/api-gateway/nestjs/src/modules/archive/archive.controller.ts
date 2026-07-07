import { Controller, Get, Param, Query, UseGuards } from '@nestjs/common';
import { ApiTags, ApiOperation, ApiQuery, ApiBearerAuth } from '@nestjs/swagger';
import { ArchiveService } from './archive.service';
import { JwtAuthGuard } from '../auth/guards/auth.guards';

@ApiTags('Archive')
@Controller('intelligence/archive')
@UseGuards(JwtAuthGuard)
@ApiBearerAuth()
export class ArchiveController {
    constructor(private readonly archiveService: ArchiveService) {}

    @Get('seasons')
    @ApiOperation({ summary: 'List available leagues and seasons from warehouse archive' })
    async listSeasons() {
        return this.archiveService.listSeasons();
    }

    @Get('teams')
    @ApiOperation({ summary: 'List archived teams with warehouse xG for a league/season' })
    @ApiQuery({ name: 'league', required: false })
    @ApiQuery({ name: 'season', required: false })
    async listTeams(
        @Query('league') league?: string,
        @Query('season') season?: string,
    ) {
        return this.archiveService.listTeams({ league, season });
    }

    @Get('matches')
    @ApiOperation({ summary: 'List archived matches with filters' })
    async listMatches(@Query() query: Record<string, string | undefined>) {
        return this.archiveService.listMatches(query);
    }

    @Get('matches/:matchId')
    @ApiOperation({ summary: 'Get archived match detail' })
    async getMatch(@Param('matchId') matchId: string) {
        return this.archiveService.getMatch(matchId);
    }
}
