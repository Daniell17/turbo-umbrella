import { Controller, Get, Param, Query, Request, Res, UseGuards } from '@nestjs/common';
import { ApiBearerAuth, ApiOperation, ApiQuery, ApiResponse, ApiTags } from '@nestjs/swagger';
import { Response } from 'express';
import { JwtAuthGuard } from '../auth/guards/auth.guards';
import { MlProxyService } from '../ml-proxy/ml-proxy.service';
import { AnalysisMarkersService } from './analysis-markers.service';
import { AnalysisService } from './analysis.service';

@ApiTags('Analysis Results')
@Controller('analyses/:analysisId/results')
@UseGuards(JwtAuthGuard)
@ApiBearerAuth()
export class AnalysisResultsController {
  constructor(
    private readonly ml: MlProxyService,
    private readonly markers: AnalysisMarkersService,
    private readonly analysisService: AnalysisService,
  ) {}

  private async ensureAccess(analysisId: string, userId: string) {
    await this.analysisService.assertAnalysisAccess(analysisId, userId);
  }

  @Get('overview')
  @ApiOperation({
    summary: 'Analysis overview with summary metrics and video insight markers',
  })
  async getOverview(@Param('analysisId') analysisId: string, @Request() req) {
    await this.ensureAccess(analysisId, req.user.id);
    return this.markers.getOverview(analysisId);
  }

  @Get('overview/export')
  @ApiOperation({ summary: 'Export overview metrics as CSV for charting' })
  @ApiQuery({ name: 'format', required: false, enum: ['csv'], description: 'Export format (csv only)' })
  @ApiResponse({ status: 200, description: 'CSV download' })
  async exportOverview(
    @Param('analysisId') analysisId: string,
    @Request() req,
    @Query('format') format: string = 'csv',
    @Res() res: Response,
  ) {
    await this.ensureAccess(analysisId, req.user.id);

    if (format !== 'csv') {
      res.status(400).json({ message: 'Only format=csv is supported' });
      return;
    }

    const csv = await this.markers.buildOverviewCsv(analysisId);
    res.setHeader('Content-Type', 'text/csv; charset=utf-8');
    res.setHeader(
      'Content-Disposition',
      `attachment; filename="analysis-${analysisId}-overview.csv"`,
    );
    res.send(csv);
  }

  @Get('status')
  async getStatus(@Param('analysisId') analysisId: string, @Request() req) {
    await this.ensureAccess(analysisId, req.user.id);
    return this.ml.get(`/analysis/${analysisId}/status`);
  }

  @Get()
  async getAnalysis(@Param('analysisId') analysisId: string, @Request() req) {
    await this.ensureAccess(analysisId, req.user.id);
    return this.ml.get(`/analysis/${analysisId}`);
  }

  @Get('basic-analysis')
  async getBasicAnalysis(@Param('analysisId') analysisId: string, @Request() req) {
    await this.ensureAccess(analysisId, req.user.id);
    return this.ml.get(`/analysis/${analysisId}/basic-analysis`);
  }

  @Get('simple')
  async getSimple(@Param('analysisId') analysisId: string, @Request() req) {
    await this.ensureAccess(analysisId, req.user.id);
    return this.ml.get(`/analysis/${analysisId}/simple`);
  }

  @Get('advanced')
  async getAdvanced(@Param('analysisId') analysisId: string, @Request() req) {
    await this.ensureAccess(analysisId, req.user.id);
    return this.ml.get(`/analysis/${analysisId}/advanced`);
  }

  @Get('intelligence')
  async getIntelligence(@Param('analysisId') analysisId: string, @Request() req) {
    await this.ensureAccess(analysisId, req.user.id);
    return this.ml.get(`/analysis/${analysisId}/intelligence`);
  }

  @Get('timeline')
  async getTimeline(@Param('analysisId') analysisId: string, @Request() req) {
    await this.ensureAccess(analysisId, req.user.id);
    return this.ml.get(`/analysis/${analysisId}/timeline`);
  }

