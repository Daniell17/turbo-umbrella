import {
  Controller,
  Get,
  Post,
  Put,
  Patch,
  Delete,
  Body,
  Param,
  Query,
  UseGuards,
  Request,
  UseInterceptors,
  HttpCode,
  HttpStatus,
  Res,
  Headers,
} from '@nestjs/common';
import { Response } from 'express';
import * as fsSync from 'fs';
import {
  ApiTags,
  ApiOperation,
  ApiResponse,
  ApiBearerAuth,
  ApiQuery,
  ApiConsumes,
  ApiBody,
} from '@nestjs/swagger';
import { AnalysisService } from './analysis.service';
import { AnalysisUploadInterceptor } from './analysis-upload.interceptor';
import { CollaborationService } from '../collaboration/collaboration.service';
import { JwtAuthGuard } from '../auth/guards/auth.guards';
import { parseOptionalInt } from '../../common/utils/parse-optional-int';
import {
  CreateAnalysisDto,
  UpdateAnalysisDto,
  AnalysisQueryDto,
  AnalysisResponseDto,
  BatchDeleteAnalysesDto,
  BatchUpdateAnalysisTagsDto,
  PopularTagsQueryDto,
  ShareAnalysisDto,
  UpdateAnalysisTagsDto,
} from './dto/analysis.dto';

@ApiTags('Analysis')
@Controller('analyses')
@UseGuards(JwtAuthGuard)
@ApiBearerAuth()
export class AnalysisController {
  constructor(
    private readonly analysisService: AnalysisService,
    private readonly collaborationService: CollaborationService,
  ) {}

  @Post()
  @HttpCode(HttpStatus.CREATED)
  @UseInterceptors(AnalysisUploadInterceptor)
  @ApiConsumes('multipart/form-data')
  @ApiOperation({ summary: 'Create a new analysis' })
  @ApiBody({
    schema: {
      type: 'object',
      properties: {
        title: { type: 'string' },
        description: { type: 'string' },
        teamId: { type: 'string', format: 'uuid' },
        isPublic: { type: 'boolean' },
        template: { type: 'string', description: 'Analysis template identifier' },
        video: {
          type: 'string',
          format: 'binary',
        },
      },
    },
  })
  @ApiResponse({ status: 201, description: 'Analysis created successfully' })
  @ApiResponse({ status: 400, description: 'Bad request' })
  @ApiResponse({ status: 413, description: 'Video file too large' })
  @ApiResponse({ status: 415, description: 'Unsupported video MIME type' })
  async create(
    @Request() req,
    @Body() createAnalysisDto: CreateAnalysisDto,
  ) {
    const video = req.file as Express.Multer.File | undefined;
    return {
      message: 'Analysis created successfully',
      data: await this.analysisService.create(createAnalysisDto, req.user.id, video),
    };
  }

  @Get()
  @ApiOperation({ summary: 'Get all analyses for the authenticated user' })
  @ApiQuery({ name: 'skip', required: false, type: Number })
  @ApiQuery({ name: 'limit', required: false, type: Number })
  @ApiQuery({ name: 'search', required: false, type: String })
  @ApiQuery({ name: 'status', required: false, enum: ['pending', 'processing', 'completed', 'failed'] })
  @ApiQuery({ name: 'teamId', required: false, type: String })
  @ApiQuery({ name: 'tag', required: false, type: String, description: 'Filter by tag' })
  @ApiResponse({ status: 200, description: 'Analyses retrieved successfully' })
  async findAll(@Request() req, @Query() query: AnalysisQueryDto) {
    return await this.analysisService.findAll(req.user.id, query);
  }

  @Get('reports')
  @ApiOperation({ summary: 'Aggregated analysis reports for the reports tab' })
  @ApiQuery({ name: 'from', required: false, description: 'ISO date — filter created on or after' })
  @ApiQuery({ name: 'to', required: false, description: 'ISO date — filter created on or before' })
  @ApiQuery({ name: 'status', required: false, enum: ['pending', 'processing', 'completed', 'failed'] })
  @ApiQuery({ name: 'skip', required: false, type: Number })
  @ApiQuery({ name: 'limit', required: false, type: Number })
  @ApiResponse({ status: 200, description: 'Reports list with summary metrics' })
  async getReports(
    @Request() req,
    @Query('from') from?: string,
    @Query('to') to?: string,
    @Query('status') status?: string,
    @Query('skip') skipRaw?: string,
    @Query('limit') limitRaw?: string,
  ) {
    return await this.analysisService.getReports(req.user.id, {
      from,
      to,
      status,
      skip: parseOptionalInt(skipRaw, 0, { min: 0 }),
      limit: parseOptionalInt(limitRaw, 20, { min: 1, max: 100 }),
    });
  }

