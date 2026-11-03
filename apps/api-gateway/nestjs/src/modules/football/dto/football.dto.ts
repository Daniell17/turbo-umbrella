import { IsOptional, IsString, IsNumber, IsDateString, IsArray, ValidateNested } from 'class-validator';
import { Type } from 'class-transformer';
import { ApiProperty, ApiPropertyOptional } from '@nestjs/swagger';

export class TeamDto {
  @ApiProperty()
  id: number;

  @ApiProperty()
  name: string;

  @ApiProperty()
  logo: string;
}

export class LeagueDto {
  @ApiProperty()
  id: number;

  @ApiProperty()
  name: string;

  @ApiProperty()
  country: string;

  @ApiProperty()
  logo: string;

  @ApiProperty()
  flag: string;

  @ApiProperty()
  season: number;
}

export class FixtureDto {
  @ApiProperty()
  id: number;

  @ApiProperty()
  referee: string;

  @ApiProperty()
  timezone: string;

  @ApiProperty()
  date: string;

  @ApiProperty()
  timestamp: number;

  @ApiProperty()
  periods: {
    first: number;
    second: number;
  };

  @ApiProperty()
  venue: {
    id: number;
    name: string;
    city: string;
  };

  @ApiProperty()
  status: {
    long: string;
    short: string;
    elapsed: number;
  };
}

export class GoalsDto {
  @ApiProperty()
  home: number;

  @ApiProperty()
  away: number;
}

export class ScoreDto {
  @ApiProperty()
  halftime: GoalsDto;

  @ApiProperty()
  fulltime: GoalsDto;

  @ApiProperty()
  extratime: GoalsDto;

  @ApiProperty()
  penalty: GoalsDto;
}

export class MatchDto {
  @ApiProperty()
  fixture: FixtureDto;

  @ApiProperty()
  league: LeagueDto;

  @ApiProperty()
  teams: {
    home: TeamDto;
    away: TeamDto;
  };

  @ApiProperty()
  goals: GoalsDto;

  @ApiProperty()
  score: ScoreDto;
}

export class LiveMatchesResponseDto {
  @ApiProperty()
  get: string;

  @ApiProperty()
  parameters: Record<string, any>;

  @ApiProperty()
  errors: any[];

  @ApiProperty()
  results: number;

  @ApiProperty({ type: [MatchDto] })
  response: MatchDto[];
}

export class GetLiveMatchesQueryDto {
  @ApiPropertyOptional()
  @IsOptional()
  @IsString()
  league?: string;

  @ApiPropertyOptional()
  @IsOptional()
  @IsString()
  season?: string;

  @ApiPropertyOptional()
  @IsOptional()
  @IsString()
  timezone?: string;
}

export class GetMatchesByDateQueryDto {
  @ApiPropertyOptional()
  @IsOptional()
  @IsString()
  date?: string;

  @ApiPropertyOptional({ description: 'Inclusive end date (YYYY-MM-DD). Max 10 days from date.' })
  @IsOptional()
  @IsString()
  dateTo?: string;

  @ApiPropertyOptional()
  @IsOptional()
  @IsString()
  league?: string;

  @ApiPropertyOptional()
  @IsOptional()
  @IsString()
  season?: string;

  @ApiPropertyOptional()
  @IsOptional()
  @IsString()
  timezone?: string;
}

export class GetMatchByIdParamsDto {
  @ApiProperty()
  @IsNumber()
  id: number;
}

export class GetTeamMatchesQueryDto {
  @ApiPropertyOptional()
  @IsOptional()
  @IsString()
  season?: string;

  @ApiPropertyOptional()
  @IsOptional()
  @IsString()
  last?: string;

  @ApiPropertyOptional()
  @IsOptional()
  @IsString()
  next?: string;
}

export class GetTeamMatchesParamsDto {
  @ApiProperty()
  @IsNumber()
  teamId: number;
}
