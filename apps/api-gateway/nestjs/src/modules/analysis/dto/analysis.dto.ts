import {
  IsString,
  IsOptional,
  IsUUID,
  IsInt,
  Min,
  Max,
  IsBoolean,
  IsEnum,
  IsObject,
  IsArray,
  ArrayMinSize,
} from 'class-validator';
import { ApiProperty, ApiPropertyOptional } from '@nestjs/swagger';

export enum AnalysisStatus {
  PENDING = 'pending',
  PROCESSING = 'processing',
  COMPLETED = 'completed',
  FAILED = 'failed',
}

export enum AnalysisSort {
  NEWEST = 'newest',
  OLDEST = 'oldest',
  TITLE = 'title',
  STATUS = 'status',
  UPDATED = 'updated',
}

export class CreateAnalysisDto {
  @ApiProperty({ description: 'Analysis title' })
  @IsString()
  title: string;

  @ApiPropertyOptional({ description: 'Analysis description' })
  @IsString()
  @IsOptional()
  description?: string;

  @ApiPropertyOptional({ description: 'Team ID for the analysis' })
  @IsUUID()
  @IsOptional()
  teamId?: string;

  @ApiPropertyOptional({ description: 'Make analysis public' })
  @IsBoolean()
  @IsOptional()
  isPublic?: boolean;

  @ApiPropertyOptional({
    description: 'Analysis template identifier (e.g. match-review, set-pieces)',
    example: 'match-review',
  })
  @IsString()
  @IsOptional()
  template?: string;

  @ApiPropertyOptional({ description: 'Optional organization workspace ID' })
  @IsUUID()
  @IsOptional()
  organizationId?: string;
}

export class UpdateAnalysisDto {
  @ApiPropertyOptional({ description: 'Analysis title' })
  @IsString()
  @IsOptional()
  title?: string;

  @ApiPropertyOptional({ description: 'Analysis description' })
  @IsString()
  @IsOptional()
  description?: string;

  @ApiPropertyOptional({ description: 'Make analysis public' })
  @IsBoolean()
  @IsOptional()
  isPublic?: boolean;
}

export class AnalysisQueryDto {
  @ApiPropertyOptional({ description: 'Skip records', default: 0 })
  @IsInt()
  @Min(0)
  @IsOptional()
  skip?: number = 0;

  @ApiPropertyOptional({ description: 'Limit records', default: 10 })
  @IsInt()
  @Min(1)
  @Max(100)
  @IsOptional()
  limit?: number = 10;

  @ApiPropertyOptional({ description: 'Search term' })
  @IsString()
  @IsOptional()
  search?: string;

  @ApiPropertyOptional({
    description: 'Filter by status',
    enum: AnalysisStatus,
  })
  @IsEnum(AnalysisStatus)
  @IsOptional()
  status?: AnalysisStatus;

  @ApiPropertyOptional({ description: 'Filter by team ID' })
  @IsUUID()
  @IsOptional()
  teamId?: string;

  @ApiPropertyOptional({
    description: 'Sort order',
    enum: AnalysisSort,
    default: AnalysisSort.NEWEST,
  })
  @IsEnum(AnalysisSort)
  @IsOptional()
  sort?: AnalysisSort = AnalysisSort.NEWEST;

  @ApiPropertyOptional({ description: 'Filter by tag (exact match)' })
  @IsString()
  @IsOptional()
  tag?: string;
}

export class UpdateAnalysisTagsDto {
  @ApiProperty({ description: 'Replace analysis tags', type: [String] })
  @IsArray()
  @IsString({ each: true })
  tags: string[];
}

export class BatchDeleteAnalysesDto {
  @ApiProperty({ description: 'Analysis IDs to delete', type: [String] })
  @IsArray()
  @ArrayMinSize(1)
  @IsUUID(undefined, { each: true })
  ids: string[];
}

export class BatchUpdateAnalysisTagsDto {
  @ApiProperty({ description: 'Analysis IDs to update', type: [String] })
  @IsArray()
  @ArrayMinSize(1)
  @IsUUID(undefined, { each: true })
  ids: string[];

  @ApiPropertyOptional({ description: 'Tags to add', type: [String] })
  @IsArray()
  @IsString({ each: true })
  @IsOptional()
  addTags?: string[];

  @ApiPropertyOptional({ description: 'Tags to remove', type: [String] })
  @IsArray()
  @IsString({ each: true })
  @IsOptional()
  removeTags?: string[];
}

export class PopularTagsQueryDto {
  @ApiPropertyOptional({ description: 'Maximum tags to return', default: 20 })
  @IsInt()
  @Min(1)
  @Max(100)
  @IsOptional()
  limit?: number = 20;
}

export class ShareAnalysisDto {
  @ApiPropertyOptional({ description: 'User IDs to invite as collaborators', type: [String] })
  @IsArray()
  @IsUUID(undefined, { each: true })
  @IsOptional()
  user_ids?: string[];

  @ApiPropertyOptional({ description: 'Collaborator role' })
  @IsString()
  @IsOptional()
  role?: string;

  @ApiPropertyOptional({ description: 'Invitation message' })
  @IsString()
  @IsOptional()
  message?: string;

  @ApiPropertyOptional({ description: 'Share link expiry in days', minimum: 1, maximum: 365 })
  @IsInt()
  @Min(1)
  @Max(365)
  @IsOptional()
  expires_in_days?: number;
}

export class AnalysisResponseDto {
  @ApiProperty()
  id: string;

  @ApiProperty()
  title: string;

  @ApiPropertyOptional()
  description?: string;

  @ApiProperty()
  status: string;

  @ApiProperty()
  progress: number;

  @ApiPropertyOptional()
  results?: any;

  @ApiProperty()
  isPublic: boolean;

  @ApiPropertyOptional({ description: 'User-defined tags', type: [String] })
  tags?: string[];

  @ApiPropertyOptional({ description: 'Analysis template identifier' })
  template?: string;

  @ApiProperty()
  createdAt: Date;

  @ApiProperty()
  updatedAt: Date;

  @ApiPropertyOptional()
  completedAt?: Date;

  @ApiPropertyOptional({ description: 'Thumbnail URL or local path' })
  thumbnailPath?: string;
}

