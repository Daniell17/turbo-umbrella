import { Controller, Post, Get, Param, Body } from '@nestjs/common';
import { ApiTags, ApiOperation, ApiResponse, ApiParam, ApiBody } from '@nestjs/swagger';
import { DnaService } from './dna.service';

@ApiTags('DNA')
@Controller('dna')
export class DnaController {
  constructor(private readonly dnaService: DnaService) {}

  @Post('team/:teamId/analyze')
  @ApiOperation({ summary: 'Start tactical DNA analysis for a team' })
  @ApiParam({ name: 'teamId', description: 'Team ID' })
  @ApiBody({
    description: 'Match history data for DNA analysis',
    schema: {
      type: 'object',
      properties: {
        match_history: {
          type: 'array',
          items: {
            type: 'object',
            properties: {
              match_id: { type: 'string' },
              date: { type: 'string' },
              results: { type: 'object' },
            },
          },
        },
      },
      required: ['match_history'],
    },
  })
  @ApiResponse({
    status: 201,
    description: 'DNA analysis started successfully',
  })
  async analyzeTeamDNA(
    @Param('teamId') teamId: string,
    @Body() body: { match_history: any[] },
  ) {
    return this.dnaService.analyzeTeamDNA(teamId, body.match_history);
  }

  @Get('team/:teamId/dna')
  @ApiOperation({ summary: 'Get complete team DNA analysis' })
  @ApiParam({ name: 'teamId', description: 'Team ID' })
  @ApiResponse({
    status: 200,
    description: 'Team DNA retrieved successfully',
  })
  async getTeamDNA(@Param('teamId') teamId: string) {
    return this.dnaService.getTeamDNA(teamId);
  }

  @Get('team/:teamId/summary')
  @ApiOperation({ summary: 'Get team DNA summary' })
  @ApiParam({ name: 'teamId', description: 'Team ID' })
  @ApiResponse({
    status: 200,
    description: 'Team DNA summary retrieved successfully',
  })
  async getTeamDNASummary(@Param('teamId') teamId: string) {
    return this.dnaService.getTeamDNASummary(teamId);
  }
}
