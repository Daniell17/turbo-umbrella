import { ApiProperty } from '@nestjs/swagger';
import { IsNotEmpty, IsString } from 'class-validator';

export class VideoUploadResponseDto {
  @ApiProperty({ description: 'Unique analysis ID' })
  analysis_id: string;

  @ApiProperty({ description: 'Upload status message' })
  message: string;
}

export class AnalysisStatusDto {
  @ApiProperty({ description: 'Analysis ID' })
  analysis_id: string;

  @ApiProperty({ description: 'Current analysis status' })
  status: string;

  @ApiProperty({ description: 'Analysis progress percentage' })
  progress: number;

  @ApiProperty({ description: 'Current frame being processed', required: false })
  current_frame?: number;

  @ApiProperty({ description: 'Total frames in video', required: false })
  total_frames?: number;
}

export class PerformanceMetricsDto {
  @ApiProperty({ description: 'Total frames analyzed' })
  total_frames: number;

  @ApiProperty({ description: 'Player detection rate' })
  player_detection_rate: number;

  @ApiProperty({ description: 'Formation detection confidence' })
  formation_confidence: number;

  @ApiProperty({ description: 'Overall analysis quality' })
  analysis_quality: string;

  @ApiProperty({ description: 'Last analysis timestamp' })
  last_analysis_timestamp: number;
}

export class TacticalInsightsDto {
  @ApiProperty({ description: 'List of tactical insights', type: [String] })
  insights: string[];

  @ApiProperty({ description: 'Summary of insights' })
  summary: string;

  @ApiProperty({ description: 'Total number of insights' })
  total_insights: number;

  @ApiProperty({ description: 'Number of analysis points' })
  analysis_points: number;
}

export class RichAnalysisDataDto {
  @ApiProperty({ description: 'Analysis success status' })
  success: boolean;

  @ApiProperty({ description: 'Analysis data' })
  data: {
    id: string;
    status: string;
    totalFrames: number;
    playerDetectionRate: number;
    formationConfidence: number;
    analysisQuality: string;
    performanceMetrics: Record<string, any>;
    tacticalInsights: string[];
    formations: Record<string, any>;
    positioning: Record<string, any>;
    heatmaps: Record<string, any>;
    attackAnalysis: Record<string, any>;
    defenseAnalysis: Record<string, any>;
    events: Array<any>;
    passNetworks: Record<string, any>;
    matchSummary: Record<string, any>;
  };
}

export class UploadVideoDto {
  @ApiProperty({
    description: 'The video file to analyze',
    type: 'string',
    format: 'binary',
  })
  video: any;
}
