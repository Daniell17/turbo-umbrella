import {
  Injectable,
  NotFoundException,
  BadRequestException,
  Logger,
  HttpException,
  HttpStatus,
} from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { HttpService } from '@nestjs/axios';
import { firstValueFrom } from 'rxjs';
import { PrismaService } from '../../common/prisma/prisma.service';
import {
  CreateAnalysisDto,
  UpdateAnalysisDto,
  AnalysisQueryDto,
  AnalysisStatus,
} from './dto/analysis.dto';
import * as fs from 'fs/promises';
import * as path from 'path';
import FormData from 'form-data';

@Injectable()
export class AnalysisService {
  private readonly logger = new Logger(AnalysisService.name);
  private readonly pythonApiUrl: string;
  private readonly pythonApiTimeout: number;
  private readonly uploadDir: string;

  constructor(
    private prisma: PrismaService,
    private httpService: HttpService,
    private configService: ConfigService,
  ) {
    this.pythonApiUrl = this.configService.get<string>('pythonApi.url');
    this.pythonApiTimeout = this.configService.get<number>('pythonApi.timeout');
    this.uploadDir = this.configService.get<string>('upload.uploadDir') || './uploads';
    this.ensureUploadDir();
  }

  private async ensureUploadDir() {
    try {
      await fs.mkdir(this.uploadDir, { recursive: true });
    } catch (error) {
      this.logger.error(`Failed to create upload directory: ${error.message}`);
    }
  }

  async create(
    createAnalysisDto: CreateAnalysisDto,
    userId: string,
    videoFile?: Express.Multer.File,
  ) {
    let videoFilePath: string | null = null;

    if (videoFile) {
      const fileExtension = path.extname(videoFile.originalname);
      const fileName = `${Date.now()}-${Math.random().toString(36).substring(7)}${fileExtension}`;
      videoFilePath = path.join(this.uploadDir, fileName);

      try {
        await fs.writeFile(videoFilePath, videoFile.buffer);
        this.logger.log(`Video file saved: ${videoFilePath}`);
      } catch (error) {
        this.logger.error(`Failed to save video file: ${error.message}`);
        throw new BadRequestException('Failed to save video file');
      }
    }

    const analysis = await this.prisma.analysis.create({
      data: {
        title: createAnalysisDto.title,
        description: createAnalysisDto.description,
        userId,
        teamId: createAnalysisDto.teamId,
        videoFilePath,
        status: AnalysisStatus.PENDING,
        progress: 0,
        isPublic: createAnalysisDto.isPublic || false,
      },
      include: {
        user: {
          select: {
            id: true,
            email: true,
            username: true,
            firstName: true,
            lastName: true,
          },
        },
        team: {
          select: {
            id: true,
            name: true,
            league: true,
            country: true,
          },
        },
      },
    });

    if (videoFile && videoFilePath) {
      this.processAnalysisAsync(analysis.id, videoFilePath);
    }

    return analysis;
  }

  private async processAnalysisAsync(analysisId: string, videoFilePath: string) {
    try {
      await this.prisma.analysis.update({
        where: { id: analysisId },
        data: {
          status: AnalysisStatus.PROCESSING,
          progress: 10,
        },
      });

      const videoBuffer = await fs.readFile(videoFilePath);
      const formData = new FormData();
      formData.append('video', videoBuffer, {
        filename: path.basename(videoFilePath),
        contentType: 'video/mp4',
      });
      formData.append('analysis_id', analysisId);

      this.logger.log(`Sending analysis request to Python API: ${this.pythonApiUrl}/analyze`);

      const response = await firstValueFrom(
        this.httpService.post(`${this.pythonApiUrl}/analyze`, formData, {
          headers: formData.getHeaders(),
          timeout: this.pythonApiTimeout,
        }),
      );

      await this.handleAnalysisResponse(analysisId, response.data);
    } catch (error) {
      this.logger.error(`Analysis processing failed: ${error.message}`, error.stack);
      await this.handleAnalysisError(analysisId, videoFilePath, error);
    }
  }

  private async handleAnalysisResponse(analysisId: string, responseData: any) {
    try {
      const results = responseData.results || responseData;
      const insights = responseData.insights || [];
      const progress = responseData.progress || 100;

      await this.prisma.$transaction(async (tx) => {
        await tx.analysis.update({
          where: { id: analysisId },
          data: {
            status: AnalysisStatus.COMPLETED,
            progress: 100,
            results: results,
            analysisMetadata: {
              processingTime: responseData.processing_time,
              modelVersion: responseData.model_version,
              timestamp: new Date().toISOString(),
            },
            completedAt: new Date(),
          },
        });

        if (insights && insights.length > 0) {
          await Promise.all(
            insights.map((insight: any) =>
              tx.tacticalInsight.create({
                data: {
                  analysisId,
                  insightType: insight.type || 'general',
                  title: insight.title,
                  description: insight.description,
                  confidenceLevel: insight.confidence || 'medium',
                  supportingData: insight.data,
                  recommendations: insight.recommendations,
                },
              }),
            ),
          );
        }
      });

      this.logger.log(`Analysis ${analysisId} completed successfully`);
    } catch (error) {
      this.logger.error(`Failed to save analysis results: ${error.message}`);
      throw error;
    }
  }

