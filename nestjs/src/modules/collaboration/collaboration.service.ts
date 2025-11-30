import {
  Injectable,
  NotFoundException,
  ForbiddenException,
  BadRequestException,
  Logger,
} from '@nestjs/common';
import { PrismaService } from '../../common/prisma/prisma.service';
import { NotificationsService } from '../notifications/notifications.service';

@Injectable()
export class CollaborationService {
  private readonly logger = new Logger(CollaborationService.name);

  constructor(
    private prisma: PrismaService,
    private notificationsService: NotificationsService,
  ) {}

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
    const analysis = await this.prisma.analysis.findFirst({
      where: {
        id: analysisId,
        OR: [
          { userId },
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

    return await this.prisma.analysisCollaborator.findMany({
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
}

