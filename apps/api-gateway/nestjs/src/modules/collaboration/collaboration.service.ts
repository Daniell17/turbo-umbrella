import {
  Injectable,
  NotFoundException,
  ForbiddenException,
  BadRequestException,
  Logger,
} from '@nestjs/common';
import { randomBytes } from 'crypto';
import { PrismaService } from '../../common/prisma/prisma.service';
import { NotificationsService } from '../notifications/notifications.service';
import { EmailService } from '../../common/email/email.service';

@Injectable()
export class CollaborationService {
  private readonly logger = new Logger(CollaborationService.name);

  constructor(
    private prisma: PrismaService,
    private notificationsService: NotificationsService,
    private emailService: EmailService,
  ) {}

  async inviteByEmail(
    analysisId: string,
    ownerId: string,
    email: string,
    role: string = 'viewer',
  ) {
    const normalizedEmail = email.trim().toLowerCase();
    if (!normalizedEmail) {
      throw new BadRequestException('email is required');
    }

    const analysis = await this.prisma.analysis.findFirst({
      where: { id: analysisId, userId: ownerId },
    });

    if (!analysis) {
      throw new NotFoundException('Analysis not found');
    }

    const user = await this.prisma.user.findFirst({
      where: { email: normalizedEmail },
      select: { id: true, email: true, username: true, firstName: true, lastName: true },
    });

    if (user) {
      const collaborator = await this.inviteUser(analysisId, ownerId, user.id, role);
      const inviteLink = `${process.env.FRONTEND_URL || 'http://localhost:3000'}/analysis/${analysisId}`;
      const delivery = await this.emailService.send({
        to: normalizedEmail,
        subject: `You're invited to collaborate: ${analysis.title}`,
        text: `You've been invited to collaborate on "${analysis.title}".\n\nOpen: ${inviteLink}\n\nRole: ${role}`,
      });
      return {
        status: 'invited' as const,
        collaborator,
        emailSent: delivery.sent,
        emailDelivery: delivery.provider,
        inviteLink,
        inviteUrl: inviteLink,
        message: delivery.sent
          ? 'Collaborator notified in-app and by email.'
          : 'Collaborator notified in-app. Copy the invite link to share manually — email was not sent (configure RESEND_API_KEY or SMTP_URL).',
      };
    }

    const expiresAt = new Date();
    expiresAt.setDate(expiresAt.getDate() + 30);
    const token = randomBytes(24).toString('base64url');
    const shareLink = await this.prisma.analysisShareLink.create({
      data: {
        analysisId,
        token,
        createdBy: ownerId,
        expiresAt,
      },
    });

    const frontendBase = process.env.FRONTEND_URL || 'http://localhost:3000';
    const inviteLink = `${frontendBase.replace(/\/$/, '')}/analysis/shared/${shareLink.token}`;

    const delivery = await this.emailService.send({
      to: normalizedEmail,
      subject: `You're invited to view: ${analysis.title}`,
      text: `You've been invited to view "${analysis.title}".\n\nOpen: ${inviteLink}\n\nRole: ${role}`,
    });

    return {
      status: 'pending' as const,
      type: 'email_invite' as const,
      email: normalizedEmail,
      role,
      analysisId,
      analysisTitle: analysis.title,
      invitedBy: ownerId,
      invitedAt: new Date().toISOString(),
      emailSent: delivery.sent,
      emailDelivery: delivery.provider,
      inviteToken: shareLink.token,
      inviteLink,
      inviteUrl: inviteLink,
      message: delivery.sent
        ? 'Invite email sent. The recipient can open the link even before registering.'
        : 'No registered user for this email yet. Copy the invite link and share it manually — email was not sent (configure RESEND_API_KEY or SMTP_URL).',
    };
  }

