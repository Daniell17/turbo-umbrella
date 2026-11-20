import { IsString, IsOptional, IsUUID, IsEnum, IsObject, IsBoolean, IsIn } from 'class-validator';
import { ApiProperty, ApiPropertyOptional } from '@nestjs/swagger';

export enum NotificationType {
  ANALYSIS_COMPLETE = 'analysis_complete',
  ANALYSIS_FAILED = 'analysis_failed',
  COLLABORATION_INVITE = 'collaboration_invite',
  SYSTEM_ALERT = 'system_alert',
  COMMENT_REPLY = 'comment_reply',
  ANALYSIS_SHARED = 'analysis_shared',
  MATCH_ALERT = 'match_alert',
}

export class CreateNotificationDto {
  @ApiProperty({ description: 'User ID to notify', type: String })
  @IsUUID()
  userId: string;

  @ApiProperty({ description: 'Notification type', enum: NotificationType })
  @IsEnum(NotificationType)
  type: NotificationType;

  @ApiPropertyOptional({ description: 'Notification title' })
  @IsString()
  @IsOptional()
  title?: string;

  @ApiPropertyOptional({ description: 'Notification message' })
  @IsString()
  @IsOptional()
  message?: string;

  @ApiPropertyOptional({ description: 'Additional data' })
  @IsObject()
  @IsOptional()
  data?: any;
}

export class NotificationQueryDto {
  @ApiPropertyOptional({ description: 'Skip records', default: 0 })
  @IsOptional()
  skip?: number = 0;

  @ApiPropertyOptional({ description: 'Limit records', default: 20 })
  @IsOptional()
  limit?: number = 20;

  @ApiPropertyOptional({ description: 'Filter by type', enum: NotificationType })
  @IsEnum(NotificationType)
  @IsOptional()
  type?: NotificationType;

  @ApiPropertyOptional({ description: 'Filter unread only' })
  @IsOptional()
  unreadOnly?: boolean = false;
}

export class NotificationSettingsDto {
  @ApiPropertyOptional({ description: 'Receive email notifications' })
  @IsBoolean()
  @IsOptional()
  email?: boolean;

  @ApiPropertyOptional({ description: 'Receive push notifications' })
  @IsBoolean()
  @IsOptional()
  push?: boolean;

  @ApiPropertyOptional({ description: 'Notify when analysis completes' })
  @IsBoolean()
  @IsOptional()
  analysisComplete?: boolean;

  @ApiPropertyOptional({ description: 'Notify on collaboration invites' })
  @IsBoolean()
  @IsOptional()
  collaborationInvite?: boolean;

  @ApiPropertyOptional({ description: 'Notify on system updates' })
  @IsBoolean()
  @IsOptional()
  systemUpdates?: boolean;

  @ApiPropertyOptional({ description: 'Notify on followed-club match alerts (scores / kickoffs)' })
  @IsBoolean()
  @IsOptional()
  matchAlerts?: boolean;

  @ApiPropertyOptional({
    description: 'Email digest frequency',
    enum: ['daily', 'weekly', 'off'],
    default: 'off',
  })
  @IsOptional()
  @IsIn(['daily', 'weekly', 'off'])
  digestPeriod?: 'daily' | 'weekly' | 'off';
}

export class DigestPreviewDto {
  @ApiPropertyOptional({
    description: 'Digest period',
    enum: ['daily', 'weekly'],
    default: 'weekly',
  })
  @IsOptional()
  @IsIn(['daily', 'weekly'])
  period?: 'daily' | 'weekly' = 'weekly';
}

export class NotificationResponseDto {
  @ApiProperty()
  id: string;

  @ApiProperty()
  type: string;

  @ApiPropertyOptional()
  title?: string;

  @ApiPropertyOptional()
  message?: string;

  @ApiPropertyOptional()
  data?: any;

  @ApiPropertyOptional()
  readAt?: Date;

  @ApiProperty()
  createdAt: Date;
}

