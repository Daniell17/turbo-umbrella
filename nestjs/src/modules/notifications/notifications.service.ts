import { Injectable, NotFoundException, BadRequestException, Logger } from '@nestjs/common';
import { PrismaService } from '../../common/prisma/prisma.service';
import {
  CreateNotificationDto,
  NotificationQueryDto,
  NotificationType,
} from './dto/notification.dto';

@Injectable()
export class NotificationsService {
  private readonly logger = new Logger(NotificationsService.name);

  constructor(private prisma: PrismaService) {}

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
}

