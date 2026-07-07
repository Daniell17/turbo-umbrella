import { Injectable, NotFoundException, BadRequestException, Logger } from '@nestjs/common';
import { PrismaService } from '../../common/prisma/prisma.service';
import {
  CreateNotificationDto,
  NotificationQueryDto,
  NotificationSettingsDto,
  NotificationType,
} from './dto/notification.dto';

const DEFAULT_NOTIFICATION_SETTINGS = {
  email: true,
  push: true,
  analysisComplete: true,
  collaborationInvite: true,
  systemUpdates: false,
  digestPeriod: 'off' as const,
};

@Injectable()
export class NotificationsService {
  private readonly logger = new Logger(NotificationsService.name);

  constructor(private prisma: PrismaService) {}

  async getSettings(userId: string) {
    const preferences = await this.prisma.userPreferences.findUnique({
      where: { userId },
      select: { notifications: true },
    });

    const stored =
      (preferences?.notifications as Record<string, boolean | string> | null) ?? {};
    return {
      settings: { ...DEFAULT_NOTIFICATION_SETTINGS, ...stored },
    };
  }

  async updateSettings(userId: string, settings: NotificationSettingsDto) {
    const current = await this.getSettings(userId);
    const merged = { ...current.settings, ...settings };

    await this.prisma.userPreferences.upsert({
      where: { userId },
      update: {
        notifications: merged,
        updatedAt: new Date(),
      },
      create: {
        userId,
        theme: 'dark',
        language: 'en',
        notifications: merged,
      },
    });

    return { settings: merged };
  }

  async create(createNotificationDto: CreateNotificationDto) {
    const notification = await this.prisma.notification.create({
      data: {
        userId: createNotificationDto.userId,
        type: createNotificationDto.type,
        title: createNotificationDto.title,
        message: createNotificationDto.message,
        data: createNotificationDto.data || {},
      },
    });

    this.logger.log(`Notification created: ${notification.id} for user ${createNotificationDto.userId}`);
    return notification;
  }

  async createForUser(userId: string, type: NotificationType, data: {
    title?: string;
    message?: string;
    data?: any;
  }) {
    return this.create({
      userId,
      type,
      title: data.title,
      message: data.message,
      data: data.data,
    });
  }

  async findAll(userId: string, query: NotificationQueryDto) {
    const where: any = {
      userId,
    };

    if (query.type) {
      where.type = query.type;
    }

    if (query.unreadOnly) {
      where.readAt = null;
    }

    const [notifications, total, unreadCount] = await Promise.all([
      this.prisma.notification.findMany({
        where,
        orderBy: { createdAt: 'desc' },
        skip: query.skip || 0,
        take: query.limit || 20,
      }),
      this.prisma.notification.count({ where }),
      this.prisma.notification.count({
        where: {
          userId,
          readAt: null,
        },
      }),
    ]);

    return {
      notifications,
      total,
      unreadCount,
      skip: query.skip || 0,
      limit: query.limit || 20,
      hasMore: (query.skip || 0) + (query.limit || 20) < total,
    };
  }

  async findOne(id: string, userId: string) {
    const notification = await this.prisma.notification.findFirst({
      where: {
        id,
        userId,
      },
    });

    if (!notification) {
      throw new NotFoundException('Notification not found');
    }

    return notification;
  }

  async markAsRead(id: string, userId: string) {
    const notification = await this.prisma.notification.findFirst({
      where: {
        id,
        userId,
      },
    });

    if (!notification) {
      throw new NotFoundException('Notification not found');
    }

    if (notification.readAt) {
      return notification;
    }

    const updated = await this.prisma.notification.update({
      where: { id },
      data: {
        readAt: new Date(),
      },
    });

    return updated;
  }

  async markAllAsRead(userId: string) {
    const result = await this.prisma.notification.updateMany({
      where: {
        userId,
        readAt: null,
      },
      data: {
        readAt: new Date(),
      },
    });

    return {
      message: 'All notifications marked as read',
      count: result.count,
    };
  }

  async getUnreadCount(userId: string) {
    const count = await this.prisma.notification.count({
      where: {
        userId,
        readAt: null,
      },
    });

    return { unreadCount: count };
  }

  async remove(id: string, userId: string) {
    const notification = await this.prisma.notification.findFirst({
      where: {
        id,
        userId,
      },
    });

    if (!notification) {
      throw new NotFoundException('Notification not found');
    }

    await this.prisma.notification.delete({
      where: { id },
    });

    return { message: 'Notification deleted successfully' };
  }

  async removeAll(userId: string, readOnly: boolean = false) {
    const where: any = { userId };
    if (readOnly) {
      where.readAt = { not: null };
    }

    const result = await this.prisma.notification.deleteMany({ where });

    return {
      message: readOnly ? 'All read notifications deleted' : 'All notifications deleted',
      count: result.count,
    };
  }

  async previewDigest(userId: string, period: 'daily' | 'weekly' = 'weekly') {
    const days = period === 'daily' ? 1 : 7;
    const since = new Date();
    since.setDate(since.getDate() - days);

    const [completedAnalyses, unreadCount, recentExports, user] = await Promise.all([
      this.prisma.analysis.count({
        where: {
          userId,
          status: 'completed',
          completedAt: { gte: since },
        },
      }),
      this.prisma.notification.count({
        where: { userId, readAt: null },
      }),
      this.prisma.dataExport.count({
        where: { userId, createdAt: { gte: since } },
      }),
      this.prisma.user.findUnique({
        where: { id: userId },
        select: { firstName: true, username: true, email: true },
      }),
    ]);

    const displayName = user?.firstName ?? user?.username ?? 'there';
    const periodLabel = period === 'daily' ? 'daily' : 'weekly';

    const subject = `Your ${periodLabel} football analysis digest`;
    const htmlPreview = `
      <h1>Hi ${displayName},</h1>
      <p>Here is your ${periodLabel} summary:</p>
      <ul>
        <li><strong>${completedAnalyses}</strong> analyses completed</li>
        <li><strong>${recentExports}</strong> exports created</li>
        <li><strong>${unreadCount}</strong> unread notifications</li>
      </ul>
      <p><em>This is a preview stub — no email was sent.</em></p>
    `.trim();

    return {
      period,
      subject,
      htmlPreview,
      summary: {
        analysesCompleted: completedAnalyses,
        exportsCreated: recentExports,
        unreadNotifications: unreadCount,
      },
      generatedAt: new Date().toISOString(),
      emailSent: false,
    };
  }
}

