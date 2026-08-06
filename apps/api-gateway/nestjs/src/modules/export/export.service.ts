import {
  Injectable,
  NotFoundException,
  BadRequestException,
  Logger,
} from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { PrismaService } from '../../common/prisma/prisma.service';
import {
  CreateExportDto,
  ExportQueryDto,
  ExportType,
  ExportFormat,
  ExportStatus,
  BulkExportFormat,
} from './dto/export.dto';
import archiver from 'archiver';
import { Response } from 'express';
import * as fs from 'fs/promises';
import * as fsSync from 'fs';
import * as path from 'path';
import * as csvWriter from 'csv-writer';
import PDFDocument from 'pdfkit';

@Injectable()
export class ExportService {
  private readonly logger = new Logger(ExportService.name);
  private readonly uploadDir: string;
  private readonly baseUrl: string;

  constructor(
    private prisma: PrismaService,
    private configService: ConfigService,
  ) {
    this.uploadDir = this.configService.get<string>('upload.uploadDir') || './uploads';
    this.baseUrl = this.configService.get<string>('BASE_URL') || 'http://localhost:3000';
    this.ensureExportDir();
  }

  private async ensureExportDir() {
    const exportDir = path.join(this.uploadDir, 'exports');
    try {
      await fs.mkdir(exportDir, { recursive: true });
    } catch (error) {
      this.logger.error(`Failed to create export directory: ${error.message}`);
    }
  }

  async assertAnalysisAccess(analysisId: string, userId: string) {
    const analysis = await this.prisma.analysis.findFirst({
      where: {
        id: analysisId,
        OR: [
          { userId },
          { isPublic: true },
          {
            collaborators: {
              some: {
                userId,
                status: 'accepted',
              },
            },
          },
        ],
      },
      select: { id: true },
    });

    if (!analysis) {
      throw new NotFoundException('Analysis not found');
    }
  }

  async create(createExportDto: CreateExportDto, userId: string) {
    const exportRecord = await this.prisma.dataExport.create({
      data: {
        userId,
        exportType: createExportDto.exportType,
        format: createExportDto.format,
        status: ExportStatus.PENDING,
        parameters: {
          analysisIds: createExportDto.analysisIds,
          teamId: createExportDto.teamId,
          playerId: createExportDto.playerId,
          ...createExportDto.parameters,
        },
      },
    });

    this.processExportAsync(exportRecord.id, createExportDto, userId);

    return exportRecord;
  }

  private async processExportAsync(
    exportId: string,
    exportDto: CreateExportDto,
    userId: string,
  ) {
    try {
      await this.prisma.dataExport.update({
        where: { id: exportId },
        data: {
          status: ExportStatus.PROCESSING,
        },
      });

      let filePath: string;
      let fileUrl: string;

      switch (exportDto.exportType) {
        case ExportType.ANALYSIS:
          filePath = await this.exportAnalysis(
            exportDto.analysisIds?.[0] || '',
            exportDto.format,
            userId,
          );
          break;
        case ExportType.MULTIPLE_ANALYSES:
          filePath = await this.exportMultipleAnalyses(
            exportDto.analysisIds || [],
            exportDto.format,
            userId,
          );
          break;
        case ExportType.TEAM_DATA:
          filePath = await this.exportTeamData(
            exportDto.teamId || '',
            exportDto.format,
            userId,
          );
          break;
        case ExportType.PLAYER_STATS:
          filePath = await this.exportPlayerStats(
            exportDto.playerId || '',
            exportDto.format,
            userId,
          );
          break;
        default:
          throw new BadRequestException('Invalid export type');
      }

      fileUrl = `${this.baseUrl}/api/v1/export/download/${path.basename(filePath)}`;

      await this.prisma.dataExport.update({
        where: { id: exportId },
        data: {
          status: ExportStatus.COMPLETED,
          fileUrl,
          completedAt: new Date(),
        },
      });

      this.logger.log(`Export ${exportId} completed: ${filePath}`);
    } catch (error) {
      this.logger.error(`Export processing failed: ${error.message}`, error.stack);
      await this.prisma.dataExport.update({
        where: { id: exportId },
        data: {
          status: ExportStatus.FAILED,
          parameters: {
            error: error.message,
            ...exportDto.parameters,
          },
        },
      });
    }
  }

