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
} from 'class-validator';
import { ApiProperty, ApiPropertyOptional } from '@nestjs/swagger';

export enum AnalysisStatus {
  PENDING = 'pending',
  PROCESSING = 'processing',
  COMPLETED = 'completed',
  FAILED = 'failed',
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

  @ApiProperty()
  createdAt: Date;

  @ApiProperty()
  updatedAt: Date;

  @ApiPropertyOptional()
  completedAt?: Date;
}

