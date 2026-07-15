import { Body, Controller, Delete, Get, HttpCode, HttpStatus, Param, Post, Query, Request, Res, UseGuards } from '@nestjs/common';
import { ApiBearerAuth, ApiOperation, ApiQuery, ApiTags } from '@nestjs/swagger';
import { Response } from 'express';
import { JwtAuthGuard } from '../auth/guards/auth.guards';
import { TrainingService } from './training.service';
import { DRILL_LIBRARY } from './drills';
import { parseOptionalInt } from '../../common/utils/parse-optional-int';

@ApiTags('Training')
@Controller('training')
@UseGuards(JwtAuthGuard)
@ApiBearerAuth()
export class TrainingController {
  constructor(private readonly trainingService: TrainingService) {}

  @Post('generate')
  @ApiOperation({ summary: 'Generate training session from focus area' })
  async generate(
    @Request() req,
    @Body()
    body: {
      focus: string;
      squad_size?: number;
      duration_minutes?: number;
      intensity?: string;
      analysis_id?: string;
    },
  ) {
    return this.trainingService.generate(req.user.id, body);
  }

  @Get('drills')
  @ApiOperation({ summary: 'Full drill catalog for training session builder' })
  listDrills() {
    return { drills: DRILL_LIBRARY, total: DRILL_LIBRARY.length };
  }

  @Get('sessions')
  @ApiOperation({ summary: 'List training sessions with pagination and filters' })
  @ApiQuery({ name: 'skip', required: false, type: Number })
  @ApiQuery({ name: 'limit', required: false, type: Number })
  @ApiQuery({ name: 'focus', required: false, description: 'Filter by focus area (partial match)' })
  @ApiQuery({ name: 'intensity', required: false, enum: ['low', 'medium', 'high'] })
  @ApiQuery({ name: 'analysis_id', required: false, description: 'Filter sessions linked to an analysis' })
  async listSessions(
    @Request() req,
    @Query('skip') skipRaw?: string,
    @Query('limit') limitRaw?: string,
    @Query('focus') focus?: string,
    @Query('intensity') intensity?: string,
    @Query('analysis_id') analysis_id?: string,
  ) {
    const result = await this.trainingService.listSessions(req.user.id, {
      skip: parseOptionalInt(skipRaw, 0, { min: 0 }),
      limit: parseOptionalInt(limitRaw, 20, { min: 1, max: 100 }),
      focus,
      intensity,
      analysis_id,
    });
    return {
      sessions: result.data,
      total: result.total,
      skip: result.skip,
      limit: result.limit,
      hasMore: result.hasMore,
    };
  }

  @Get('sessions/:id/export')
  @ApiOperation({ summary: 'Export training session as JSON or markdown' })
  @ApiQuery({ name: 'format', required: false, enum: ['json', 'markdown'] })
  async exportSession(
    @Param('id') id: string,
    @Query('format') format: string,
    @Request() req,
    @Res() res: Response,
  ) {
    const fmt = format === 'markdown' ? 'markdown' : 'json';
    const result = await this.trainingService.exportSession(id, req.user.id, fmt);

    if (fmt === 'markdown') {
      res.setHeader('Content-Type', 'text/markdown; charset=utf-8');
      res.setHeader('Content-Disposition', `attachment; filename=training_${id}.md`);
      res.send(result.content);
      return;
    }

    res.json(result);
  }

  @Get('sessions/:id')
  @ApiOperation({ summary: 'Get a persisted training session by ID' })
  async getSession(@Param('id') id: string, @Request() req) {
    const session = await this.trainingService.getSession(id, req.user.id);
    return {
      id: session.id,
      focus: session.focus,
      duration_minutes: session.durationMinutes,
      intensity: session.intensity,
      exercises: session.exercises,
      coaching_points: session.coachingPoints,
      analysis_id: session.analysisId,
      created_at: session.createdAt.toISOString(),
    };
  }

  @Delete('sessions/:id')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ summary: 'Delete a training session' })
  async deleteSession(@Param('id') id: string, @Request() req) {
    return this.trainingService.deleteSession(id, req.user.id);
  }
}
