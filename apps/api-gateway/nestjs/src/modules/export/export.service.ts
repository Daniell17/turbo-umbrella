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
} from './dto/export.dto';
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
}

