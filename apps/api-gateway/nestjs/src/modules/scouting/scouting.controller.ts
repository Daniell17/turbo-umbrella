import {
  Body,
  Controller,
  Get,
  Param,
  Post,
  Query,
  Request,
  Res,
  UseGuards,
  BadRequestException,
} from '@nestjs/common';
import { Response } from 'express';
import { ApiBearerAuth, ApiOperation, ApiQuery, ApiTags } from '@nestjs/swagger';
import { JwtAuthGuard } from '../auth/guards/auth.guards';
import { ScoutingService } from './scouting.service';

@ApiTags('Scouting')
@Controller('scouting')
@UseGuards(JwtAuthGuard)
@ApiBearerAuth()
export class ScoutingController {
  constructor(private readonly scoutingService: ScoutingService) {}

  @Get('teams/search')
  @ApiOperation({ summary: 'Search teams for opposition scouting' })
  async searchTeams(@Query('q') q: string) {
    const result = await this.scoutingService.searchTeams(q || '');
    return result.teams;
  }

  @Post('opposition-report')
  @ApiOperation({ summary: 'Generate opposition scouting report' })
  async oppositionReport(
    @Request() req,
    @Body() body: { team_name: string },
  ) {
    return this.scoutingService.generateOppositionReport(req.user.id, body.team_name);
  }

  @Get('reports')
  async listReports(@Request() req) {
    return this.scoutingService.listReports(req.user.id);
  }

  @Get('reports/:id/export')
  @ApiOperation({ summary: 'Download scouting report as markdown or JSON' })
  @ApiQuery({ name: 'format', required: false, enum: ['markdown', 'json'] })
  async exportReport(
    @Param('id') id: string,
    @Query('format') format: string,
    @Request() req,
    @Res() res: Response,
  ) {
    const normalized = (format || 'markdown').toLowerCase();
    if (normalized !== 'markdown' && normalized !== 'json') {
      throw new BadRequestException('format must be markdown or json');
    }

    const report = await this.scoutingService.getReport(req.user.id, id);
    const exported = this.scoutingService.exportReport(
      report,
      normalized as 'markdown' | 'json',
    );

    res.setHeader('Content-Type', exported.contentType);
    res.setHeader('Content-Disposition', `attachment; filename="${exported.filename}"`);
    res.send(exported.body);
  }
}
