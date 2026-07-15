import {
  IsString,
  IsOptional,
  IsUUID,
  IsEmail,
  IsIn,
  MinLength,
  MaxLength,
} from 'class-validator';
import { ApiProperty, ApiPropertyOptional } from '@nestjs/swagger';

export class CreateOrganizationDto {
  @ApiProperty({ example: 'FC Example Analytics' })
  @IsString()
  @MinLength(2)
  @MaxLength(120)
  name: string;

  @ApiPropertyOptional({ example: 'fc-example' })
  @IsString()
  @IsOptional()
  @MinLength(2)
  @MaxLength(80)
  slug?: string;
}

export class InviteMemberDto {
  @ApiProperty({ description: 'User ID to invite (preferred)' })
  @IsUUID()
  @IsOptional()
  userId?: string;

  @ApiPropertyOptional({ description: 'Email lookup when userId is not known' })
  @IsEmail()
  @IsOptional()
  email?: string;

  @ApiPropertyOptional({ enum: ['owner', 'admin', 'member'], default: 'member' })
  @IsString()
  @IsIn(['owner', 'admin', 'member'])
  @IsOptional()
  role?: 'owner' | 'admin' | 'member';
}

export class CreateApiKeyDto {
  @ApiProperty({ example: 'CI export key' })
  @IsString()
  @MinLength(2)
  @MaxLength(80)
  name: string;
}
