import { BadRequestException, Controller, Get, Post, Body, Param, Query, Res, UseGuards } from '@nestjs/common';
import { Response } from 'express';
import { ApiTags, ApiOperation, ApiResponse, ApiBearerAuth, ApiQuery } from '@nestjs/swagger';
import { DNAService } from './dna.service';
import { JwtAuthGuard } from '../auth/guards/auth.guards';

@ApiTags('DNA')
@Controller('intelligence/dna')
@UseGuards(JwtAuthGuard)
@ApiBearerAuth()
export class DNAController {
    constructor(private readonly dnaService: DNAService) { }

    @Get()
    @ApiOperation({ summary: 'Get tactical DNA analysis information' })
    @ApiResponse({ status: 200, description: 'DNA info retrieved successfully' })
    async getDNAInfo() {
        return this.dnaService.getDNAInfo();
    }

    @Get('teams')
    @ApiOperation({ summary: 'List teams with tactical DNA for picker' })
    async listTeamsWithDna() {
        return this.dnaService.listTeamsWithDna();
    }

    @Get('teams/:id/export')
    @ApiOperation({ summary: 'Export full tactical DNA profile for a team' })
    @ApiQuery({ name: 'format', required: false, enum: ['json'] })
    async exportTeamDNA(
        @Param('id') id: string,
        @Query('format') format: string,
        @Res() res: Response,
    ) {
        const normalized = (format || 'json').toLowerCase();
        if (normalized !== 'json') {
            throw new BadRequestException('format must be json');
        }

        const profile = await this.dnaService.exportTeamDNA(id);
        res.setHeader('Content-Type', 'application/json; charset=utf-8');
        res.setHeader('Content-Disposition', `attachment; filename="dna_${id}.json"`);
        res.json(profile);
    }

    @Get('team/:teamId')
    @ApiOperation({ summary: 'Get team DNA vector and archetype' })
    async getTeamDNA(@Param('teamId') teamId: string) {
        return this.dnaService.getTeamDNA(teamId);
    }

    @Get('team/:teamId/vector')
    @ApiOperation({ summary: 'Get team DNA vector only' })
    async getTeamVector(@Param('teamId') teamId: string) {
        return this.dnaService.getTeamVector(teamId);
    }

    @Get(':teamId/summary')
    @ApiOperation({ summary: 'Get team DNA summary' })
    async getDNASummary(@Param('teamId') teamId: string) {
        return this.dnaService.getDNASummary(teamId);
    }

    @Post('analyze')
    @ApiOperation({ summary: 'Analyze team DNA from match history' })
    async analyzeDNA(@Body() data: Record<string, unknown>) {
        return this.dnaService.analyzeDNA(data);
    }

    @Post('compatibility')
    @ApiOperation({ summary: 'Analyze compatibility between two teams' })
    async analyzeCompatibility(@Body() data: Record<string, unknown>) {
        return this.dnaService.analyzeCompatibility(data);
    }

    @Post('counter-strategies')
    @ApiOperation({ summary: 'Get counter strategies against opponent' })
    async getCounterStrategies(@Body() data: Record<string, unknown>) {
        return this.dnaService.getCounterStrategies(data);
    }

    @Post('opponent-profile')
    @ApiOperation({ summary: 'Generate opponent tactical profile' })
    async createOpponentProfile(@Body() data: Record<string, unknown>) {
        return this.dnaService.createOpponentProfile(data);
    }

    @Get('opponent/:opponentId')
    @ApiOperation({ summary: 'Get opponent profile by ID' })
    async getOpponentProfile(@Param('opponentId') opponentId: string) {
        return this.dnaService.getOpponentProfile(opponentId);
    }

    @Post('predict-performance')
    @ApiOperation({ summary: 'Predict match performance from DNA' })
    async predictPerformance(@Body() data: Record<string, unknown>) {
        return this.dnaService.predictPerformance(data);
    }

    @Get(':teamId/evolution')
    @ApiOperation({ summary: 'Get tactical DNA evolution timeline' })
    async getEvolution(
        @Param('teamId') teamId: string,
        @Query('limit') limit?: string,
    ) {
        return this.dnaService.getEvolution(teamId, limit ? { limit } : undefined);
    }

    @Get(':teamId/evolution/predict')
    @ApiOperation({ summary: 'Predict future DNA evolution' })
    async predictEvolution(@Param('teamId') teamId: string) {
        return this.dnaService.predictEvolution(teamId);
    }

    @Post('compare')
    @ApiOperation({ summary: 'Compare tactical DNA of multiple teams' })
    async compareTeams(@Body() data: Record<string, unknown>) {
        return this.dnaService.compareTeams(data);
    }
}
