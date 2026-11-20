import {
  Injectable,
  NotFoundException,
  BadRequestException,
  Logger,
  HttpException,
  HttpStatus,
  ForbiddenException,
} from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { PythonClientService } from '../../shared/integrations/python-client/python-client.service';
import { PrismaService } from '../../common/prisma/prisma.service';
import {
  CreateAnalysisDto,
  UpdateAnalysisDto,
  UpdateAnalysisTagsDto,
  BatchUpdateAnalysisTagsDto,
  AnalysisQueryDto,
  AnalysisStatus,
  AnalysisSort,
} from './dto/analysis.dto';
import * as fs from 'fs/promises';
import * as fsSync from 'fs';
import * as path from 'path';
import { randomBytes } from 'crypto';
import FormData from 'form-data';
import { AnalysisGateway } from '../websocket/analysis.gateway';
import { AnalysisMarkersService } from './analysis-markers.service';
import { StorageService } from '../../common/storage/storage.service';

@Injectable()
export class AnalysisService {
  private readonly logger = new Logger(AnalysisService.name);
  private readonly uploadDir: string;

  constructor(
    private prisma: PrismaService,
    private readonly python: PythonClientService,
    private configService: ConfigService,
    private readonly analysisGateway: AnalysisGateway,
    private readonly markersService: AnalysisMarkersService,
    private readonly storage: StorageService,
  ) {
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

  private resolveSortOrder(sort?: AnalysisSort) {
    switch (sort) {
      case AnalysisSort.OLDEST:
        return { createdAt: 'asc' as const };
      case AnalysisSort.TITLE:
        return { title: 'asc' as const };
      case AnalysisSort.STATUS:
        return { status: 'asc' as const };
      case AnalysisSort.UPDATED:
        return { updatedAt: 'desc' as const };
      case AnalysisSort.NEWEST:
      default:
        return { createdAt: 'desc' as const };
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

      try {
        const stored = await this.storage.upload(videoFile.buffer, {
          key: path.join('analysis-videos', fileName),
          contentType: videoFile.mimetype,
          folder: 'analysis-videos',
        });
        videoFilePath = stored.path;
        this.logger.log(`Video file saved via StorageService: ${videoFilePath}`);
      } catch (error) {
        this.logger.error(`Failed to save video file: ${error.message}`);
        throw new BadRequestException('Failed to save video file');
      }
    }

    if (createAnalysisDto.organizationId) {
      const membership = await this.prisma.organizationMember.findUnique({
        where: {
          organizationId_userId: {
            organizationId: createAnalysisDto.organizationId,
            userId,
          },
        },
      });
      if (!membership) {
        throw new ForbiddenException('Not a member of the specified organization');
      }
    }

    const analysis = await this.prisma.analysis.create({
      data: {
        title: createAnalysisDto.title,
        description: createAnalysisDto.description,
        userId,
        teamId: createAnalysisDto.teamId,
        organizationId: createAnalysisDto.organizationId || null,
        videoFilePath,
        status: AnalysisStatus.PENDING,
        progress: 0,
        isPublic: createAnalysisDto.isPublic || false,
        template: createAnalysisDto.template?.trim() || null,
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
        organization: {
          select: {
            id: true,
            name: true,
            slug: true,
          },
        },
      },
    });

    if (videoFile && videoFilePath) {
      this.emitProgress(analysis.id, AnalysisStatus.PENDING, 5, 'upload', 'Video uploaded');
      this.processAnalysisAsync(analysis.id, videoFilePath);
    }

    return analysis;
  }

  private emitProgress(
    analysisId: string,
    status: AnalysisStatus,
    progress: number,
    stage: 'upload' | 'processing' | 'complete' | 'failed',
    message?: string,
  ) {
    this.analysisGateway.emitAnalysisProgress(analysisId, {
      analysisId,
      status,
      progress,
      stage,
      message,
    });
  }

  private async processAnalysisAsync(
    analysisId: string,
    videoFilePath: string,
    options?: { deleteVideoOnFailure?: boolean },
  ) {
    try {
      const mlHealth = await this.python.checkHealth();
      if (!mlHealth.reachable) {
        throw new Error(
          'ML core is unavailable. Video analysis cannot run until the service is restored.',
        );
      }

      await this.prisma.analysis.update({
        where: { id: analysisId },
        data: {
          status: AnalysisStatus.PROCESSING,
          progress: 10,
        },
      });
      this.emitProgress(analysisId, AnalysisStatus.PROCESSING, 10, 'processing', 'Analysis started');

      const videoBuffer = await fs.readFile(videoFilePath);
      const formData = new FormData();
      formData.append('video', videoBuffer, {
        filename: path.basename(videoFilePath),
        contentType: 'video/mp4',
      });
      formData.append('analysis_id', analysisId);

      this.logger.log(`Sending analysis request to Python API: /analyze`);
      this.emitProgress(
        analysisId,
        AnalysisStatus.PROCESSING,
        40,
        'processing',
        'Sending video to ML service',
      );

      // /analyze returns 202 quickly; durable client status lives on Prisma Analysis.
      // Python still keeps mid-job progress in process memory — we poll and mirror it here.
      await this.python.postFormData('/analyze', formData, {
        timeout: this.python.getAnalysisTimeout(),
      });

      const responseData = await this.pollPythonAnalysisUntilDone(analysisId);

      this.emitProgress(
        analysisId,
        AnalysisStatus.PROCESSING,
        80,
        'processing',
        'Saving analysis results',
      );

      await this.handleAnalysisResponse(analysisId, responseData);
    } catch (error) {
      this.logger.error(`Analysis processing failed: ${error.message}`, error.stack);
      await this.handleAnalysisError(
        analysisId,
        videoFilePath,
        error,
        options?.deleteVideoOnFailure !== false,
      );
    }
  }

  /**
   * Poll ML /analysis/:id/status and mirror progress onto Prisma.
   * Limitation: fine-grained progress still originates from Python in-memory job state
   * until complete; Prisma is the durable source of truth for Nest/frontend clients.
   */
  private async pollPythonAnalysisUntilDone(analysisId: string): Promise<Record<string, unknown>> {
    const deadline = Date.now() + this.python.getAnalysisTimeout();
    const pollMs = 2000;

    while (Date.now() < deadline) {
      let statusPayload: {
        status?: string;
        progress?: number;
        error?: string;
      } = {};
      try {
        statusPayload = await this.python.get(`/analysis/${analysisId}/status`);
      } catch {
        // Status endpoint may 404 briefly after enqueue
      }

      const status = String(statusPayload.status ?? '').toLowerCase();
      const progress = Math.min(
        99,
        Math.max(10, Number(statusPayload.progress ?? 50)),
      );

      if (status === 'failed') {
        throw new Error(statusPayload.error || 'ML analysis failed');
      }

      if (status === 'completed') {
        const results = await this.python.get<Record<string, unknown>>(
          `/analysis/${analysisId}`,
        );
        return results ?? {};
      }

      if (status === 'processing' || status === 'queued') {
        await this.prisma.analysis.update({
          where: { id: analysisId },
          data: { status: AnalysisStatus.PROCESSING, progress },
        });
        this.emitProgress(
          analysisId,
          AnalysisStatus.PROCESSING,
          progress,
          'processing',
          `ML progress ${progress}%`,
        );
      }

      await new Promise((resolve) => setTimeout(resolve, pollMs));
    }

    throw new Error('Timed out waiting for ML analysis to complete');
  }

  private extractProvenance(responseData: Record<string, unknown>): Record<string, string | number | boolean | object | null> {
    const meta =
      (responseData.analysisMetadata as Record<string, unknown> | undefined) ||
      (responseData.analysis_metadata as Record<string, unknown> | undefined) ||
      (responseData.metadata as Record<string, unknown> | undefined) ||
      {};
    const modulesAvailable =
      responseData.modules_available ??
      meta.modules_available ??
      responseData.modulesAvailable;

    const processingTime =
      responseData.processing_time ??
      responseData.processingTime ??
      meta.processing_time ??
      meta.processingTime;
    const modelVersion =
      responseData.modelVersion ??
      responseData.model_version ??
      meta.modelVersion ??
      meta.model_version;
    const confidence = responseData.confidence ?? meta.confidence;

    return {
      processingTime:
        typeof processingTime === 'number' || typeof processingTime === 'string'
          ? processingTime
          : null,
      modelVersion: typeof modelVersion === 'string' ? modelVersion : null,
      confidence: typeof confidence === 'number' ? confidence : null,
      degraded: Boolean(
        responseData.degraded ??
          responseData.degraded_mode ??
          meta.degraded ??
          meta.degraded_mode,
      ),
      mock: Boolean(responseData.mock ?? meta.mock),
      modules_available:
        modulesAvailable && typeof modulesAvailable === 'object'
          ? (modulesAvailable as object)
          : {},
      timestamp: new Date().toISOString(),
    };
  }

  private async handleAnalysisResponse(analysisId: string, responseData: any) {
    try {
      const results = responseData.results || responseData;
      const insights = responseData.insights || [];
      const thumbnailPath = await this.resolveThumbnailPath(analysisId, responseData, insights);
      const provenance = this.extractProvenance(
        (responseData && typeof responseData === 'object' ? responseData : {}) as Record<
          string,
          unknown
        >,
      );

      await this.prisma.$transaction(async (tx) => {
        await tx.analysis.update({
          where: { id: analysisId },
          data: {
            status: AnalysisStatus.COMPLETED,
            progress: 100,
            results: results,
            thumbnailPath,
            analysisMetadata: provenance,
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

      this.emitProgress(analysisId, AnalysisStatus.COMPLETED, 100, 'complete', 'Analysis complete');
      this.analysisGateway.emitAnalysisCompleted(analysisId, {
        progress: 100,
        thumbnailPath,
        degraded: provenance.degraded,
        mock: provenance.mock,
        modelVersion: provenance.modelVersion,
      });
      this.logger.log(`Analysis ${analysisId} completed successfully`);
    } catch (error) {
      this.logger.error(`Failed to save analysis results: ${error.message}`);
      throw error;
    }
  }

  private async resolveThumbnailPath(
    analysisId: string,
    responseData: unknown,
    insights: unknown[],
  ): Promise<string | null> {
    const remoteImage =
      this.findFirstInsightImage(insights) ??
      this.findFirstInsightImage((responseData as { results?: unknown })?.results) ??
      this.findFirstInsightImage(responseData);

    if (remoteImage) {
      return remoteImage;
    }

    try {
      const thumbDir = path.join(this.uploadDir, 'thumbnails');
      await fs.mkdir(thumbDir, { recursive: true });
      const thumbPath = path.join(thumbDir, `${analysisId}.svg`);
      const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="320" height="180" viewBox="0 0 320 180"><rect width="320" height="180" fill="#111827"/><rect x="120" y="55" width="80" height="50" rx="6" fill="#1f2937" stroke="#374151"/><polygon points="150,70 150,90 168,80" fill="#9ca3af"/><text x="160" y="130" text-anchor="middle" fill="#9ca3af" font-family="sans-serif" font-size="12">Analysis Preview</text></svg>`;
      await fs.writeFile(thumbPath, svg, 'utf8');
      return thumbPath;
    } catch (error) {
      this.logger.warn(`Failed to write thumbnail placeholder: ${(error as Error).message}`);
      return null;
    }
  }

  private findFirstInsightImage(data: unknown): string | null {
    if (!data) {
      return null;
    }

    if (Array.isArray(data)) {
      for (const item of data) {
        const found = this.findFirstInsightImage(item);
        if (found) {
          return found;
        }
      }
      return null;
    }

    if (typeof data === 'object') {
      const record = data as Record<string, unknown>;
      for (const key of ['image_url', 'imageUrl', 'thumbnail_url', 'thumbnailUrl', 'frame_url']) {
        const value = record[key];
        if (typeof value === 'string' && value.trim()) {
          return value.trim();
        }
      }

      for (const value of Object.values(record)) {
        const found = this.findFirstInsightImage(value);
        if (found) {
          return found;
        }
      }
    }

    return null;
  }

  private async notifyAnalysisFailed(analysisId: string, message?: string) {
    try {
      const row = await this.prisma.analysis.findUnique({
        where: { id: analysisId },
        select: { userId: true, title: true },
      });
      if (!row?.userId) return;
      const recent = await this.prisma.notification.findMany({
        where: { userId: row.userId, type: 'analysis_failed' },
        orderBy: { createdAt: 'desc' },
        take: 20,
      });
      const already = recent.some((note) => {
        const data = note.data as { analysisId?: string } | null;
        return data?.analysisId === analysisId;
      });
      if (already) return;
      const detail = (message || 'The video could not be processed.').slice(0, 280);
      await this.prisma.notification.create({
        data: {
          userId: row.userId,
          type: 'analysis_failed',
          title: 'Analysis failed',
          message: `${row.title || 'Your analysis'} failed. ${detail}`,
          data: { analysisId },
        },
      });
    } catch (notifyError) {
      const text = notifyError instanceof Error ? notifyError.message : String(notifyError);
      this.logger.warn(`Could not store analysis failure notification: ${text}`);
    }
  }

  private async handleAnalysisError(
    analysisId: string,
    videoFilePath: string,
    error: any,
    deleteVideoOnFailure = true,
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
      this.analysisGateway.emitAnalysisFailed(analysisId, error.message);
      await this.notifyAnalysisFailed(analysisId, error?.message);

      if (videoFilePath && deleteVideoOnFailure) {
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

    if (query.tag) {
      where.tags = {
        array_contains: query.tag,
      };
    }

    const orderBy = this.resolveSortOrder(query.sort);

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
        orderBy,
        skip: query.skip || 0,
        take: query.limit || 10,
      }),
      this.prisma.analysis.count({ where }),
    ]);

    return {
      analyses: analyses.map((analysis) => ({
        ...analysis,
        tags: this.normalizeTags(analysis.tags),
        thumbnailPath: analysis.thumbnailPath,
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

  private extractReportMetrics(
    results: unknown,
    metadata: unknown,
    counts: { insights: number; predictions: number; comments: number },
  ) {
    const data = (results ?? {}) as Record<string, unknown>;
    const meta = (metadata ?? {}) as Record<string, unknown>;
    const basic = (data.basic_analysis ?? data.basicAnalysis ?? {}) as Record<string, unknown>;
    const summary = (basic.summary ?? data.summary ?? {}) as Record<string, unknown>;

    return {
      insights_count: counts.insights,
      predictions_count: counts.predictions,
      comments_count: counts.comments,
      event_count: Number(summary.total_events ?? summary.events ?? data.event_count ?? 0) || undefined,
      pass_count: Number(summary.passes ?? summary.pass_count ?? 0) || undefined,
      shot_count: Number(summary.shots ?? summary.shot_count ?? 0) || undefined,
      processing_time_ms: meta.processingTime
        ? Number(meta.processingTime)
        : meta.processing_time_ms
          ? Number(meta.processing_time_ms)
          : undefined,
    };
  }

  async getReports(
    userId: string,
    query: { from?: string; to?: string; status?: string; skip?: number; limit?: number },
  ) {
    const where: Record<string, unknown> = { userId };

    if (query.status) {
      where.status = query.status;
    }

    if (query.from || query.to) {
      const createdAt: Record<string, Date> = {};
      if (query.from) {
        const from = new Date(query.from);
        if (!Number.isNaN(from.getTime())) {
          createdAt.gte = from;
        }
      }
      if (query.to) {
        const to = new Date(query.to);
        if (!Number.isNaN(to.getTime())) {
          to.setHours(23, 59, 59, 999);
          createdAt.lte = to;
        }
      }
      if (Object.keys(createdAt).length > 0) {
        where.createdAt = createdAt;
      }
    }

    const skip = query.skip ?? 0;
    const limit = Math.min(Math.max(query.limit ?? 20, 1), 100);

    const [analyses, total, statusGroups] = await Promise.all([
      this.prisma.analysis.findMany({
        where,
        include: {
          team: {
            select: { id: true, name: true, league: true },
          },
          _count: {
            select: { insights: true, predictions: true, comments: true },
          },
        },
        orderBy: { completedAt: 'desc' },
        skip,
        take: limit,
      }),
      this.prisma.analysis.count({ where }),
      this.prisma.analysis.groupBy({
        by: ['status'],
        where: { userId, ...(query.from || query.to ? { createdAt: where.createdAt } : {}) },
        _count: { status: true },
      }),
    ]);

    const statusCounts = Object.fromEntries(
      statusGroups.map((g) => [g.status, g._count.status]),
    );

    const processingTimes = analyses
      .map((a) => {
        const meta = (a.analysisMetadata ?? {}) as Record<string, unknown>;
        const ms = meta.processingTime ?? meta.processing_time_ms;
        return ms ? Number(ms) : null;
      })
      .filter((v): v is number => v != null && Number.isFinite(v));

    const summary = {
      total,
      completed: statusCounts.completed ?? 0,
      failed: statusCounts.failed ?? 0,
      processing: (statusCounts.processing ?? 0) + (statusCounts.pending ?? 0),
      avg_processing_time_ms:
        processingTimes.length > 0
          ? Math.round(processingTimes.reduce((a, b) => a + b, 0) / processingTimes.length)
          : null,
    };

    const reports = analyses.map((analysis) => ({
      id: analysis.id,
      title: analysis.title,
      description: analysis.description,
      status: analysis.status,
      thumbnailPath: analysis.thumbnailPath,
      team: analysis.team,
      created_at: analysis.createdAt.toISOString(),
      completed_at: analysis.completedAt?.toISOString() ?? null,
      metrics: this.extractReportMetrics(
        analysis.results,
        analysis.analysisMetadata,
        analysis._count,
      ),
    }));

    return {
      reports,
      summary,
      skip,
      limit,
      hasMore: skip + limit < total,
    };
  }

  async compareAnalyses(ids: string[], userId: string) {
    if (ids.length !== 2) {
      throw new BadRequestException('Exactly 2 analysis IDs are required for comparison');
    }

    const uniqueIds = [...new Set(ids)];
    if (uniqueIds.length !== 2) {
      throw new BadRequestException('Analysis IDs must be distinct');
    }

    const analyses = await this.prisma.analysis.findMany({
      where: {
        id: { in: uniqueIds },
        userId,
      },
      include: {
        team: {
          select: { id: true, name: true, league: true },
        },
        _count: {
          select: { insights: true, predictions: true, comments: true },
        },
      },
    });

    if (analyses.length !== 2) {
      const foundIds = new Set(analyses.map((a) => a.id));
      const missing = uniqueIds.filter((id) => !foundIds.has(id));
      throw new NotFoundException(`Analysis not found or not owned: ${missing.join(', ')}`);
    }

    const ordered = uniqueIds.map((id) => analyses.find((a) => a.id === id)!);
    const snapshots = ordered.map((analysis) => ({
      id: analysis.id,
      title: analysis.title,
      status: analysis.status,
      team: analysis.team,
      created_at: analysis.createdAt.toISOString(),
      completed_at: analysis.completedAt?.toISOString() ?? null,
      metrics: this.extractReportMetrics(
        analysis.results,
        analysis.analysisMetadata,
        analysis._count,
      ),
    }));

    const [left, right] = snapshots;
    const metricKeys = new Set([
      ...Object.keys(left.metrics),
      ...Object.keys(right.metrics),
    ]);

    const diff: Record<string, { left: number | undefined; right: number | undefined; delta: number | null }> = {};
    for (const key of metricKeys) {
      const leftVal = left.metrics[key as keyof typeof left.metrics];
      const rightVal = right.metrics[key as keyof typeof right.metrics];
      const leftNum = typeof leftVal === 'number' ? leftVal : undefined;
      const rightNum = typeof rightVal === 'number' ? rightVal : undefined;
      diff[key] = {
        left: leftNum,
        right: rightNum,
        delta:
          leftNum != null && rightNum != null
            ? Math.round((rightNum - leftNum) * 100) / 100
            : null,
      };
    }

    return {
      analyses: snapshots,
      diff,
    };
  }

  async findOne(id: string, userId: string) {
    const analysis = await this.prisma.analysis.findFirst({
      where: {
        id,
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

    const meta = (analysis.analysisMetadata ?? {}) as Record<string, unknown>;
    const results = (analysis.results ?? {}) as Record<string, unknown>;
    const storedError = typeof results.error === 'string' ? results.error : null;
    return {
      ...analysis,
      tags: this.normalizeTags(analysis.tags),
      // Provenance flattened for clients (also kept under analysisMetadata)
      modelVersion: meta.modelVersion ?? meta.model_version ?? null,
      confidence: meta.confidence ?? null,
      degraded: Boolean(meta.degraded ?? meta.degraded_mode),
      mock: Boolean(meta.mock),
      modules_available: meta.modules_available ?? meta.modulesAvailable ?? {},
      error_message: storedError,
    };
  }

  async updateTags(id: string, dto: UpdateAnalysisTagsDto, userId: string) {
    const analysis = await this.prisma.analysis.findFirst({
      where: { id, userId },
    });

    if (!analysis) {
      throw new NotFoundException('Analysis not found');
    }

    const tags = [
      ...new Set(
        dto.tags
          .map((tag) => tag.trim().toLowerCase())
          .filter(Boolean),
      ),
    ];

    const updated = await this.prisma.analysis.update({
      where: { id },
      data: {
        tags,
        updatedAt: new Date(),
      },
    });

    return {
      ...updated,
      tags: this.normalizeTags(updated.tags),
    };
  }

  private normalizeTags(value: unknown): string[] {
    if (!Array.isArray(value)) {
      return [];
    }
    return value.filter((tag): tag is string => typeof tag === 'string');
  }

  private sanitizeTagList(tags: string[] | undefined): string[] {
    if (!tags?.length) {
      return [];
    }
    return [
      ...new Set(
        tags
          .map((tag) => tag.trim().toLowerCase())
          .filter(Boolean),
      ),
    ];
  }

  async batchUpdateTags(
    dto: BatchUpdateAnalysisTagsDto,
    userId: string,
  ) {
    const addTags = this.sanitizeTagList(dto.addTags);
    const removeTags = new Set(this.sanitizeTagList(dto.removeTags));

    if (addTags.length === 0 && removeTags.size === 0) {
      throw new BadRequestException('At least one of addTags or removeTags is required');
    }

    const uniqueIds = [...new Set(dto.ids)];
    const owned = await this.prisma.analysis.findMany({
      where: { id: { in: uniqueIds }, userId },
      select: { id: true, tags: true },
    });

    const ownedIds = new Set(owned.map((a) => a.id));
    const notFound = uniqueIds.filter((id) => !ownedIds.has(id));

    const updated: Array<{ id: string; tags: string[] }> = [];

    for (const analysis of owned) {
      const current = new Set(this.normalizeTags(analysis.tags));
      for (const tag of removeTags) {
        current.delete(tag);
      }
      for (const tag of addTags) {
        current.add(tag);
      }
      const tags = [...current];

      const row = await this.prisma.analysis.update({
        where: { id: analysis.id },
        data: { tags, updatedAt: new Date() },
        select: { id: true, tags: true },
      });

      updated.push({
        id: row.id,
        tags: this.normalizeTags(row.tags),
      });
    }

    return {
      message: 'Batch tag update completed',
      updated,
      notFound,
    };
  }

  async getPopularTags(userId: string, limit = 20) {
    const take = Math.min(Math.max(limit, 1), 100);
    const analyses = await this.prisma.analysis.findMany({
      where: { userId },
      select: { tags: true },
    });

    const counts = new Map<string, number>();
    for (const analysis of analyses) {
      for (const tag of this.normalizeTags(analysis.tags)) {
        const normalized = tag.trim().toLowerCase();
        if (!normalized) continue;
        counts.set(normalized, (counts.get(normalized) ?? 0) + 1);
      }
    }

    const tags = [...counts.entries()]
      .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))
      .slice(0, take)
      .map(([tag, count]) => ({ tag, count }));

    return {
      tags,
      total: counts.size,
    };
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

    await this.deleteAnalysisRecord(analysis);

    return { message: 'Analysis deleted successfully' };
  }

  async batchRemove(ids: string[], userId: string) {
    if (!ids?.length) {
      throw new BadRequestException('ids array is required');
    }

    const uniqueIds = [...new Set(ids)];
    const owned = await this.prisma.analysis.findMany({
      where: { id: { in: uniqueIds }, userId },
      select: { id: true, videoFilePath: true },
    });

    const ownedIds = new Set(owned.map((a) => a.id));
    const notFound = uniqueIds.filter((id) => !ownedIds.has(id));

    for (const analysis of owned) {
      await this.deleteAnalysisRecord(analysis);
    }

    return {
      message: 'Batch delete completed',
      deleted: owned.map((a) => a.id),
      notFound,
    };
  }

  private async deleteAnalysisRecord(analysis: { id: string; videoFilePath: string | null }) {
    if (analysis.videoFilePath) {
      try {
        await fs.unlink(analysis.videoFilePath);
      } catch (error) {
        this.logger.warn(`Failed to delete video file: ${error.message}`);
      }
    }

    await this.prisma.analysis.delete({
      where: { id: analysis.id },
    });
  }

  async getStatus(id: string, userId: string) {
    // Durable status is Prisma Analysis — not Python in-memory job store.
    const analysis = await this.prisma.analysis.findFirst({
      where: {
        id,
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
      select: {
        id: true,
        status: true,
        progress: true,
        createdAt: true,
        updatedAt: true,
        completedAt: true,
        analysisMetadata: true,
      },
    });

    if (!analysis) {
      throw new NotFoundException('Analysis not found');
    }

    const meta = (analysis.analysisMetadata ?? {}) as Record<string, unknown>;
    const { analysisMetadata: _meta, ...rest } = analysis;
    return {
      ...rest,
      degraded: Boolean(meta.degraded ?? meta.degraded_mode),
      mock: Boolean(meta.mock),
      modelVersion: meta.modelVersion ?? meta.model_version ?? null,
      confidence: meta.confidence ?? null,
    };
  }

  async pollStatus(id: string, userId: string) {
    return this.getStatus(id, userId);
  }

  async getVideoStream(id: string, userId: string, rangeHeader?: string) {
    const { resolvedPath, contentType, fileName } = await this.resolveVideoFile(id, userId);
    const stat = await fs.stat(resolvedPath);
    const fileSize = stat.size;

    if (!rangeHeader) {
      return {
        statusCode: 200,
        stream: fsSync.createReadStream(resolvedPath),
        contentType,
        fileName,
        contentLength: fileSize,
        contentRange: undefined as string | undefined,
      };
    }

    const match = /^bytes=(\d*)-(\d*)$/.exec(rangeHeader.trim());
    if (!match) {
      throw new BadRequestException('Invalid Range header');
    }

    const start = match[1] ? parseInt(match[1], 10) : 0;
    const end = match[2] ? parseInt(match[2], 10) : fileSize - 1;

    if (Number.isNaN(start) || Number.isNaN(end) || start > end || start >= fileSize) {
      throw new BadRequestException('Invalid Range header');
    }

    const clampedEnd = Math.min(end, fileSize - 1);
    const chunkSize = clampedEnd - start + 1;

    return {
      statusCode: 206,
      stream: fsSync.createReadStream(resolvedPath, { start, end: clampedEnd }),
      contentType,
      fileName,
      contentLength: chunkSize,
      contentRange: `bytes ${start}-${clampedEnd}/${fileSize}`,
    };
  }

  async getThumbnail(id: string, userId: string) {
    const analysis = await this.prisma.analysis.findFirst({
      where: {
        id,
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
      select: {
        id: true,
        thumbnailPath: true,
      },
    });

    if (!analysis) {
      throw new NotFoundException('Analysis not found');
    }

    if (!analysis.thumbnailPath) {
      throw new NotFoundException('No thumbnail for this analysis');
    }

    if (/^https?:\/\//i.test(analysis.thumbnailPath)) {
      return { type: 'redirect' as const, url: analysis.thumbnailPath };
    }

    const resolvedPath = path.resolve(analysis.thumbnailPath);
    const uploadRoot = path.resolve(this.uploadDir);
    if (!resolvedPath.startsWith(uploadRoot)) {
      throw new BadRequestException('Invalid thumbnail path');
    }

    try {
      await fs.access(resolvedPath);
    } catch {
      throw new NotFoundException('Thumbnail file not found on disk');
    }

    const ext = path.extname(resolvedPath).toLowerCase();
    const mimeTypes: Record<string, string> = {
      '.svg': 'image/svg+xml',
      '.png': 'image/png',
      '.jpg': 'image/jpeg',
      '.jpeg': 'image/jpeg',
      '.webp': 'image/webp',
      '.gif': 'image/gif',
    };

    return {
      type: 'file' as const,
      path: resolvedPath,
      contentType: mimeTypes[ext] || 'application/octet-stream',
      fileName: path.basename(resolvedPath),
    };
  }

  private async resolveVideoFile(id: string, userId: string) {
    const analysis = await this.prisma.analysis.findFirst({
      where: {
        id,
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
      select: {
        id: true,
        videoFilePath: true,
      },
    });

    if (!analysis) {
      throw new NotFoundException('Analysis not found');
    }

    if (!analysis.videoFilePath) {
      throw new NotFoundException('No video uploaded for this analysis');
    }

    const resolvedPath = path.resolve(analysis.videoFilePath);
    const uploadRoot = path.resolve(this.uploadDir);
    if (!resolvedPath.startsWith(uploadRoot)) {
      throw new BadRequestException('Invalid video path');
    }

    try {
      await fs.access(resolvedPath);
    } catch {
      throw new NotFoundException('Video file not found on disk');
    }

    const ext = path.extname(resolvedPath).toLowerCase();
    const mimeTypes: Record<string, string> = {
      '.mp4': 'video/mp4',
      '.webm': 'video/webm',
      '.mov': 'video/quicktime',
      '.avi': 'video/x-msvideo',
      '.mkv': 'video/x-matroska',
    };

    return {
      resolvedPath,
      contentType: mimeTypes[ext] || 'application/octet-stream',
      fileName: path.basename(resolvedPath),
    };
  }

  async createShareLink(
    analysisId: string,
    userId: string,
    options?: { expires_in_days?: number },
  ) {
    const analysis = await this.prisma.analysis.findFirst({
      where: { id: analysisId, userId },
      select: { id: true, title: true, status: true },
    });

    if (!analysis) {
      throw new NotFoundException('Analysis not found');
    }

    const expiresInDays = options?.expires_in_days ?? 30;
    const expiresAt = new Date();
    expiresAt.setDate(expiresAt.getDate() + expiresInDays);

    const token = randomBytes(24).toString('base64url');
    const shareLink = await this.prisma.analysisShareLink.create({
      data: {
        analysisId,
        token,
        createdBy: userId,
        expiresAt,
      },
    });

    const apiPrefix = this.configService.get<string>('apiPrefix') || 'api/v1';
    const publicBase =
      this.configService.get<string>('qstash.callbackBaseUrl') ||
      process.env.PUBLIC_API_URL ||
      `http://localhost:${this.configService.get<number>('port') || 3001}`;
    const path = `/${apiPrefix}/analyses/shared/${token}`;

    return {
      token: shareLink.token,
      url: `${publicBase.replace(/\/$/, '')}${path}`,
      expires_at: shareLink.expiresAt?.toISOString() ?? null,
      read_only: true,
    };
  }

  async getSharedByToken(token: string) {
    const shareLink = await this.prisma.analysisShareLink.findUnique({
      where: { token },
      include: {
        analysis: {
          include: {
            user: {
              select: {
                id: true,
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
          },
        },
      },
    });

    if (!shareLink || shareLink.revokedAt) {
      throw new NotFoundException('Shared analysis not found');
    }

    if (shareLink.expiresAt && shareLink.expiresAt < new Date()) {
      throw new ForbiddenException('Share link has expired');
    }

    const { analysis } = shareLink;
    return {
      id: analysis.id,
      title: analysis.title,
      description: analysis.description,
      status: analysis.status,
      progress: analysis.progress,
      results: analysis.results,
      analysis_metadata: analysis.analysisMetadata,
      completed_at: analysis.completedAt?.toISOString() ?? null,
      created_at: analysis.createdAt.toISOString(),
      user: analysis.user,
      team: analysis.team,
      insights: analysis.insights,
      predictions: analysis.predictions,
      read_only: true,
    };
  }

  async listShareLinks(analysisId: string, userId: string) {
    const analysis = await this.prisma.analysis.findFirst({
      where: { id: analysisId, userId },
      select: { id: true },
    });

    if (!analysis) {
      throw new NotFoundException('Analysis not found');
    }

    const now = new Date();
    const links = await this.prisma.analysisShareLink.findMany({
      where: {
        analysisId,
        revokedAt: null,
        OR: [{ expiresAt: null }, { expiresAt: { gt: now } }],
      },
      orderBy: { createdAt: 'desc' },
    });

    const apiPrefix = this.configService.get<string>('apiPrefix') || 'api/v1';
    const publicBase =
      this.configService.get<string>('qstash.callbackBaseUrl') ||
      process.env.PUBLIC_API_URL ||
      `http://localhost:${this.configService.get<number>('port') || 3001}`;

    return links.map((link) => ({
      id: link.id,
      token: link.token,
      url: `${publicBase.replace(/\/$/, '')}/${apiPrefix}/analyses/shared/${link.token}`,
      expires_at: link.expiresAt?.toISOString() ?? null,
      created_at: link.createdAt.toISOString(),
      read_only: true,
    }));
  }

  async revokeShareLink(analysisId: string, shareId: string, userId: string) {
    const analysis = await this.prisma.analysis.findFirst({
      where: { id: analysisId, userId },
      select: { id: true },
    });

    if (!analysis) {
      throw new NotFoundException('Analysis not found');
    }

    const link = await this.prisma.analysisShareLink.findFirst({
      where: { id: shareId, analysisId },
    });

    if (!link || link.revokedAt) {
      throw new NotFoundException('Share link not found');
    }

    await this.prisma.analysisShareLink.update({
      where: { id: shareId },
      data: { revokedAt: new Date() },
    });

    return { revoked: true, id: shareId };
  }

  async reprocess(analysisId: string, userId: string) {
    const analysis = await this.prisma.analysis.findFirst({
      where: { id: analysisId, userId },
      select: { id: true, videoFilePath: true, status: true },
    });

    if (!analysis) {
      throw new NotFoundException('Analysis not found');
    }

    if (!analysis.videoFilePath) {
      throw new BadRequestException('No video uploaded for this analysis');
    }

    if (analysis.status === AnalysisStatus.PROCESSING) {
      throw new BadRequestException('Analysis is already processing');
    }

    const resolvedPath = path.resolve(analysis.videoFilePath);
    try {
      await fs.access(resolvedPath);
    } catch {
      throw new NotFoundException('Video file not found on disk');
    }

    await this.prisma.$transaction([
      this.prisma.tacticalInsight.deleteMany({ where: { analysisId } }),
      this.prisma.analysis.update({
        where: { id: analysisId },
        data: {
          status: AnalysisStatus.PENDING,
          progress: 0,
          results: null,
          thumbnailPath: null,
          completedAt: null,
        },
      }),
    ]);

    this.emitProgress(analysisId, AnalysisStatus.PENDING, 5, 'upload', 'Reprocess queued');
    this.processAnalysisAsync(analysisId, resolvedPath, { deleteVideoOnFailure: false });

    return {
      id: analysisId,
      status: AnalysisStatus.PENDING,
      message: 'Re-analysis started',
    };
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

  async getMarkers(analysisId: string, userId: string) {
    await this.assertAnalysisAccess(analysisId, userId);
    return this.markersService.getMarkers(analysisId);
  }

  async testWebhook(analysisId: string, userId: string, payload: Record<string, unknown>) {
    await this.assertAnalysisAccess(analysisId, userId);

    this.logger.log(
      `Webhook test received for analysis ${analysisId}: ${JSON.stringify(payload)}`,
    );

    return {
      accepted: true,
      analysis_id: analysisId,
      registered: false,
      message: 'Webhook test logged; delivery integrations not yet configured',
      received_at: new Date().toISOString(),
      payload_keys: Object.keys(payload ?? {}),
    };
  }
}

