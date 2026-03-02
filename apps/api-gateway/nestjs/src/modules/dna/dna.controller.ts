import { Controller, Get, Post, Body, Param, UseGuards } from '@nestjs/common';
import { ApiTags, ApiOperation, ApiResponse, ApiBearerAuth } from '@nestjs/swagger';
import { DNAService } from './dna.service';
import { JwtAuthGuard } from '../auth/guards/auth.guards';

@ApiTags('DNA')
@Controller('dna')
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

    @Post('compatibility')
    @ApiOperation({ summary: 'Analyze compatibility between two teams' })
    async analyzeCompatibility(@Body() data: any) {
        return this.dnaService.analyzeCompatibility(data);
    }

    @Post('counter-strategies')
    @ApiOperation({ summary: 'Get counter strategies against opponent' })
    async getCounterStrategies(@Body() data: any) {
        return this.dnaService.getCounterStrategies(data);
    }
}
