import { IsIn, IsInt, IsOptional, IsString, Min } from 'class-validator';

export class EnqueueLeagueJobDto {
  @IsOptional()
  @IsInt()
  @Min(2000)
  season?: number;
}

export class EnqueueAllJobsDto {
  @IsOptional()
  @IsInt()
  @Min(2000)
  season?: number;

  /** Seconds between each league job (avoids parallel Puppeteer runs). */
  @IsOptional()
  @IsInt()
  @Min(0)
  staggerSeconds?: number;
}

export class UnderstatJobRunDto {
  @IsIn(['sync-league', 'sync-all'])
  type!: 'sync-league' | 'sync-all';

  @IsOptional()
  @IsString()
  slug?: string;

  @IsOptional()
  @IsInt()
  @Min(2000)
  season?: number;
}

export class ScheduleUnderstatJobsDto {
  /** Cron expression, e.g. `0 6 * * *` for daily 06:00 UTC */
  @IsString()
  cron!: string;

  @IsOptional()
  @IsIn(['sync-all', 'sync-league'])
  type?: 'sync-all' | 'sync-league';

  @IsOptional()
  @IsString()
  slug?: string;

  @IsOptional()
  @IsInt()
  @Min(2000)
  season?: number;
}
