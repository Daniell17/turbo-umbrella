import {
  Controller,
  Post,
  Get,
  Param,
  UploadedFile,
  UseInterceptors,
  BadRequestException,
  HttpStatus,
} from '@nestjs/common';
import { FileInterceptor } from '@nestjs/platform-express';
import {
  ApiTags,
  ApiOperation,
  ApiResponse,
  ApiConsumes,
  ApiParam,
  ApiBearerAuth,
} from '@nestjs/swagger';
import { AnalysisService } from './analysis.service';
import {
  VideoUploadResponseDto,
  AnalysisStatusDto,
  PerformanceMetricsDto,
  TacticalInsightsDto,
  RichAnalysisDataDto,
} from './dto/analysis-response.dto';

@ApiTags('Analysis')
@Controller('analysis')
export class AnalysisController {
  constructor(private readonly analysisService: AnalysisService) {}

  @Post('upload')
  @ApiOperation({ summary: 'Upload and analyze a football match video' })
  @ApiConsumes('multipart/form-data')
  @ApiResponse({
    status: 201,
    description: 'Video uploaded successfully and analysis started',
    type: VideoUploadResponseDto,
  })
  @ApiResponse({
    status: 400,
    description: 'Invalid video file format',
  })
  @UseInterceptors(FileInterceptor('video'))
  async uploadVideo(
    @UploadedFile() file: Express.Multer.File,
  ): Promise<VideoUploadResponseDto> {
    if (!file) {
      throw new BadRequestException('No video file provided');
    }

    // Validate file type
    const allowedMimeTypes = [
      'video/mp4',
      'video/avi',
      'video/mov',
      'video/mkv',
      'video/wmv',
    ];
    
    if (!allowedMimeTypes.includes(file.mimetype)) {
      throw new BadRequestException(
        'Invalid file type. Please upload a video file (MP4, AVI, MOV, MKV, WMV)',
      );
    }

    // Validate file size (100MB limit)
    const maxSize = 100 * 1024 * 1024; // 100MB
    if (file.size > maxSize) {
      throw new BadRequestException('File size too large. Maximum size is 100MB');
    }

    return this.analysisService.uploadAndAnalyzeVideo(file);
  }

  @Get('list')
  @ApiOperation({ summary: 'List all available analyses' })
  @ApiResponse({
    status: 200,
    description: 'List of all analyses',
  })
  async listAnalyses() {
    return this.analysisService.listAnalyses();
  }

  @Get(':analysisId/status')
  @ApiOperation({ summary: 'Get analysis status' })
  @ApiParam({ name: 'analysisId', description: 'Analysis ID' })
  @ApiResponse({
    status: 200,
    description: 'Analysis status retrieved successfully',
    type: AnalysisStatusDto,
  })
  @ApiResponse({
    status: 404,
    description: 'Analysis not found',
  })
  async getAnalysisStatus(
    @Param('analysisId') analysisId: string,
  ): Promise<AnalysisStatusDto> {
    return this.analysisService.getAnalysisStatus(analysisId);
  }

  @Get(':analysisId/results')
  @ApiOperation({ summary: 'Get analysis results' })
  @ApiParam({ name: 'analysisId', description: 'Analysis ID' })
  @ApiResponse({
    status: 200,
    description: 'Analysis results retrieved successfully',
  })
  @ApiResponse({
    status: 404,
    description: 'Analysis not found or not completed',
  })
  async getAnalysisResults(@Param('analysisId') analysisId: string) {
    return this.analysisService.getAnalysisResults(analysisId);
  }

  @Get(':analysisId/summary')
  @ApiOperation({ summary: 'Get match summary' })
  @ApiParam({ name: 'analysisId', description: 'Analysis ID' })
  @ApiResponse({
    status: 200,
    description: 'Match summary retrieved successfully',
  })
  @ApiResponse({
    status: 404,
    description: 'Analysis not found',
  })
  async getMatchSummary(@Param('analysisId') analysisId: string) {
    return this.analysisService.getMatchSummary(analysisId);
  }

  @Get(':analysisId/insights')
  @ApiOperation({ summary: 'Get tactical insights' })
  @ApiParam({ name: 'analysisId', description: 'Analysis ID' })
  @ApiResponse({
    status: 200,
    description: 'Tactical insights retrieved successfully',
    type: TacticalInsightsDto,
  })
  @ApiResponse({
    status: 404,
    description: 'Analysis not found',
  })
  async getTacticalInsights(
    @Param('analysisId') analysisId: string,
  ): Promise<TacticalInsightsDto> {
    return this.analysisService.getTacticalInsights(analysisId);
  }

  @Get(':analysisId/metrics')
  @ApiOperation({ summary: 'Get performance metrics' })
  @ApiParam({ name: 'analysisId', description: 'Analysis ID' })
  @ApiResponse({
    status: 200,
    description: 'Performance metrics retrieved successfully',
    type: PerformanceMetricsDto,
  })
  @ApiResponse({
    status: 404,
    description: 'Analysis not found',
  })
  async getPerformanceMetrics(
    @Param('analysisId') analysisId: string,
  ): Promise<PerformanceMetricsDto> {
    return this.analysisService.getPerformanceMetrics(analysisId);
  }

  @Get(':analysisId/rich-data')
  @ApiOperation({ summary: 'Get comprehensive analysis data' })
  @ApiParam({ name: 'analysisId', description: 'Analysis ID' })
  @ApiResponse({
    status: 200,
    description: 'Rich analysis data retrieved successfully',
    type: RichAnalysisDataDto,
  })
  @ApiResponse({
    status: 404,
    description: 'Analysis not found',
  })
  async getRichAnalysisData(
    @Param('analysisId') analysisId: string,
  ): Promise<RichAnalysisDataDto> {
    return this.analysisService.getRichAnalysisData(analysisId);
  }
}