  private async exportAnalysis(
    analysisId: string,
    format: ExportFormat,
    userId: string,
  ): Promise<string> {
    const analysis = await this.prisma.analysis.findFirst({
      where: {
        id: analysisId,
        userId,
      },
      include: {
        insights: true,
        predictions: true,
        team: true,
      },
    });

    if (!analysis) {
      throw new NotFoundException('Analysis not found');
    }

    const fileName = `analysis-${analysisId}-${Date.now()}.${format}`;
    const filePath = path.join(this.uploadDir, 'exports', fileName);

    switch (format) {
      case ExportFormat.JSON:
        await fs.writeFile(filePath, JSON.stringify(analysis, null, 2));
        break;
      case ExportFormat.CSV:
        await this.exportAnalysisToCSV(analysis, filePath);
        break;
      case ExportFormat.PDF:
        await this.exportAnalysisToPDF(analysis, filePath);
        break;
      case ExportFormat.MARKDOWN: {
        const md = await this.buildAnalysisMarkdown(analysisId, userId);
        await fs.writeFile(filePath, md.content);
        break;
      }
      default:
        throw new BadRequestException(`Format ${format} not supported for analysis export`);
    }

    return filePath;
  }

  private async exportMultipleAnalyses(
    analysisIds: string[],
    format: ExportFormat,
    userId: string,
  ): Promise<string> {
    const analyses = await this.prisma.analysis.findMany({
      where: {
        id: { in: analysisIds },
        userId,
      },
      include: {
        insights: true,
        predictions: true,
        team: true,
      },
    });

    const fileName = `analyses-${Date.now()}.${format}`;
    const filePath = path.join(this.uploadDir, 'exports', fileName);

    switch (format) {
      case ExportFormat.JSON:
        await fs.writeFile(filePath, JSON.stringify(analyses, null, 2));
        break;
      case ExportFormat.CSV:
        await this.exportMultipleAnalysesToCSV(analyses, filePath);
        break;
      default:
        throw new BadRequestException(`Format ${format} not supported for multiple analyses`);
    }

    return filePath;
  }

  private async exportTeamData(
    teamId: string,
    format: ExportFormat,
    userId: string,
  ): Promise<string> {
    const team = await this.prisma.team.findFirst({
      where: {
        id: teamId,
        createdBy: userId,
      },
      include: {
        players: true,
        analyses: {
          include: {
            insights: true,
          },
        },
      },
    });

    if (!team) {
      throw new NotFoundException('Team not found');
    }

    const fileName = `team-${teamId}-${Date.now()}.${format}`;
    const filePath = path.join(this.uploadDir, 'exports', fileName);

    switch (format) {
      case ExportFormat.JSON:
        await fs.writeFile(filePath, JSON.stringify(team, null, 2));
        break;
      case ExportFormat.CSV:
        await this.exportTeamToCSV(team, filePath);
        break;
      default:
        throw new BadRequestException(`Format ${format} not supported for team export`);
    }

    return filePath;
  }

  private async exportPlayerStats(
    playerId: string,
    format: ExportFormat,
    userId: string,
  ): Promise<string> {
    const player = await this.prisma.player.findFirst({
      where: {
        id: playerId,
        team: {
          createdBy: userId,
        },
      },
      include: {
        team: true,
      },
    });

    if (!player) {
      throw new NotFoundException('Player not found');
    }

    const fileName = `player-${playerId}-${Date.now()}.${format}`;
    const filePath = path.join(this.uploadDir, 'exports', fileName);

    switch (format) {
      case ExportFormat.JSON:
        await fs.writeFile(filePath, JSON.stringify(player, null, 2));
        break;
      case ExportFormat.CSV:
        await this.exportPlayerToCSV(player, filePath);
        break;
      default:
        throw new BadRequestException(`Format ${format} not supported for player export`);
    }

    return filePath;
  }

