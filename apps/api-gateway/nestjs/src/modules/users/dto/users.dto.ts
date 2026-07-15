import { ApiPropertyOptional } from '@nestjs/swagger';
import { IsInt, IsOptional, IsUUID, Max, Min, IsUrl } from 'class-validator';

export class FavoritePlayerDto {
  @ApiPropertyOptional({ description: 'PlayerSeasonStats warehouse UUID' })
  @IsOptional()
  @IsUUID()
  player_stats_id?: string;

  /** CamelCase alias used by some clients */
  @ApiPropertyOptional({ description: 'Alias for player_stats_id' })
  @IsOptional()
  @IsUUID()
  playerId?: string;
}

export class ActivityQueryDto {
  @ApiPropertyOptional({ description: 'Maximum events to return', default: 20 })
  @IsInt()
  @Min(1)
  @Max(100)
  @IsOptional()
  limit?: number = 20;
}

export class PatchUserProfileDto {
  @ApiPropertyOptional({
    description: 'Profile avatar URL (https only)',
    example: 'https://cdn.example.com/avatars/user.jpg',
  })
  @IsOptional()
  @IsUrl({ require_protocol: true, protocols: ['http', 'https'] })
  avatarUrl?: string;
}