  @Get('narrative')
  async getNarrative(@Param('analysisId') analysisId: string, @Request() req) {
    await this.ensureAccess(analysisId, req.user.id);
    return this.ml.get(`/analysis/${analysisId}/narrative`);
  }

  @Get('tactical-insights')
  async getTacticalInsights(@Param('analysisId') analysisId: string, @Request() req) {
    await this.ensureAccess(analysisId, req.user.id);
    return this.ml.get(`/analysis/${analysisId}/tactical-insights`);
  }

  @Get('performance-metrics')
  async getPerformanceMetrics(@Param('analysisId') analysisId: string, @Request() req) {
    await this.ensureAccess(analysisId, req.user.id);
    return this.ml.get(`/analysis/${analysisId}/performance-metrics`);
  }

  @Get('live-insights')
  async getLiveInsights(@Param('analysisId') analysisId: string, @Request() req) {
    await this.ensureAccess(analysisId, req.user.id);
    return this.ml.get(`/analysis/${analysisId}/live-insights`);
  }

  @Get('real-time-stream')
  async getRealTimeStream(@Param('analysisId') analysisId: string, @Request() req) {
    await this.ensureAccess(analysisId, req.user.id);
    return this.ml.get(`/analysis/${analysisId}/real-time-stream`);
  }

  @Get('all-data')
  async getAllData(@Param('analysisId') analysisId: string, @Request() req) {
    await this.ensureAccess(analysisId, req.user.id);
    return this.ml.get(`/analysis/${analysisId}/all-data`);
  }

  @Get('substitutions/suggest')
  @ApiOperation({
    summary: 'Suggest substitutions for an analysis',
    description:
      'Returns tactical substitution suggestions based on pressing load, xG, and match state. Falls back to basic-analysis heuristics when ML player tracking is unavailable.',
  })
  @ApiQuery({ name: 'minute', required: false, example: 60, description: 'Current match minute' })
  @ApiQuery({ name: 'score_home', required: false, example: 0 })
  @ApiQuery({ name: 'score_away', required: false, example: 0 })
  @ApiResponse({ status: 200, description: 'Substitution suggestions returned' })
  async suggestSubstitutions(
    @Param('analysisId') analysisId: string,
    @Request() req,
    @Query('minute') minute?: string,
    @Query('score_home') scoreHome?: string,
    @Query('score_away') scoreAway?: string,
  ) {
    await this.ensureAccess(analysisId, req.user.id);

    const params = {
      ...(minute ? { minute } : {}),
      ...(scoreHome ? { score_home: scoreHome } : {}),
      ...(scoreAway ? { score_away: scoreAway } : {}),
    };

    const mlResult = await this.ml.getSafe<{
      suggestions?: unknown[];
    } | null>(
      `/analysis/${analysisId}/substitutions/suggest`,
      null,
      params,
    );

    if (mlResult?.suggestions?.length) {
      return mlResult;
    }

    const basic = await this.ml.getSafe<Record<string, unknown>>(
      `/analysis/${analysisId}/basic-analysis`,
      {},
    );
    const pressing = (basic.pressing_intensity ?? {}) as Record<string, number>;
    const xg = (basic.expected_goals ?? {}) as Record<string, number>;
    const parsedMinute = minute ? parseInt(minute, 10) : 60;
    const homeScore = scoreHome ? parseInt(scoreHome, 10) : 0;
    const awayScore = scoreAway ? parseInt(scoreAway, 10) : 0;

    return {
      analysis_id: analysisId,
      suggestions: [
        {
          minute: parsedMinute,
          team: 'home',
          out: 'wide_attacker',
          in: 'impact_substitute',
          reason: `Fallback from basic analysis (pressing ${Math.round((pressing.team1_pressing ?? 0.5) * 100)}%, xG ${Number(xg.team1 ?? xg.home ?? 0).toFixed(1)})`,
          confidence: 0.5,
          tactical_impact: 'Refresh wide areas based on aggregate metrics',
        },
      ],
      score: { home: homeScore, away: awayScore },
      source: 'basic_analysis_fallback',
      degraded_mode: true,
    };
  }
}
