import { ApiProperty, ApiPropertyOptional } from '@nestjs/swagger';
import { Type } from 'class-transformer';
import {
  IsArray,
  IsIn,
  IsNumber,
  IsObject,
  IsOptional,
  IsString,
  MaxLength,
  MinLength,
  ValidateNested,
} from 'class-validator';

export class AssistantTagDto {
  @IsOptional()
  @IsString()
  @MaxLength(80)
  id?: string;

  @IsOptional()
  @IsNumber()
  t?: number;

  @IsString()
  @MaxLength(40)
  type: string;

  @IsOptional()
  @IsIn(['home', 'away'])
  team?: 'home' | 'away';
}

export class AssistantMatchDto {
  @IsOptional()
  @IsString()
  @MaxLength(120)
  home?: string;

  @IsOptional()
  @IsString()
  @MaxLength(120)
  away?: string;

  @IsOptional()
  @IsString()
  @MaxLength(160)
  label?: string;

  @IsOptional()
  @IsObject()
  stats?: Record<string, number>;
}

export class AskAssistantDto {
  @ApiProperty({ description: 'Question about loaded backtests, the StatsBomb catalogue, attached tags, or a match payload.' })
  @IsString()
  @MinLength(2)
  @MaxLength(2000)
  question: string;

  @ApiPropertyOptional({ type: [AssistantTagDto] })
  @IsOptional()
  @IsArray()
  @ValidateNested({ each: true })
  @Type(() => AssistantTagDto)
  tags?: AssistantTagDto[];

  @ApiPropertyOptional({ type: AssistantMatchDto })
  @IsOptional()
  @ValidateNested()
  @Type(() => AssistantMatchDto)
  match?: AssistantMatchDto;
}
