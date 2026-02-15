import {
  IsString,
  IsOptional,
  IsEnum,
  IsObject,
  IsBoolean,
  IsUUID,
} from 'class-validator';
import { ApiProperty, ApiPropertyOptional } from '@nestjs/swagger';

export enum FilterType {
  ANALYSIS = 'analysis',
  TEAM = 'team',
  PLAYER = 'player',
}

export class CreateFilterPresetDto {
  @ApiProperty({ description: 'Filter preset name' })
  @IsString()
  name: string;

  @ApiProperty({ description: 'Filter type', enum: FilterType })
  @IsEnum(FilterType)
  filterType: FilterType;

  @ApiProperty({ description: 'Filter criteria' })
  @IsObject()
  filters: any;

  @ApiPropertyOptional({ description: 'Make filter public' })
  @IsBoolean()
  @IsOptional()
  isPublic?: boolean;
}

export class UpdateFilterPresetDto {
  @ApiPropertyOptional({ description: 'Filter preset name' })
  @IsString()
  @IsOptional()
  name?: string;

  @ApiPropertyOptional({ description: 'Filter criteria' })
  @IsObject()
  @IsOptional()
  filters?: any;

  @ApiPropertyOptional({ description: 'Make filter public' })
  @IsBoolean()
  @IsOptional()
  isPublic?: boolean;
}

export class FilterQueryDto {
  @ApiPropertyOptional({ description: 'Skip records', default: 0 })
  @IsOptional()
  skip?: number = 0;

  @ApiPropertyOptional({ description: 'Limit records', default: 10 })
  @IsOptional()
  limit?: number = 10;

  @ApiPropertyOptional({ description: 'Filter by type', enum: FilterType })
  @IsEnum(FilterType)
  @IsOptional()
  filterType?: FilterType;

  @ApiPropertyOptional({ description: 'Show only public filters' })
  @IsOptional()
  publicOnly?: boolean = false;
}

export class FilterPresetResponseDto {
  @ApiProperty()
  id: string;

  @ApiProperty()
  name: string;

  @ApiProperty()
  filterType: string;

  @ApiProperty()
  filters: any;

  @ApiProperty()
  isPublic: boolean;

  @ApiProperty()
  createdAt: Date;

  @ApiProperty()
  updatedAt: Date;
}