  async inviteUser(
    analysisId: string,
    userId: string,
    invitedUserId: string,
    role: string = 'viewer',
  ) {
    const analysis = await this.prisma.analysis.findFirst({
      where: { id: analysisId, userId },
    });

    if (!analysis) {
      throw new NotFoundException('Analysis not found');
    }

    const existing = await this.prisma.analysisCollaborator.findFirst({
      where: {
        analysisId,
        userId: invitedUserId,
      },
    });

    if (existing) {
      throw new BadRequestException('User is already a collaborator');
    }

    const collaborator = await this.prisma.analysisCollaborator.create({
      data: {
        analysisId,
        userId: invitedUserId,
        role,
        invitedBy: userId,
        status: 'pending',
      },
      include: {
        user: {
          select: {
            id: true,
            email: true,
            username: true,
            firstName: true,
            lastName: true,
          },
        },
      },
    });

    await this.notificationsService.createForUser(
      invitedUserId,
      'collaboration_invite' as any,
      {
        title: 'Collaboration Invitation',
        message: `You have been invited to collaborate on analysis: ${analysis.title}`,
        data: {
          analysisId,
          collaboratorId: collaborator.id,
          role,
        },
      },
    );

    return collaborator;
  }

  async acceptInvite(collaboratorId: string, userId: string) {
    const collaborator = await this.prisma.analysisCollaborator.findFirst({
      where: {
        id: collaboratorId,
        userId,
      },
      include: {
        analysis: true,
      },
    });

    if (!collaborator) {
      throw new NotFoundException('Invitation not found');
    }

    if (collaborator.status !== 'pending') {
      throw new BadRequestException('Invitation already processed');
    }

    const updated = await this.prisma.analysisCollaborator.update({
      where: { id: collaboratorId },
      data: {
        status: 'accepted',
        acceptedAt: new Date(),
      },
    });

    return updated;
  }

  async updateRole(
    collaboratorId: string,
    newRole: string,
    requesterId: string,
  ) {
    const collaborator = await this.prisma.analysisCollaborator.findFirst({
      where: { id: collaboratorId },
      include: { analysis: true },
    });

    if (!collaborator) {
      throw new NotFoundException('Collaborator not found');
    }

    const requester = await this.prisma.analysisCollaborator.findFirst({
      where: {
        analysisId: collaborator.analysisId,
        userId: requesterId,
        role: 'admin',
      },
    });

    if (!requester && collaborator.analysis.userId !== requesterId) {
      throw new ForbiddenException('Only admins can update roles');
    }

    return await this.prisma.analysisCollaborator.update({
      where: { id: collaboratorId },
      data: { role: newRole },
    });
  }

  async removeCollaborator(collaboratorId: string, requesterId: string) {
    const collaborator = await this.prisma.analysisCollaborator.findFirst({
      where: { id: collaboratorId },
      include: { analysis: true },
    });

    if (!collaborator) {
      throw new NotFoundException('Collaborator not found');
    }

    if (
      collaborator.analysis.userId !== requesterId &&
      collaborator.userId !== requesterId
    ) {
      const requester = await this.prisma.analysisCollaborator.findFirst({
        where: {
          analysisId: collaborator.analysisId,
          userId: requesterId,
          role: 'admin',
        },
      });

      if (!requester) {
        throw new ForbiddenException('Not authorized to remove collaborator');
      }
    }

    await this.prisma.analysisCollaborator.delete({
      where: { id: collaboratorId },
    });

    return { message: 'Collaborator removed successfully' };
  }

  async getCollaborators(analysisId: string, userId: string) {
    await this.assertAnalysisAccess(analysisId, userId);

    return this.prisma.analysisCollaborator.findMany({
      where: { analysisId },
      include: {
        user: {
          select: {
            id: true,
            email: true,
            username: true,
            firstName: true,
            lastName: true,
            avatarUrl: true,
          },
        },
      },
    });
  }

  async shareAnalysis(
    analysisId: string,
    ownerId: string,
    body: { user_ids?: string[]; role?: string; message?: string },
  ) {
    const userIds = body.user_ids ?? [];
    if (!userIds.length) {
      throw new BadRequestException('user_ids is required');
    }

    const invites = [];
    for (const invitedUserId of userIds) {
      invites.push(
        await this.inviteUser(analysisId, ownerId, invitedUserId, body.role || 'viewer'),
      );
    }

    return {
      message: body.message || 'Invitations sent successfully',
      data: invites,
    };
  }

  async getComments(
    analysisId: string,
    userId: string,
    skip = 0,
    limit = 20,
  ) {
    await this.assertAnalysisAccess(analysisId, userId);

    const [comments, total] = await Promise.all([
      this.prisma.analysisComment.findMany({
        where: { analysisId, parentCommentId: null },
        include: {
          user: {
            select: {
              id: true,
              username: true,
              firstName: true,
              lastName: true,
              avatarUrl: true,
            },
          },
          replies: {
            include: {
              user: {
                select: {
                  id: true,
                  username: true,
                  firstName: true,
                  lastName: true,
                  avatarUrl: true,
                },
              },
            },
            orderBy: { createdAt: 'asc' },
          },
        },
        orderBy: { createdAt: 'desc' },
        skip,
        take: limit,
      }),
      this.prisma.analysisComment.count({
        where: { analysisId, parentCommentId: null },
      }),
    ]);

    return { comments, total, skip, limit };
  }