  private async handleAnalysisError(
    analysisId: string,
    videoFilePath: string,
    error: any,
  ) {
    try {
      await this.prisma.analysis.update({
        where: { id: analysisId },
        data: {
          status: AnalysisStatus.FAILED,
          progress: 0,
          results: {
            error: error.message,
            timestamp: new Date().toISOString(),
          },
        },
      });

      if (videoFilePath) {
        try {
          await fs.unlink(videoFilePath);
          this.logger.log(`Cleaned up failed analysis video: ${videoFilePath}`);
        } catch (unlinkError) {
          this.logger.warn(`Failed to delete video file: ${unlinkError.message}`);
        }
      }
    } catch (updateError) {
      this.logger.error(`Failed to update analysis error status: ${updateError.message}`);
    }
  }

  async findAll(userId: string, query: AnalysisQueryDto) {
    const where: any = {
      userId,
    };

    if (query.search) {
      where.OR = [
        { title: { contains: query.search, mode: 'insensitive' } },
        { description: { contains: query.search, mode: 'insensitive' } },
      ];
    }

    if (query.status) {
      where.status = query.status;
    }

    if (query.teamId) {
      where.teamId = query.teamId;
    }

    const [analyses, total] = await Promise.all([
      this.prisma.analysis.findMany({
        where,
        include: {
          team: {
            select: {
              id: true,
              name: true,
              league: true,
            },
          },
          _count: {
            select: {
              insights: true,
              predictions: true,
              comments: true,
            },
          },
        },
        orderBy: { createdAt: 'desc' },
        skip: query.skip || 0,
        take: query.limit || 10,
      }),
      this.prisma.analysis.count({ where }),
    ]);

    return {
      analyses: analyses.map((analysis) => ({
        ...analysis,
        insightsCount: analysis._count.insights,
        predictionsCount: analysis._count.predictions,
        commentsCount: analysis._count.comments,
        _count: undefined,
      })),
      total,
      skip: query.skip || 0,
      limit: query.limit || 10,
      hasMore: (query.skip || 0) + (query.limit || 10) < total,
    };
  }

  async findOne(id: string, userId: string) {
    const analysis = await this.prisma.analysis.findFirst({
      where: {
        id,
        OR: [
          { userId },
          { isPublic: true },
        ],
      },
      include: {
        user: {
          select: {
            id: true,
            email: true,
            username: true,
            firstName: true,
            lastName: true,
          },
        },
        team: {
          select: {
            id: true,
            name: true,
            league: true,
            country: true,
          },
        },
        insights: {
          orderBy: { createdAt: 'desc' },
        },
        predictions: {
          orderBy: { createdAt: 'desc' },
        },
        comments: {
          include: {
            user: {
              select: {
                id: true,
                username: true,
                firstName: true,
                lastName: true,
              },
            },
          },
          orderBy: { createdAt: 'desc' },
        },
      },
    });

    if (!analysis) {
      throw new NotFoundException('Analysis not found');
    }

    return analysis;
  }

  async update(id: string, updateAnalysisDto: UpdateAnalysisDto, userId: string) {
    const analysis = await this.prisma.analysis.findFirst({
      where: { id, userId },
    });

    if (!analysis) {
      throw new NotFoundException('Analysis not found');
    }

    const updated = await this.prisma.analysis.update({
      where: { id },
      data: {
        ...updateAnalysisDto,
        updatedAt: new Date(),
      },
      include: {
        user: {
          select: {
            id: true,
            email: true,
            username: true,
          },
        },
        team: {
          select: {
            id: true,
            name: true,
          },
        },
      },
    });

    return updated;
  }

  async remove(id: string, userId: string) {
    const analysis = await this.prisma.analysis.findFirst({
      where: { id, userId },
    });

    if (!analysis) {
      throw new NotFoundException('Analysis not found');
    }

    if (analysis.videoFilePath) {
      try {
        await fs.unlink(analysis.videoFilePath);
      } catch (error) {
        this.logger.warn(`Failed to delete video file: ${error.message}`);
      }
    }

    await this.prisma.analysis.delete({
      where: { id },
    });

    return { message: 'Analysis deleted successfully' };
  }

  async getStatus(id: string, userId: string) {
    const analysis = await this.prisma.analysis.findFirst({
      where: { id, userId },
      select: {
        id: true,
        status: true,
        progress: true,
        createdAt: true,
        updatedAt: true,
        completedAt: true,
      },
    });

    if (!analysis) {
      throw new NotFoundException('Analysis not found');
    }

    return analysis;
  }

  async pollStatus(id: string, userId: string) {
    return this.getStatus(id, userId);
  }
}

