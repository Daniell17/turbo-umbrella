import {
  IsString,
  IsOptional,
  IsEnum,
  IsUUID,
  IsObject,
  IsArray,
  ArrayMinSize,
} from 'class-validator';
import { ApiProperty, ApiPropertyOptional } from '@nestjs/swagger';

export enum ExportType {
  ANALYSIS = 'analysis',
  TEAM_DATA = 'team_data',
  PLAYER_STATS = 'player_stats',
  MULTIPLE_ANALYSES = 'multiple_analyses',
}

export enum ExportFormat {
  JSON = 'json',
  CSV = 'csv',
  PDF = 'pdf',
  MARKDOWN = 'markdown',
}

export enum ExportStatus {
  PENDING = 'pending',
  PROCESSING = 'processing',
  COMPLETED = 'completed',
  FAILED = 'failed',
}

export class CreateExportDto {
  @ApiProperty({ description: 'Export type', enum: ExportType })
  @IsEnum(ExportType)
  exportType: ExportType;

  @ApiProperty({ description: 'Export format', enum: ExportFormat })
  @IsEnum(ExportFormat)
  format: ExportFormat;

  @ApiPropertyOptional({ description: 'Analysis ID(s) to export' })
  @IsArray()
  @IsUUID(undefined, { each: true })
  @IsOptional()
  analysisIds?: string[];

  @ApiPropertyOptional({ description: 'Team ID to export' })
  @IsUUID()
  @IsOptional()
  teamId?: string;

  @ApiPropertyOptional({ description: 'Player ID to export' })
  @IsUUID()
  @IsOptional()
  playerId?: string;

  @ApiPropertyOptional({ description: 'Additional export parameters' })
  @IsObject()
  @IsOptional()
  parameters?: any;
}

export enum BulkExportFormat {
  ZIP = 'zip',
  MARKDOWN = 'markdown',
  JSON = 'json',
  CSV = 'csv',
}

export class BulkExportAnalysesDto {
  @ApiProperty({ description: 'Analysis IDs to export', type: [String] })
  @IsArray()
  @ArrayMinSize(1)
  @IsUUID(undefined, { each: true })
  ids: string[];

  @ApiProperty({ description: 'Bulk export format', enum: BulkExportFormat })
  @IsEnum(BulkExportFormat)
  format: BulkExportFormat;
}

export class ExportQueryDto {
  @ApiPropertyOptional({ description: 'Skip records', default: 0 })
  @IsOptional()
  skip?: number = 0;

  @ApiPropertyOptional({ description: 'Limit records', default: 10 })
  @IsOptional()
  limit?: number = 10;

  @ApiPropertyOptional({ description: 'Filter by status', enum: ExportStatus })
  @IsEnum(ExportStatus)
  @IsOptional()
  status?: ExportStatus;

  @ApiPropertyOptional({ description: 'Filter by export type', enum: ExportType })
  @IsEnum(ExportType)
  @IsOptional()
  exportType?: ExportType;
}

export class ExportResponseDto {
  @ApiProperty()
  id: string;

  @ApiProperty()
  exportType: string;

  @ApiProperty()
  format: string;

  @ApiProperty()
  status: string;

  @ApiPropertyOptional()
  fileUrl?: string;

  @ApiProperty()
  createdAt: Date;

  @ApiPropertyOptional()
  completedAt?: Date;
}

