import {
  Controller,
  Get,
  Post,
  Put,
  Delete,
  Param,
  Body,
  UseGuards,
  Request,
  HttpCode,
  HttpStatus,
  BadRequestException,
} from '@nestjs/common';
import {
  ApiTags,
  ApiOperation,
  ApiResponse,
  ApiBearerAuth,
} from '@nestjs/swagger';
import { CollaborationService } from './collaboration.service';
import { JwtAuthGuard } from '../auth/guards/auth.guards';

@ApiTags('Collaboration')
@Controller('collaboration')
@UseGuards(JwtAuthGuard)
@ApiBearerAuth()
export class CollaborationController {
  constructor(private readonly collaborationService: CollaborationService) {}

  @Post('analyses/:analysisId/invite')
  @HttpCode(HttpStatus.CREATED)
  @ApiOperation({ summary: 'Invite user to collaborate on analysis' })
  @ApiResponse({ status: 201, description: 'Invitation sent successfully' })
  async inviteUser(
    @Param('analysisId') analysisId: string,
    @Body() body: { email?: string; userId?: string; role?: string },
    @Request() req,
  ) {
    const role = body.role || 'viewer';

    if (body.email) {
      const result = await this.collaborationService.inviteByEmail(
        analysisId,
        req.user.id,
        body.email,
        role,
      );
      return {
        message:
          result.emailDelivery === 'none' || result.status === 'pending'
            ? result.message || 'Invite created — copy the link (email was not sent)'
            : 'Invitation sent successfully',
        data: result,
      };
    }

    if (!body.userId) {
      throw new BadRequestException('email or userId is required');
    }

    return {
      message: 'Invitation sent successfully',
      data: {
        status: 'invited' as const,
        collaborator: await this.collaborationService.inviteUser(
          analysisId,
          req.user.id,
          body.userId,
          role,
        ),
      },
    };
  }

  @Post('invites/:collaboratorId/accept')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ summary: 'Accept collaboration invitation' })
  @ApiResponse({ status: 200, description: 'Invitation accepted' })
  async acceptInvite(
    @Param('collaboratorId') collaboratorId: string,
    @Request() req,
  ) {
    return {
      message: 'Invitation accepted',
      data: await this.collaborationService.acceptInvite(collaboratorId, req.user.id),
    };
  }

  @Put('collaborators/:collaboratorId/role')
  @ApiOperation({ summary: 'Update collaborator role' })
  @ApiResponse({ status: 200, description: 'Role updated successfully' })
  async updateRole(
    @Param('collaboratorId') collaboratorId: string,
    @Body() body: { role: string },
    @Request() req,
  ) {
    return {
      message: 'Role updated successfully',
      data: await this.collaborationService.updateRole(
        collaboratorId,
        body.role,
        req.user.id,
      ),
    };
  }

  @Delete('collaborators/:collaboratorId')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ summary: 'Remove collaborator' })
  @ApiResponse({ status: 200, description: 'Collaborator removed successfully' })
  async removeCollaborator(
    @Param('collaboratorId') collaboratorId: string,
    @Request() req,
  ) {
    return await this.collaborationService.removeCollaborator(
      collaboratorId,
      req.user.id,
    );
  }

  @Get('analyses/:analysisId/collaborators')
  @ApiOperation({ summary: 'Get all collaborators for an analysis' })
  @ApiResponse({ status: 200, description: 'Collaborators retrieved successfully' })
  async getCollaborators(
    @Param('analysisId') analysisId: string,
    @Request() req,
  ) {
    return {
      data: await this.collaborationService.getCollaborators(analysisId, req.user.id),
    };
  }

  @Get('analyses/:analysisId/activity')
  @ApiOperation({ summary: 'Recent activity feed (comments and shares) for an analysis' })
  @ApiResponse({ status: 200, description: 'Activity feed retrieved successfully' })
  async getActivityFeed(
    @Param('analysisId') analysisId: string,
    @Request() req,
  ) {
    return {
      data: await this.collaborationService.getActivityFeed(analysisId, req.user.id),
    };
  }
}

