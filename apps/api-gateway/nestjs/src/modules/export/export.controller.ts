import {
  Controller,
  Get,
  Post,
  Param,
  Query,
  Body,
  UseGuards,
  Request,
  Res,
  HttpCode,
  HttpStatus,
} from '@nestjs/common';
import { Response } from 'express';
import {
  ApiTags,
  ApiOperation,
  ApiResponse,
  ApiBearerAuth,
  ApiQuery,
} from '@nestjs/swagger';
import { ExportService } from './export.service';
import { MlProxyService } from '../ml-proxy/ml-proxy.service';
import { JwtAuthGuard } from '../auth/guards/auth.guards';
import {
  CreateExportDto,
  ExportQueryDto,
  ExportResponseDto,
  BulkExportAnalysesDto,
} from './dto/export.dto';

@ApiTags('Export')
@Controller('export')
@UseGuards(JwtAuthGuard)
@ApiBearerAuth()
export class ExportController {
  constructor(
    private readonly exportService: ExportService,
    private readonly mlProxy: MlProxyService,
  ) {}

  @Post('analysis/:analysisId')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ summary: 'Export analysis via ML core (frontend alias)' })
  async exportAnalysisById(
    @Param('analysisId') analysisId: string,
    @Body() body: { format?: string },
    @Request() req,
    @Res() res: Response,
  ) {
    await this.exportService.assertAnalysisAccess(analysisId, req.user.id);
    const format = body?.format ?? 'csv';
    const path = `/export/analysis/${analysisId}`;

    if (format === 'csv') {
      await this.mlProxy.proxyPostStream(path, { format }, res);
      return;
    }

    if (format === 'pdf') {
      try {
        const mlData = (await this.mlProxy.post(path, { format })) as Record<string, unknown>;
        const summary = (mlData?.summary ?? mlData) as Record<string, unknown>;
        const isPlaceholder =
          mlData?.format === 'pdf_placeholder' ||
          typeof mlData?.message === 'string';

        if (!isPlaceholder && mlData && !mlData.format) {
          res.json(mlData);
          return;
        }

        const pdf = await this.exportService.buildAnalysisPdfBuffer(
          analysisId,
          req.user?.id,
          summary,
        );
        res.setHeader('Content-Type', 'application/pdf');
        res.setHeader(
          'Content-Disposition',
          `attachment; filename=analysis_${analysisId}.pdf`,
        );
        res.send(pdf);
        return;
      } catch {
        const pdf = await this.exportService.buildAnalysisPdfBuffer(
          analysisId,
          req.user?.id,
        );
        res.setHeader('Content-Type', 'application/pdf');
        res.setHeader(
          'Content-Disposition',
          `attachment; filename=analysis_${analysisId}.pdf`,
        );
        res.send(pdf);
        return;
      }
    }

    if (format === 'markdown') {
      let mlSummary: Record<string, unknown> | undefined;
      try {
        mlSummary = (await this.mlProxy.post(path, { format: 'json' })) as Record<
          string,
          unknown
        >;
      } catch {
        mlSummary = undefined;
      }

      const result = await this.exportService.buildAnalysisMarkdown(
        analysisId,
        req.user?.id,
        mlSummary,
      );
      res.setHeader('Content-Type', 'text/markdown; charset=utf-8');
      res.setHeader(
        'Content-Disposition',
        `attachment; filename=analysis_${analysisId}.md`,
      );
      res.setHeader('X-Export-Metadata', JSON.stringify(result.metadata));
      res.send(result.content);
      return;
    }

    const data = await this.mlProxy.post(path, { format });
    res.json(data);
  }

  @Get('analysis/:analysisId/clips')
  @ApiOperation({ summary: 'Get clip timestamps via ML core (frontend alias)' })
  async getAnalysisClips(@Param('analysisId') analysisId: string, @Request() req) {
    await this.exportService.assertAnalysisAccess(analysisId, req.user.id);
    return this.mlProxy.get(`/export/analysis/${analysisId}/clips`);
  }

  @Post('analysis')
  @HttpCode(HttpStatus.CREATED)
  @ApiOperation({ summary: 'Export analysis data' })
  @ApiResponse({ status: 201, description: 'Export created successfully' })
  async exportAnalysis(
    @Body() createExportDto: CreateExportDto,
    @Request() req,
  ) {
    return {
      message: 'Export created successfully',
      data: await this.exportService.create(createExportDto, req.user.id),
    };
  }

  @Post('team-data')
  @HttpCode(HttpStatus.CREATED)
  @ApiOperation({ summary: 'Export team data' })
  @ApiResponse({ status: 201, description: 'Export created successfully' })
  async exportTeamData(
    @Body() createExportDto: CreateExportDto,
    @Request() req,
  ) {
    return {
      message: 'Export created successfully',
      data: await this.exportService.create(createExportDto, req.user.id),
    };
  }

  @Post('analyses')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ summary: 'Bulk export analyses as zip or combined markdown' })
  @ApiResponse({ status: 200, description: 'Bulk export file streamed' })
  async bulkExportAnalyses(
    @Body() body: BulkExportAnalysesDto,
    @Request() req,
    @Res() res: Response,
  ) {
    await this.exportService.bulkExportAnalyses(body.ids, body.format, req.user.id, res);
  }

  @Get()
  @ApiOperation({ summary: 'Get all exports for the authenticated user' })
  @ApiQuery({ name: 'skip', required: false, type: Number })
  @ApiQuery({ name: 'limit', required: false, type: Number })
  @ApiQuery({ name: 'status', required: false, enum: ['pending', 'processing', 'completed', 'failed'] })
  @ApiQuery({ name: 'exportType', required: false, enum: ['analysis', 'team_data', 'player_stats', 'multiple_analyses'] })
  @ApiResponse({ status: 200, description: 'Exports retrieved successfully' })
  async findAll(@Request() req, @Query() query: ExportQueryDto) {
    return await this.exportService.findAll(req.user.id, query);
  }

  @Get('formats')
  @ApiOperation({ summary: 'Get available export formats' })
  @ApiResponse({ status: 200, description: 'Formats retrieved successfully' })
  async getFormats() {
    return {
      formats: ['json', 'csv', 'pdf', 'markdown'],
      exportTypes: ['analysis', 'team_data', 'player_stats', 'multiple_analyses'],
    };
  }

  @Get('schedule')
  @ApiOperation({ summary: 'Get export schedule (future feature)' })
  @ApiResponse({ status: 200, description: 'Schedule retrieved successfully' })
  async getSchedule() {
    return {
      message: 'Scheduled exports feature coming soon',
      schedules: [],
    };
  }

  @Post('schedule')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ summary: 'Create export schedule (stub — pro tier)' })
  @ApiResponse({ status: 200, description: 'Schedule acknowledged' })
  async createSchedule(@Body() body: Record<string, unknown>) {
    return {
      message: 'Scheduled exports feature coming soon',
      schedules: [],
      requested: body ?? {},
    };
  }

  @Get('download/:fileName')
  @ApiOperation({ summary: 'Download export file' })
  @ApiResponse({ status: 200, description: 'File downloaded successfully' })
  @ApiResponse({ status: 404, description: 'File not found' })
  async download(
    @Param('fileName') fileName: string,
    @Request() req,
    @Res() res: Response,
  ) {
    const filePath = await this.exportService.getDownloadPath(fileName, req.user.id);
    return res.download(filePath);
  }

  @Get(':id')
  @ApiOperation({ summary: 'Get export by ID' })
  @ApiResponse({ status: 200, description: 'Export retrieved successfully' })
  @ApiResponse({ status: 404, description: 'Export not found' })
  async findOne(@Param('id') id: string, @Request() req) {
    return {
      data: await this.exportService.findOne(id, req.user.id),
    };
  }
}

