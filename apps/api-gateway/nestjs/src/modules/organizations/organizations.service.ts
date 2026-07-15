import {
  BadRequestException,
  ConflictException,
  ForbiddenException,
  Injectable,
  NotFoundException,
} from '@nestjs/common';
import { createHash, randomBytes } from 'crypto';
import { PrismaService } from '../../common/prisma/prisma.service';
import {
  CreateApiKeyDto,
  CreateOrganizationDto,
  InviteMemberDto,
} from './dto/organization.dto';

function slugify(value: string): string {
  return value
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-|-$/g, '')
    .slice(0, 80);
}

function hashApiKey(rawKey: string): string {
  return createHash('sha256').update(rawKey).digest('hex');
}

@Injectable()
export class OrganizationsService {
  constructor(private readonly prisma: PrismaService) {}

  async create(dto: CreateOrganizationDto, userId: string) {
    const baseSlug = slugify(dto.slug?.trim() || dto.name);
    if (!baseSlug) {
      throw new BadRequestException('Organization name must yield a valid slug');
    }

    let slug = baseSlug;
    let attempt = 0;
    while (await this.prisma.organization.findUnique({ where: { slug } })) {
      attempt += 1;
      slug = `${baseSlug}-${attempt}`;
      if (attempt > 20) {
        throw new ConflictException('Could not allocate a unique organization slug');
      }
    }

    return this.prisma.organization.create({
      data: {
        name: dto.name.trim(),
        slug,
        members: {
          create: {
            userId,
            role: 'owner',
          },
        },
      },
      include: {
        members: {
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
        },
      },
    });
  }

  async listForUser(userId: string) {
    const memberships = await this.prisma.organizationMember.findMany({
      where: { userId },
      include: {
        organization: {
          include: {
            _count: { select: { members: true, apiKeys: true, analyses: true } },
          },
        },
      },
      orderBy: { createdAt: 'asc' },
    });

    return memberships.map((m) => ({
      role: m.role,
      joinedAt: m.createdAt,
      organization: m.organization,
    }));
  }

  async assertMembership(
    organizationId: string,
    userId: string,
    roles?: Array<'owner' | 'admin' | 'member'>,
  ) {
    const membership = await this.prisma.organizationMember.findUnique({
      where: {
        organizationId_userId: { organizationId, userId },
      },
    });
    if (!membership) {
      throw new ForbiddenException('Not a member of this organization');
    }
    if (roles && !roles.includes(membership.role as 'owner' | 'admin' | 'member')) {
      throw new ForbiddenException('Insufficient organization role');
    }
    return membership;
  }

  async inviteMember(organizationId: string, dto: InviteMemberDto, actorUserId: string) {
    await this.assertMembership(organizationId, actorUserId, ['owner', 'admin']);

    let targetUserId = dto.userId;
    if (!targetUserId && dto.email) {
      const user = await this.prisma.user.findUnique({ where: { email: dto.email } });
      if (!user) {
        throw new NotFoundException('No user found with that email');
      }
      targetUserId = user.id;
    }
    if (!targetUserId) {
      throw new BadRequestException('Provide userId or email');
    }

    const existing = await this.prisma.organizationMember.findUnique({
      where: {
        organizationId_userId: { organizationId, userId: targetUserId },
      },
    });
    if (existing) {
      throw new ConflictException('User is already a member');
    }

    const role = dto.role ?? 'member';
    return this.prisma.organizationMember.create({
      data: {
        organizationId,
        userId: targetUserId,
        role,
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
  }

  async createApiKey(organizationId: string, dto: CreateApiKeyDto, userId: string) {
    await this.assertMembership(organizationId, userId, ['owner', 'admin']);

    const rawKey = `fak_${randomBytes(24).toString('hex')}`;
    const keyHash = hashApiKey(rawKey);
    const keyPrefix = rawKey.slice(0, 10);

    const record = await this.prisma.apiKey.create({
      data: {
        organizationId,
        name: dto.name.trim(),
        keyHash,
        keyPrefix,
        createdBy: userId,
      },
    });

    return {
      id: record.id,
      name: record.name,
      keyPrefix: record.keyPrefix,
      createdAt: record.createdAt,
      // Returned once — store securely
      apiKey: rawKey,
    };
  }

  async listApiKeys(organizationId: string, userId: string) {
    await this.assertMembership(organizationId, userId, ['owner', 'admin', 'member']);

    const keys = await this.prisma.apiKey.findMany({
      where: { organizationId },
      orderBy: { createdAt: 'desc' },
      select: {
        id: true,
        name: true,
        keyPrefix: true,
        createdAt: true,
        revokedAt: true,
        lastUsedAt: true,
        createdBy: true,
      },
    });

    return keys;
  }

  async revokeApiKey(organizationId: string, keyId: string, userId: string) {
    await this.assertMembership(organizationId, userId, ['owner', 'admin']);

    const key = await this.prisma.apiKey.findFirst({
      where: { id: keyId, organizationId },
    });
    if (!key) {
      throw new NotFoundException('API key not found');
    }
    if (key.revokedAt) {
      return key;
    }

    return this.prisma.apiKey.update({
      where: { id: keyId },
      data: { revokedAt: new Date() },
    });
  }

  /** Used by ApiKeyGuard — hash compare against stored keys. */
  async validateRawApiKey(rawKey: string) {
    if (!rawKey?.startsWith('fak_')) {
      return null;
    }
    const keyHash = hashApiKey(rawKey);
    const record = await this.prisma.apiKey.findFirst({
      where: { keyHash, revokedAt: null },
      include: {
        organization: { select: { id: true, name: true, slug: true } },
      },
    });
    if (!record) {
      return null;
    }

    await this.prisma.apiKey.update({
      where: { id: record.id },
      data: { lastUsedAt: new Date() },
    });

    return {
      apiKeyId: record.id,
      organizationId: record.organizationId,
      organization: record.organization,
    };
  }
}
