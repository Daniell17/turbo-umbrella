import {
  Controller,
  Get,
  Post,
  Put,
  Delete,
  Param,
  Query,
  Body,
  UseGuards,
  Request,
  HttpCode,
  HttpStatus,
} from '@nestjs/common';
import {
  ApiTags,
  ApiOperation,
  ApiResponse,
  ApiBearerAuth,
  ApiQuery,
} from '@nestjs/swagger';
import { NotificationsService } from './notifications.service';
import { JwtAuthGuard } from '../auth/guards/auth.guards';
import { Roles } from '../../common/decorators/roles.decorator';
import { RolesGuard } from '../../common/guards/roles.guard';
import {
  CreateNotificationDto,
  NotificationQueryDto,
  NotificationResponseDto,
  NotificationSettingsDto,
  DigestPreviewDto,
  NotificationType,
} from './dto/notification.dto';

@ApiTags('Notifications')
@Controller('notifications')
@UseGuards(JwtAuthGuard)
@ApiBearerAuth()
export class NotificationsController {
  constructor(private readonly notificationsService: NotificationsService) {}

  @Post()
  @UseGuards(RolesGuard)
  @Roles('admin')
  @HttpCode(HttpStatus.CREATED)
  @ApiOperation({ summary: 'Create a notification (Admin only)' })
  @ApiResponse({ status: 201, description: 'Notification created successfully' })
  async create(@Body() createNotificationDto: CreateNotificationDto) {
    return {
      message: 'Notification created successfully',
      data: await this.notificationsService.create(createNotificationDto),
    };
  }

  @Post('me')
  @HttpCode(HttpStatus.CREATED)
  @ApiOperation({ summary: 'Create a notification for the authenticated user (match alerts, etc.)' })
  async createForMe(
    @Request() req,
    @Body()
    body: { type?: NotificationType; title?: string; message?: string; data?: Record<string, unknown> },
  ) {
    const type = body.type ?? NotificationType.MATCH_ALERT;
    const data = await this.notificationsService.createForUser(req.user.id, type, {
      title: body.title,
      message: body.message,
      data: body.data,
    });
    return { message: 'Notification created successfully', data };
  }

  @Get()
  @ApiOperation({ summary: 'Get all notifications for the authenticated user' })
  @ApiQuery({ name: 'skip', required: false, type: Number })
  @ApiQuery({ name: 'limit', required: false, type: Number })
  @ApiQuery({ name: 'type', required: false, enum: ['analysis_complete', 'analysis_failed', 'collaboration_invite', 'system_alert', 'comment_reply', 'analysis_shared', 'match_alert'] })
  @ApiQuery({ name: 'unreadOnly', required: false, type: Boolean })
  @ApiResponse({ status: 200, description: 'Notifications retrieved successfully' })
  async findAll(@Request() req, @Query() query: NotificationQueryDto) {
    return await this.notificationsService.findAll(req.user.id, query);
  }

  @Get('unread-count')
  @ApiOperation({ summary: 'Get unread notification count' })
  @ApiResponse({ status: 200, description: 'Unread count retrieved successfully' })
  async getUnreadCount(@Request() req) {
    return await this.notificationsService.getUnreadCount(req.user.id);
  }

  @Get('settings')
  @ApiOperation({ summary: 'Get notification channel preferences' })
  @ApiResponse({ status: 200, description: 'Notification settings retrieved' })
  async getSettings(@Request() req) {
    return await this.notificationsService.getSettings(req.user.id);
  }

  @Post('settings')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ summary: 'Update notification channel preferences' })
  @ApiResponse({ status: 200, description: 'Notification settings updated' })
  async updateSettings(@Request() req, @Body() settings: NotificationSettingsDto) {
    return {
      message: 'Notification settings updated',
      ...(await this.notificationsService.updateSettings(req.user.id, settings)),
    };
  }

  @Post('digest/preview')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ summary: 'Preview email digest (no email sent)' })
  @ApiResponse({ status: 200, description: 'Sample digest payload' })
  async previewDigest(@Request() req, @Body() body: DigestPreviewDto) {
    return {
      data: await this.notificationsService.previewDigest(req.user.id, body.period),
    };
  }

  @Post('digest/send')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({
    summary: 'Send email digest now via Resend/SMTP',
    description:
      'Requires RESEND_API_KEY or SMTP_URL. Schedule via cron hitting this endpoint with a user JWT, or call from Settings.',
  })
  @ApiResponse({ status: 200, description: 'Digest send attempted' })
  async sendDigest(@Request() req, @Body() body: DigestPreviewDto) {
    return {
      data: await this.notificationsService.sendDigest(req.user.id, body.period),
    };
  }

  @Get(':id')
  @ApiOperation({ summary: 'Get notification by ID' })
  @ApiResponse({ status: 200, description: 'Notification retrieved successfully' })
  @ApiResponse({ status: 404, description: 'Notification not found' })
  async findOne(@Param('id') id: string, @Request() req) {
    return {
      data: await this.notificationsService.findOne(id, req.user.id),
    };
  }

  @Post(':id/read')
  @Put(':id/read')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ summary: 'Mark notification as read' })
  @ApiResponse({ status: 200, description: 'Notification marked as read' })
  @ApiResponse({ status: 404, description: 'Notification not found' })
  async markAsRead(@Param('id') id: string, @Request() req) {
    return {
      message: 'Notification marked as read',
      data: await this.notificationsService.markAsRead(id, req.user.id),
    };
  }

  @Post('mark-all-read')
  @Put('mark-all-read')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ summary: 'Mark all notifications as read' })
  @ApiResponse({ status: 200, description: 'All notifications marked as read' })
  async markAllAsRead(@Request() req) {
    return await this.notificationsService.markAllAsRead(req.user.id);
  }

  @Delete(':id')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ summary: 'Delete notification' })
  @ApiResponse({ status: 200, description: 'Notification deleted successfully' })
  @ApiResponse({ status: 404, description: 'Notification not found' })
  async remove(@Param('id') id: string, @Request() req) {
    return await this.notificationsService.remove(id, req.user.id);
  }

  @Delete()
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ summary: 'Delete all notifications (optionally only read ones)' })
  @ApiQuery({ name: 'readOnly', required: false, type: Boolean })
  @ApiResponse({ status: 200, description: 'Notifications deleted successfully' })
  async removeAll(@Request() req, @Query('readOnly') readOnly?: boolean) {
    return await this.notificationsService.removeAll(req.user.id, readOnly || false);
  }
}