  private async exportAnalysisToCSV(analysis: any, filePath: string) {
    const writer = csvWriter.createObjectCsvWriter({
      path: filePath,
      header: [
        { id: 'id', title: 'ID' },
        { id: 'title', title: 'Title' },
        { id: 'status', title: 'Status' },
        { id: 'progress', title: 'Progress' },
        { id: 'createdAt', title: 'Created At' },
      ],
    });

    await writer.writeRecords([{
      id: analysis.id,
      title: analysis.title,
      status: analysis.status,
      progress: analysis.progress,
      createdAt: analysis.createdAt.toISOString(),
    }]);
  }

  private async exportMultipleAnalysesToCSV(analyses: any[], filePath: string) {
    const writer = csvWriter.createObjectCsvWriter({
      path: filePath,
      header: [
        { id: 'id', title: 'ID' },
        { id: 'title', title: 'Title' },
        { id: 'status', title: 'Status' },
        { id: 'progress', title: 'Progress' },
        { id: 'createdAt', title: 'Created At' },
      ],
    });

    await writer.writeRecords(
      analyses.map((a) => ({
        id: a.id,
        title: a.title,
        status: a.status,
        progress: a.progress,
        createdAt: a.createdAt.toISOString(),
      })),
    );
  }

  private async exportTeamToCSV(team: any, filePath: string) {
    const writer = csvWriter.createObjectCsvWriter({
      path: filePath,
      header: [
        { id: 'id', title: 'ID' },
        { id: 'name', title: 'Name' },
        { id: 'league', title: 'League' },
        { id: 'country', title: 'Country' },
        { id: 'playerCount', title: 'Player Count' },
      ],
    });

    await writer.writeRecords([{
      id: team.id,
      name: team.name,
      league: team.league,
      country: team.country,
      playerCount: team.players?.length || 0,
    }]);
  }

  private async exportPlayerToCSV(player: any, filePath: string) {
    const writer = csvWriter.createObjectCsvWriter({
      path: filePath,
      header: [
        { id: 'id', title: 'ID' },
        { id: 'name', title: 'Name' },
        { id: 'position', title: 'Position' },
        { id: 'jerseyNumber', title: 'Jersey Number' },
        { id: 'team', title: 'Team' },
      ],
    });

    await writer.writeRecords([{
      id: player.id,
      name: player.name,
      position: player.position,
      jerseyNumber: player.jerseyNumber,
      team: player.team?.name || '',
    }]);
  }

  private async exportAnalysisToPDF(analysis: any, filePath: string) {
    return new Promise<void>((resolve, reject) => {
      const doc = new PDFDocument();
      const stream = fsSync.createWriteStream(filePath);
      doc.pipe(stream);

      doc.fontSize(20).text(analysis.title, { align: 'center' });
      doc.moveDown();
      doc.fontSize(12).text(`Status: ${analysis.status}`);
      doc.text(`Progress: ${analysis.progress}%`);
      if (analysis.description) {
        doc.moveDown();
        doc.text(analysis.description);
      }
      if (analysis.results) {
        doc.moveDown();
        doc.fontSize(14).text('Results:');
        doc.fontSize(10).text(JSON.stringify(analysis.results, null, 2));
      }

      doc.end();
      stream.on('finish', resolve);
      stream.on('error', reject);
    });
  }

