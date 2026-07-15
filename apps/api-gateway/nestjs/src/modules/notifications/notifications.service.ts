import { Injectable, NotFoundException, BadRequestException, Logger } from '@nestjs/common';
import { PrismaService } from '../../common/prisma/prisma.service';
import { EmailService } from '../../common/email/email.service';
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
  matchAlerts: true,
  digestPeriod: 'off' as const,
};

@Injectable()
export class NotificationsService {
  private readonly logger = new Logger(NotificationsService.name);

  constructor(
    private prisma: PrismaService,
    private emailService: EmailService,
  ) {}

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

  private async buildDigest(userId: string, period: 'daily' | 'weekly' = 'weekly') {
    const days = period === 'daily' ? 1 : 7;
    const since = new Date();
    since.setDate(since.getDate() - days);

    const [completedAnalyses, unreadCount, recentExports, matchAlerts, user, prefs] =
      await Promise.all([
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
        this.prisma.notification.count({
          where: {
            userId,
            type: NotificationType.MATCH_ALERT,
            createdAt: { gte: since },
          },
        }),
        this.prisma.user.findUnique({
          where: { id: userId },
          select: { firstName: true, username: true, email: true },
        }),
        this.prisma.userPreferences.findUnique({
          where: { userId },
          select: { notifications: true, favorites: true },
        }),
      ]);

    const displayName = user?.firstName ?? user?.username ?? 'there';
    const periodLabel = period === 'daily' ? 'daily' : 'weekly';
    const favoritesJson = (prefs?.favorites as { teams?: Array<{ name?: string }> } | null) ?? {};
    const favoriteTeams = Array.isArray(favoritesJson.teams)
      ? favoritesJson.teams.slice(0, 5)
      : [];
    const clubNames = favoriteTeams.map((t) => t.name).filter(Boolean).join(', ');

    const subject = `Your ${periodLabel} football analysis digest`;
    const htmlBody = `
      <h1>Hi ${displayName},</h1>
      <p>Here is your ${periodLabel} summary:</p>
      <ul>
        <li><strong>${completedAnalyses}</strong> analyses completed</li>
        <li><strong>${recentExports}</strong> exports created</li>
        <li><strong>${unreadCount}</strong> unread notifications</li>
        <li><strong>${matchAlerts}</strong> club match alerts</li>
        ${clubNames ? `<li>Following: ${clubNames}</li>` : ''}
      </ul>
    `.trim();
    const textBody = [
      `Hi ${displayName},`,
      `Your ${periodLabel} football analysis digest:`,
      `- ${completedAnalyses} analyses completed`,
      `- ${recentExports} exports created`,
      `- ${unreadCount} unread notifications`,
      `- ${matchAlerts} club match alerts`,
      clubNames ? `- Following: ${clubNames}` : null,
    ]
      .filter(Boolean)
      .join('\n');

    return {
      user,
      period,
      subject,
      htmlBody,
      textBody,
      summary: {
        analysesCompleted: completedAnalyses,
        exportsCreated: recentExports,
        unreadNotifications: unreadCount,
        matchAlerts,
        followedClubs: favoriteTeams.length,
      },
      generatedAt: new Date().toISOString(),
    };
  }

  async previewDigest(userId: string, period: 'daily' | 'weekly' = 'weekly') {
    const digest = await this.buildDigest(userId, period);
    return {
      period: digest.period,
      subject: digest.subject,
      htmlPreview: `${digest.htmlBody}\n<p><em>Preview only — use Send digest to deliver via Resend/SMTP.</em></p>`,
      summary: digest.summary,
      generatedAt: digest.generatedAt,
      emailSent: false,
      emailConfigured: this.emailService.isConfigured(),
      recipientConfigured: Boolean(digest.user?.email),
      isPreview: true,
      message: 'Preview only — no email was sent.',
    };
  }

  async sendDigest(userId: string, period: 'daily' | 'weekly' = 'weekly') {
    const settings = await this.getSettings(userId);
    if (settings.settings.email === false) {
      throw new BadRequestException('Email notifications are disabled in your settings');
    }

    const digest = await this.buildDigest(userId, period);
    if (!digest.user?.email) {
      throw new BadRequestException('No email address on your account');
    }
    if (!this.emailService.isConfigured()) {
      return {
        period: digest.period,
        subject: digest.subject,
        htmlPreview: digest.htmlBody,
        summary: digest.summary,
        generatedAt: digest.generatedAt,
        emailSent: false,
        emailConfigured: false,
        recipientConfigured: true,
        message:
          'Email provider not configured. Set RESEND_API_KEY or SMTP_URL on the Nest gateway.',
      };
    }

    const delivery = await this.emailService.send({
      to: digest.user.email,
      subject: digest.subject,
      text: digest.textBody,
      html: digest.htmlBody,
    });

    if (!delivery.sent) {
      this.logger.warn(`Digest email failed for ${userId}: ${delivery.error}`);
    } else {
      this.logger.log(`Digest email sent to ${digest.user.email} via ${delivery.provider}`);
    }

    return {
      period: digest.period,
      subject: digest.subject,
      htmlPreview: digest.htmlBody,
      summary: digest.summary,
      generatedAt: digest.generatedAt,
      emailSent: delivery.sent,
      emailConfigured: true,
      recipientConfigured: true,
      provider: delivery.provider,
      messageId: delivery.messageId,
      message: delivery.sent
        ? `Digest sent via ${delivery.provider}`
        : delivery.error || 'Email send failed',
    };
  }
}

