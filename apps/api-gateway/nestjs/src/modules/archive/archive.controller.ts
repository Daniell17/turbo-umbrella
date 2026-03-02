import { Controller, Get, Param, Query, UseGuards } from '@nestjs/common';
import { ApiTags, ApiOperation, ApiResponse, ApiBearerAuth } from '@nestjs/swagger';
import { ArchiveService } from './archive.service';
import { JwtAuthGuard } from '../auth/guards/auth.guards';

@ApiTags('Archive')
@Controller('archive')
@UseGuards(JwtAuthGuard)
@ApiBearerAuth()
export class ArchiveController {
    constructor(private readonly archiveService: ArchiveService) {}

    @Get('matches')
    @ApiOperation({ summary: 'List archived matches with filters' })
    async listMatches(@Query() query: any) {
        return this.archiveService.listMatches(query);
    }

    @Get('matches/:matchId')
    @ApiOperation({ summary: 'Get archived match detail' })
    async getMatch(@Param('matchId') matchId: string) {
        return this.archiveService.getMatch(matchId);
    }
}
