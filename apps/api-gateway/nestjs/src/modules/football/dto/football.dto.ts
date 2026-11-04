import { IsInt, IsNotEmpty, IsNumber, IsOptional, IsString, Matches, Max, MaxLength, Min } from 'class-validator';
import { Type } from 'class-transformer';

const ISO_DAY = /^\d{4}-\d{2}-\d{2}$/;
const SEASON = /^(19|20)\d{2}$/;
/** Legacy numeric league ID, a Football-Data code (PL) or a league key/slug (EPL, premier-league). */
const LEAGUE = /^[A-Za-z0-9-]{1,32}$/;
const TIMEZONE = /^[A-Za-z_]+(\/[A-Za-z0-9_+-]+)*$/;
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
  parameters: Record<string, unknown>;

  @ApiProperty()
  errors: unknown[];

  @ApiProperty()
  results: number;

  @ApiProperty({ type: [MatchDto] })
  response: MatchDto[];
}

const LeagueField = () => (target: object, key: string) => {
  ApiPropertyOptional({ description: 'League ID (39), code (PL) or key (EPL)', example: '39' })(target, key);
  IsOptional()(target, key);
  IsString()(target, key);
  Matches(LEAGUE, { message: 'league must be a league ID, code or key' })(target, key);
};
const SeasonField = () => (target: object, key: string) => {
  ApiPropertyOptional({ description: 'Season start year', example: '2025' })(target, key);
  IsOptional()(target, key);
  Matches(SEASON, { message: 'season must be a 4-digit year' })(target, key);
};
const TimezoneField = () => (target: object, key: string) => {
  ApiPropertyOptional({ example: 'Europe/London' })(target, key);
  IsOptional()(target, key);
  IsString()(target, key);
  MaxLength(64)(target, key);
  Matches(TIMEZONE, { message: 'timezone must be an IANA name' })(target, key);
};
const LimitField = (max: number) => (target: object, key: string) => {
  ApiPropertyOptional({ minimum: 1, maximum: max })(target, key);
  IsOptional()(target, key);
  Type(() => Number)(target, key);
  IsInt()(target, key);
  Min(1)(target, key);
  Max(max)(target, key);
};

export class GetLiveMatchesQueryDto {
  @LeagueField() league?: string;
  @SeasonField() season?: string;
  @TimezoneField() timezone?: string;
}

export class GetMatchesByDateQueryDto {
  @ApiPropertyOptional({ example: '2026-11-04' })
  @IsOptional()
  @Matches(ISO_DAY, { message: 'date must be YYYY-MM-DD' })
  date?: string;

  @ApiPropertyOptional({ description: 'Inclusive end date (YYYY-MM-DD). Max 9 days after date.' })
  @IsOptional()
  @Matches(ISO_DAY, { message: 'dateTo must be YYYY-MM-DD' })
  dateTo?: string;

  @LeagueField() league?: string;
  @SeasonField() season?: string;
  @TimezoneField() timezone?: string;
}

export class GetMatchByIdParamsDto {
  @ApiProperty()
  @IsNumber()
  id: number;
}

export class GetTeamMatchesQueryDto {
  @SeasonField() season?: string;
  @LimitField(20) last?: number;
  @LimitField(20) next?: number;
}

export class GetTeamMatchesParamsDto {
  @ApiProperty()
  @IsNumber()
  teamId: number;
}

export class H2hQueryDto {
  @LimitField(20) limit?: number;
}

export class MatchDayQueryDto {
  @ApiPropertyOptional({ example: 39 })
  @IsOptional()
  @Type(() => Number)
  @IsInt()
  @Min(1)
  league?: number;

  @ApiPropertyOptional({ example: 2025 })
  @IsOptional()
  @Type(() => Number)
  @IsInt()
  @Min(1900)
  @Max(2100)
  season?: number;

  @TimezoneField() timezone?: string;
}

export class StatsBundleQueryDto {
  @LeagueField() league?: string;

  @ApiPropertyOptional({ example: 2025 })
  @IsOptional()
  @Type(() => Number)
  @IsInt()
  @Min(1900)
  @Max(2100)
  season?: number;
}

export class TeamsQueryDto {
  /** Sent by the web app (/players, export modal); caps the list size. */
  @LimitField(200) limit?: number;

  @ApiPropertyOptional({ example: 39 })
  @IsOptional()
  @Type(() => Number)
  @IsInt()
  @Min(1)
  league?: number;

  @ApiPropertyOptional({ example: 2025 })
  @IsOptional()
  @Type(() => Number)
  @IsInt()
  @Min(1900)
  @Max(2100)
  season?: number;
}

export class ResolveTeamQueryDto {
  @ApiProperty({ example: 'Arsenal' })
  @IsString()
  @IsNotEmpty()
  @MaxLength(80)
  name: string;

  @LeagueField() league?: string;
}