  async buildAnalysisMarkdown(
    analysisId: string,
    userId?: string,
    mlSummary?: Record<string, unknown>,
  ): Promise<{ format: 'markdown'; content: string; metadata: Record<string, unknown> }> {
    if (userId) {
      await this.assertAnalysisAccess(analysisId, userId);
    }

    const analysis = await this.prisma.analysis.findFirst({
      where: { id: analysisId },
      include: { team: true, insights: true, predictions: true },
    });

    if (!analysis) {
      throw new NotFoundException('Analysis not found');
    }

    const results = (analysis.results as Record<string, unknown>) ?? {};
    const summary = mlSummary ?? results;
    const metrics = this.extractKeyMetrics(summary, results);

    const metadata = {
      analysisId,
      title: analysis.title,
      status: analysis.status,
      progress: analysis.progress,
      team: analysis.team?.name ?? null,
      league: analysis.team?.league ?? null,
      generatedAt: new Date().toISOString(),
      metrics,
      insightCount: analysis.insights?.length ?? 0,
      predictionCount: analysis.predictions?.length ?? 0,
    };

    const lines = [
      '---',
      `analysis_id: ${analysisId}`,
      `title: ${analysis.title}`,
      `status: ${analysis.status}`,
      `progress: ${analysis.progress}`,
      `team: ${metadata.team ?? 'n/a'}`,
      `league: ${metadata.league ?? 'n/a'}`,
      `generated_at: ${metadata.generatedAt}`,
      '---',
      '',
      `# ${analysis.title}`,
      '',
      `- **Status:** ${analysis.status}`,
      `- **Progress:** ${analysis.progress}%`,
      `- **Team:** ${metadata.team ?? 'n/a'}`,
      `- **League:** ${metadata.league ?? 'n/a'}`,
      `- **Generated:** ${metadata.generatedAt}`,
    ];

    if (analysis.description) {
      lines.push('', '## Description', '', analysis.description);
    }

    if (Object.keys(metrics).length > 0) {
      lines.push('', '## Key metrics', '');
      for (const [key, value] of Object.entries(metrics)) {
        lines.push(`- **${key}:** ${value}`);
      }
    }

    if (analysis.insights?.length) {
      lines.push('', '## Tactical insights', '');
      for (const insight of analysis.insights.slice(0, 20)) {
        lines.push(`### ${insight.title}`);
        if (insight.description) lines.push(insight.description);
        lines.push('');
      }
    }

    if (summary && Object.keys(summary).length > 0) {
      lines.push('', '## Analysis summary', '', '```json', JSON.stringify(summary, null, 2), '```');
    }

    return { format: 'markdown', content: lines.join('\n'), metadata };
  }

  private extractKeyMetrics(
    summary: Record<string, unknown>,
    results: Record<string, unknown>,
  ): Record<string, string | number> {
    const metrics: Record<string, string | number> = {};
    const candidates = [
      'xg',
      'xG',
      'possession',
      'pass_accuracy',
      'passAccuracy',
      'shots',
      'shots_on_target',
      'shotsOnTarget',
      'pressing_intensity',
      'pressingIntensity',
      'defensive_line_height',
      'defensiveLineHeight',
    ];

    for (const key of candidates) {
      const fromSummary = summary[key];
      const fromResults = results[key];
      const value = fromSummary ?? fromResults;
      if (value != null && (typeof value === 'string' || typeof value === 'number')) {
        metrics[key] = value;
      }
    }

    const nested = (summary.metrics ?? results.metrics) as Record<string, unknown> | undefined;
    if (nested && typeof nested === 'object') {
      for (const [key, value] of Object.entries(nested)) {
        if (value != null && (typeof value === 'string' || typeof value === 'number')) {
          metrics[key] = value;
        }
      }
    }

    return metrics;
  }

  async buildAnalysisPdfBuffer(
    analysisId: string,
    userId?: string,
    mlSummary?: Record<string, unknown>,
  ): Promise<Buffer> {
    if (userId) {
      await this.assertAnalysisAccess(analysisId, userId);
    }

    const analysis = await this.prisma.analysis.findFirst({ where: { id: analysisId } });

    const title = analysis?.title ?? `Analysis ${analysisId}`;
    const status = analysis?.status ?? 'unknown';
    const summary = mlSummary ?? (analysis?.results as Record<string, unknown>) ?? {};

    return new Promise<Buffer>((resolve, reject) => {
      const doc = new PDFDocument({ margin: 50 });
      const chunks: Buffer[] = [];
      doc.on('data', (chunk) => chunks.push(chunk));
      doc.on('end', () => resolve(Buffer.concat(chunks)));
      doc.on('error', reject);

      doc.fontSize(20).text(title, { align: 'center' });
      doc.moveDown();
      doc.fontSize(12).text(`Analysis ID: ${analysisId}`);
      doc.text(`Status: ${status}`);
      doc.text(`Generated: ${new Date().toISOString()}`);
      doc.moveDown();
      doc.fontSize(14).text('Summary');
      doc.fontSize(10).text(JSON.stringify(summary, null, 2));
      if (analysis?.description) {
        doc.moveDown();
        doc.fontSize(14).text('Description');
        doc.fontSize(10).text(analysis.description);
      }
      doc.end();
    });
  }