  async addComment(
    analysisId: string,
    userId: string,
    content: string,
    parentCommentId?: string,
  ) {
    await this.assertAnalysisAccess(analysisId, userId);

    return this.prisma.analysisComment.create({
      data: {
        analysisId,
        userId,
        content,
        parentCommentId,
      },
      include: {
        user: {
          select: {
            id: true,
            username: true,
            firstName: true,
            lastName: true,
            avatarUrl: true,
          },
        },
      },
    });
  }

  async updateComment(
    analysisId: string,
    commentId: string,
    userId: string,
    content: string,
  ) {
    const comment = await this.prisma.analysisComment.findFirst({
      where: { id: commentId, analysisId, userId },
    });

    if (!comment) {
      throw new NotFoundException('Comment not found');
    }

    return this.prisma.analysisComment.update({
      where: { id: commentId },
      data: { content },
      include: {
        user: {
          select: {
            id: true,
            username: true,
            firstName: true,
            lastName: true,
            avatarUrl: true,
          },
        },
      },
    });
  }

  async deleteComment(analysisId: string, commentId: string, userId: string) {
    const comment = await this.prisma.analysisComment.findFirst({
      where: { id: commentId, analysisId },
      include: { analysis: true },
    });

    if (!comment) {
      throw new NotFoundException('Comment not found');
    }

    if (comment.userId !== userId && comment.analysis.userId !== userId) {
      throw new ForbiddenException('Not authorized to delete this comment');
    }

    await this.prisma.analysisComment.delete({ where: { id: commentId } });
    return { message: 'Comment deleted successfully' };
  }

  async getActivityFeed(analysisId: string, userId: string, limit = 30) {
    await this.assertAnalysisAccess(analysisId, userId);

    const take = Math.min(Math.max(limit, 1), 100);

    const [comments, shares] = await Promise.all([
      this.prisma.analysisComment.findMany({
        where: { analysisId },
        include: {
          user: {
            select: {
              id: true,
              username: true,
              firstName: true,
              lastName: true,
              avatarUrl: true,
            },
          },
        },
        orderBy: { createdAt: 'desc' },
        take,
      }),
      this.prisma.analysisCollaborator.findMany({
        where: { analysisId },
        include: {
          user: {
            select: {
              id: true,
              username: true,
              firstName: true,
              lastName: true,
              avatarUrl: true,
            },
          },
          inviter: {
            select: {
              id: true,
              username: true,
              firstName: true,
              lastName: true,
            },
          },
        },
        orderBy: { invitedAt: 'desc' },
        take,
      }),
    ]);

    const activity = [
      ...comments.map((comment) => ({
        id: `comment-${comment.id}`,
        type: 'comment' as const,
        timestamp: comment.createdAt.toISOString(),
        actor: comment.user,
        data: {
          commentId: comment.id,
          content: comment.content,
          parentCommentId: comment.parentCommentId,
          isResolved: comment.isResolved,
        },
      })),
      ...shares.map((share) => ({
        id: `share-${share.id}`,
        type: 'share' as const,
        timestamp: (share.acceptedAt ?? share.invitedAt).toISOString(),
        actor: share.inviter ?? share.user,
        data: {
          collaboratorId: share.id,
          user: share.user,
          role: share.role,
          status: share.status,
        },
      })),
    ]
      .sort((a, b) => new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime())
      .slice(0, take);

    return { analysisId, activity, total: activity.length };
  }

  private async assertAnalysisAccess(analysisId: string, userId: string) {
    const analysis = await this.prisma.analysis.findFirst({
      where: {
        id: analysisId,
        OR: [
          { userId },
          { isPublic: true },
          {
            collaborators: {
              some: {
                userId,
                status: 'accepted',
              },
            },
          },
        ],
      },
    });

    if (!analysis) {
      throw new NotFoundException('Analysis not found');
    }

    return analysis;
  }
}

