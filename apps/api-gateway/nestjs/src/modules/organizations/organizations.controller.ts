import {
  Body,
  Controller,
  Delete,
  Get,
  HttpCode,
  HttpStatus,
  Param,
  ParseUUIDPipe,
  Post,
  Request,
  UseGuards,
} from '@nestjs/common';
import { ApiBearerAuth, ApiHeader, ApiOperation, ApiResponse, ApiTags } from '@nestjs/swagger';
import { JwtAuthGuard } from '../auth/guards/auth.guards';
import { ApiKeyGuard } from '../../common/guards/api-key.guard';
import { OrganizationsService } from './organizations.service';
import {
  CreateApiKeyDto,
  CreateOrganizationDto,
  InviteMemberDto,
} from './dto/organization.dto';

/** Public API-key probe so Workspace-created keys can authenticate something. */
@ApiTags('Organizations')
@Controller('organizations')
export class OrganizationsApiKeyController {
  constructor(private readonly organizationsService: OrganizationsService) {}

  @Get('me')
  @UseGuards(ApiKeyGuard)
  @ApiHeader({ name: 'X-API-Key', required: true })
  @ApiOperation({ summary: 'Resolve organization from X-API-Key (no JWT)' })
  async me(@Request() req) {
    return {
      organizationId: req.organizationId,
      organization: req.apiKey?.organization ?? null,
      keyId: req.apiKey?.apiKeyId ?? null,
    };
  }
}

@ApiTags('Organizations')
@Controller('organizations')
@UseGuards(JwtAuthGuard)
@ApiBearerAuth()
export class OrganizationsController {
  constructor(private readonly organizationsService: OrganizationsService) {}

  @Post()
  @ApiOperation({ summary: 'Create an organization (caller becomes owner)' })
  @ApiResponse({ status: 201, description: 'Organization created' })
  async create(@Body() dto: CreateOrganizationDto, @Request() req) {
    return this.organizationsService.create(dto, req.user.id);
  }

  @Get()
  @ApiOperation({ summary: 'List organizations for the current user' })
  async list(@Request() req) {
    return this.organizationsService.listForUser(req.user.id);
  }

  @Post(':id/members')
  @ApiOperation({ summary: 'Invite a member by userId or email' })
  async inviteMember(
    @Param('id', ParseUUIDPipe) id: string,
    @Body() dto: InviteMemberDto,
    @Request() req,
  ) {
    return this.organizationsService.inviteMember(id, dto, req.user.id);
  }

  @Post(':id/api-keys')
  @ApiOperation({ summary: 'Create an API key (returned once in plaintext)' })
  async createApiKey(
    @Param('id', ParseUUIDPipe) id: string,
    @Body() dto: CreateApiKeyDto,
    @Request() req,
  ) {
    return this.organizationsService.createApiKey(id, dto, req.user.id);
  }

  @Get(':id/api-keys')
  @ApiOperation({ summary: 'List API keys for an organization (prefixes only)' })
  async listApiKeys(@Param('id', ParseUUIDPipe) id: string, @Request() req) {
    return this.organizationsService.listApiKeys(id, req.user.id);
  }

  @Delete(':id/api-keys/:keyId')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ summary: 'Revoke an API key' })
  async revokeApiKey(
    @Param('id', ParseUUIDPipe) id: string,
    @Param('keyId', ParseUUIDPipe) keyId: string,
    @Request() req,
  ) {
    return this.organizationsService.revokeApiKey(id, keyId, req.user.id);
  }
}