  @Post('batch-delete')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ summary: 'Bulk delete analyses owned by the authenticated user' })
  @ApiResponse({ status: 200, description: 'Batch delete completed' })
  async batchDelete(@Body() body: BatchDeleteAnalysesDto, @Request() req) {
    return await this.analysisService.batchRemove(body.ids, req.user.id);
  }

  @Post('batch-tags')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ summary: 'Bulk add or remove tags on multiple analyses' })
  @ApiResponse({ status: 200, description: 'Batch tag update completed' })
  async batchTags(@Body() body: BatchUpdateAnalysisTagsDto, @Request() req) {
    return await this.analysisService.batchUpdateTags(body, req.user.id);
  }

  @Get('tags/popular')
  @ApiOperation({ summary: 'Popular tags with usage counts for the library UI' })
  @ApiQuery({ name: 'limit', required: false, type: Number, description: 'Max tags to return (default 20)' })
  @ApiResponse({ status: 200, description: 'Popular tags retrieved' })
  async popularTags(
    @Request() req,
    @Query() query: PopularTagsQueryDto,
  ) {
    return await this.analysisService.getPopularTags(req.user.id, query.limit);
  }

  @Get('compare')
  @ApiOperation({ summary: 'Compare two analyses side-by-side with metrics diff' })
  @ApiQuery({ name: 'ids', required: true, description: 'Comma-separated analysis UUIDs (exactly 2)' })
  @ApiResponse({ status: 200, description: 'Comparison with metrics diff' })
  async compare(@Query('ids') ids: string, @Request() req) {
    const parsed = (ids ?? '')
      .split(',')
      .map((id) => id.trim())
      .filter(Boolean);
    return {
      data: await this.analysisService.compareAnalyses(parsed, req.user.id),
    };
  }

  @Get(':id/video')
  @ApiOperation({ summary: 'Stream uploaded analysis video' })
  @ApiResponse({ status: 200, description: 'Video stream' })
  @ApiResponse({ status: 206, description: 'Partial video stream (Range request)' })
  @ApiResponse({ status: 404, description: 'Video not found' })
  async streamVideo(
    @Param('id') id: string,
    @Request() req,
    @Res() res: Response,
    @Headers('range') range?: string,
  ) {
    const { statusCode, stream, contentType, fileName, contentLength, contentRange } =
      await this.analysisService.getVideoStream(id, req.user.id, range);

    res.status(statusCode);
    res.setHeader('Content-Type', contentType);
    res.setHeader('Content-Disposition', `inline; filename="${fileName}"`);
    res.setHeader('Accept-Ranges', 'bytes');
    res.setHeader('Content-Length', contentLength);
    if (contentRange) {
      res.setHeader('Content-Range', contentRange);
    }
    stream.pipe(res);
  }

  @Get(':id/thumbnail')
  @ApiOperation({ summary: 'Serve analysis thumbnail or redirect to remote URL' })
  @ApiResponse({ status: 200, description: 'Thumbnail image' })
  @ApiResponse({ status: 302, description: 'Redirect to remote thumbnail URL' })
  @ApiResponse({ status: 404, description: 'Thumbnail not found' })
  async serveThumbnail(
    @Param('id') id: string,
    @Request() req,
    @Res() res: Response,
  ) {
    const thumbnail = await this.analysisService.getThumbnail(id, req.user.id);

    if (thumbnail.type === 'redirect') {
      return res.redirect(302, thumbnail.url);
    }

    res.setHeader('Content-Type', thumbnail.contentType);
    res.setHeader('Content-Disposition', `inline; filename="${thumbnail.fileName}"`);
    res.setHeader('Cache-Control', 'public, max-age=3600');
    fsSync.createReadStream(thumbnail.path).pipe(res);
  }

  @Post(':id/share')
  @HttpCode(HttpStatus.CREATED)
  @ApiOperation({ summary: 'Generate read-only share link (optionally invite collaborators)' })
  async shareAnalysis(
    @Param('id') id: string,
    @Body() body: ShareAnalysisDto,
    @Request() req,
  ) {
    const share = await this.analysisService.createShareLink(id, req.user.id, {
      expires_in_days: body.expires_in_days,
    });

    if (body.user_ids?.length) {
      const collaborators = await this.collaborationService.shareAnalysis(id, req.user.id, body);
      return { ...share, collaborators };
    }

    return share;
  }

  @Get(':id/shares')
  @ApiOperation({ summary: 'List active share links for an analysis' })
  async listShares(@Param('id') id: string, @Request() req) {
    return {
      data: await this.analysisService.listShareLinks(id, req.user.id),
    };
  }

  @Delete(':id/shares/:shareId')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ summary: 'Revoke a share link' })
  async revokeShare(
    @Param('id') id: string,
    @Param('shareId') shareId: string,
    @Request() req,
  ) {
    return await this.analysisService.revokeShareLink(id, shareId, req.user.id);
  }

  @Post(':id/reprocess')
  @HttpCode(HttpStatus.ACCEPTED)
  @ApiOperation({ summary: 'Trigger ML re-analysis for an existing video' })
  async reprocess(@Param('id') id: string, @Request() req) {
    return {
      data: await this.analysisService.reprocess(id, req.user.id),
    };
  }

  @Get(':id/markers')
  @ApiOperation({ summary: 'Video player insight markers with timestamps' })
  async getMarkers(@Param('id') id: string, @Request() req) {
    return {
      data: await this.analysisService.getMarkers(id, req.user.id),
    };
  }

  @Post(':id/webhooks')
  @HttpCode(HttpStatus.ACCEPTED)
  @ApiOperation({ summary: 'Test webhook endpoint stub for future integrations' })
  async testWebhook(
    @Param('id') id: string,
    @Request() req,
    @Body() body: Record<string, unknown>,
  ) {
    return this.analysisService.testWebhook(id, req.user.id, body);
  }

  @Get(':id/collaborators')
  @ApiOperation({ summary: 'List analysis collaborators (frontend alias)' })
  async getCollaborators(@Param('id') id: string, @Request() req) {
    return {
      data: await this.collaborationService.getCollaborators(id, req.user.id),
    };
  }

  @Get(':id/comments')
  @ApiOperation({ summary: 'List analysis comments (frontend alias)' })
  async getComments(
    @Param('id') id: string,
    @Request() req,
    @Query('skip') skipRaw?: string,
    @Query('limit') limitRaw?: string,
  ) {
    return {
      data: await this.collaborationService.getComments(
        id,
        req.user.id,
        parseOptionalInt(skipRaw, 0, { min: 0 }),
        parseOptionalInt(limitRaw, 20, { min: 1, max: 100 }),
      ),
    };
  }

  @Post(':id/comments')
  @HttpCode(HttpStatus.CREATED)
  @ApiOperation({ summary: 'Add analysis comment (frontend alias)' })
  async addComment(
    @Param('id') id: string,
    @Body() body: { content: string; parent_comment_id?: string },
    @Request() req,
  ) {
    return {
      data: await this.collaborationService.addComment(
        id,
        req.user.id,
        body.content,
        body.parent_comment_id,
      ),
    };
  }

  @Put(':id/comments/:commentId')
  @ApiOperation({ summary: 'Update analysis comment (frontend alias)' })
  async updateComment(
    @Param('id') id: string,
    @Param('commentId') commentId: string,
    @Body() body: { content: string },
    @Request() req,
  ) {
    return {
      data: await this.collaborationService.updateComment(
        id,
        commentId,
        req.user.id,
        body.content,
      ),
    };
  }

  @Delete(':id/comments/:commentId')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ summary: 'Delete analysis comment (frontend alias)' })
  async deleteComment(
    @Param('id') id: string,
    @Param('commentId') commentId: string,
    @Request() req,
  ) {
    return this.collaborationService.deleteComment(id, commentId, req.user.id);
  }

  @Patch(':id/tags')
  @ApiOperation({ summary: 'Replace analysis tags' })
  @ApiResponse({ status: 200, description: 'Tags updated successfully' })
  async updateTags(
    @Param('id') id: string,
    @Body() body: UpdateAnalysisTagsDto,
    @Request() req,
  ) {
    return {
      message: 'Tags updated successfully',
      data: await this.analysisService.updateTags(id, body, req.user.id),
    };
  }

  @Get(':id')
  @ApiOperation({ summary: 'Get analysis by ID' })
  @ApiResponse({ status: 200, description: 'Analysis retrieved successfully' })
  @ApiResponse({ status: 404, description: 'Analysis not found' })
  async findOne(@Param('id') id: string, @Request() req) {
    return {
      data: await this.analysisService.findOne(id, req.user.id),
    };
  }

  @Get(':id/status')
  @ApiOperation({ summary: 'Get analysis status and progress' })
  @ApiResponse({ status: 200, description: 'Status retrieved successfully' })
  @ApiResponse({ status: 404, description: 'Analysis not found' })
  async getStatus(@Param('id') id: string, @Request() req) {
    return {
      data: await this.analysisService.getStatus(id, req.user.id),
    };
  }

  @Put(':id')
  @ApiOperation({ summary: 'Update analysis' })
  @ApiResponse({ status: 200, description: 'Analysis updated successfully' })
  @ApiResponse({ status: 404, description: 'Analysis not found' })
  async update(
    @Param('id') id: string,
    @Body() updateAnalysisDto: UpdateAnalysisDto,
    @Request() req,
  ) {
    return {
      message: 'Analysis updated successfully',
      data: await this.analysisService.update(id, updateAnalysisDto, req.user.id),
    };
  }

  @Delete(':id')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ summary: 'Delete analysis' })
  @ApiResponse({ status: 200, description: 'Analysis deleted successfully' })
  @ApiResponse({ status: 404, description: 'Analysis not found' })
  async remove(@Param('id') id: string, @Request() req) {
    return await this.analysisService.remove(id, req.user.id);
  }
}

