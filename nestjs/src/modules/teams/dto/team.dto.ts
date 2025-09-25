import { IsString, IsOptional, IsNumber, IsInt, Min, Max } from 'class-validator';
import { ApiProperty } from '@nestjs/swagger';

export class CreateTeamDto {
  @ApiProperty({
    description: 'Team name',
    example: 'Manchester United',
  })
  @IsString()
  name: string;

  @ApiProperty({
    description: 'Team logo URL',
    example: 'https://example.com/logo.png',
    required: false,
  })
  @IsOptional()
  @IsString()
  logoUrl?: string;

  @ApiProperty({
    description: 'Year the team was founded',
    example: 1878,
    required: false,
  })
  @IsOptional()
  @IsNumber()
  foundedYear?: number;

  @ApiProperty({
    description: 'League the team plays in',
    example: 'Premier League',
    required: false,
  })
  @IsOptional()
  @IsString()
  league?: string;

  @ApiProperty({
    description: 'Country where the team is based',
    example: 'England',
    required: false,
  })
  @IsOptional()
  @IsString()
  country?: string;

  @ApiProperty({
    description: 'Coach name',
    example: 'Erik ten Hag',
    required: false,
  })
  @IsOptional()
  @IsString()
  coachName?: string;

  @ApiProperty({
    description: 'Preferred formation',
    example: '4-2-3-1',
    required: false,
  })
  @IsOptional()
  @IsString()
  formationPreference?: string;

  @ApiProperty({
    description: 'Tactical style',
    example: 'Possession-based attacking',
    required: false,
  })
  @IsOptional()
  @IsString()
  tacticalStyle?: string;
}

export class UpdateTeamDto {
  @ApiProperty({
    description: 'Team name',
    example: 'Manchester United',
    required: false,
  })
  @IsOptional()
  @IsString()
  name?: string;

  @ApiProperty({
    description: 'Team logo URL',
    example: 'https://example.com/logo.png',
    required: false,
  })
  @IsOptional()
  @IsString()
  logoUrl?: string;

  @ApiProperty({
    description: 'Year the team was founded',
    example: 1878,
    required: false,
  })
  @IsOptional()
  @IsNumber()
  foundedYear?: number;

  @ApiProperty({
    description: 'League the team plays in',
    example: 'Premier League',
    required: false,
  })
  @IsOptional()
  @IsString()
  league?: string;

  @ApiProperty({
    description: 'Country where the team is based',
    example: 'England',
    required: false,
  })
  @IsOptional()
  @IsString()
  country?: string;

  @ApiProperty({
    description: 'Coach name',
    example: 'Erik ten Hag',
    required: false,
  })
  @IsOptional()
  @IsString()
  coachName?: string;

  @ApiProperty({
    description: 'Preferred formation',
    example: '4-2-3-1',
    required: false,
  })
  @IsOptional()
  @IsString()
  formationPreference?: string;

  @ApiProperty({
    description: 'Tactical style',
    example: 'Possession-based attacking',
    required: false,
  })
  @IsOptional()
  @IsString()
  tacticalStyle?: string;
}