  async findAll(userId: string, query: ExportQueryDto) {
    const where: any = {
      userId,
    };

    if (query.status) {
      where.status = query.status;
    }

    if (query.exportType) {
      where.exportType = query.exportType;
    }

    const [exports, total] = await Promise.all([
      this.prisma.dataExport.findMany({
        where,
        orderBy: { createdAt: 'desc' },
        skip: query.skip || 0,
        take: query.limit || 10,
      }),
      this.prisma.dataExport.count({ where }),
    ]);

    return {
      exports,
      total,
      skip: query.skip || 0,
      limit: query.limit || 10,
      hasMore: (query.skip || 0) + (query.limit || 10) < total,
    };
  }

  async findOne(id: string, userId: string) {
    const exportRecord = await this.prisma.dataExport.findFirst({
      where: {
        id,
        userId,
      },
    });

    if (!exportRecord) {
      throw new NotFoundException('Export not found');
    }

    return exportRecord;
  }

  async getDownloadPath(fileName: string, userId: string): Promise<string> {
    // Sanitize fileName to prevent path traversal
    const sanitized = path.basename(fileName);
    if (sanitized !== fileName) {
      throw new BadRequestException('Invalid file name');
    }
    const filePath = path.join(this.uploadDir, 'exports', sanitized);

    try {
      await fs.access(filePath);
      const exportRecord = await this.prisma.dataExport.findFirst({
        where: {
          fileUrl: { contains: fileName },
          userId,
          status: ExportStatus.COMPLETED,
        },
      });

      if (!exportRecord) {
        throw new NotFoundException('Export file not found or not accessible');
      }

      return filePath;
    } catch (error) {
      throw new NotFoundException('Export file not found');
    }
  }

  async bulkExportAnalyses(
    ids: string[],
    format: BulkExportFormat,
    userId: string,
    res: Response,
  ) {
    const uniqueIds = [...new Set(ids)];
    const analyses = await this.prisma.analysis.findMany({
      where: {
        id: { in: uniqueIds },
        userId,
      },
      select: { id: true, title: true },
    });

    if (analyses.length !== uniqueIds.length) {
      const found = new Set(analyses.map((a) => a.id));
      const missing = uniqueIds.filter((id) => !found.has(id));
      throw new NotFoundException(`Analyses not found or not owned: ${missing.join(', ')}`);
    }

    const timestamp = Date.now();

    switch (format) {
      case BulkExportFormat.MARKDOWN: {
        const sections = await Promise.all(
          uniqueIds.map((id) => this.buildAnalysisMarkdown(id, userId)),
        );
        const combined = sections.map((section) => section.content).join('\n\n---\n\n');
        res.setHeader('Content-Type', 'text/markdown; charset=utf-8');
        res.setHeader(
          'Content-Disposition',
          `attachment; filename=analyses-${timestamp}.md`,
        );
        res.send(combined);
        return;
      }
      case BulkExportFormat.ZIP: {
        res.setHeader('Content-Type', 'application/zip');
        res.setHeader(
          'Content-Disposition',
          `attachment; filename=analyses-${timestamp}.zip`,
        );

        const archive = archiver('zip', { zlib: { level: 9 } });
        archive.on('error', (error) => {
          throw new BadRequestException(`Failed to create zip archive: ${error.message}`);
        });
        archive.pipe(res);

        for (const id of uniqueIds) {
          const analysis = analyses.find((a) => a.id === id);
          const markdown = await this.buildAnalysisMarkdown(id, userId);
          const safeTitle = (analysis?.title ?? id).replace(/[^\w.-]+/g, '_').slice(0, 80);
          archive.append(markdown.content, { name: `${safeTitle}-${id}.md` });
        }

        await archive.finalize();
        return;
      }
      case BulkExportFormat.JSON: {
        const filePath = await this.exportMultipleAnalyses(
          uniqueIds,
          ExportFormat.JSON,
          userId,
        );
        res.download(filePath);
        return;
      }
      case BulkExportFormat.CSV: {
        const filePath = await this.exportMultipleAnalyses(
          uniqueIds,
          ExportFormat.CSV,
          userId,
        );
        res.download(filePath);
        return;
      }
      default:
        throw new BadRequestException(`Unsupported bulk export format: ${format}`);
    }
  }
}

