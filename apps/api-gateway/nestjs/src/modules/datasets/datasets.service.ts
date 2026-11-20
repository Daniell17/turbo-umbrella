import { ForbiddenException, Injectable, NotFoundException } from '@nestjs/common';
import { PrismaService } from '../../common/prisma/prisma.service';
import { normalizeTagDataset } from './dataset.normalize';
import { UploadTagDatasetDto } from './dto/upload-dataset.dto';

@Injectable()
export class DatasetsService {
  constructor(private readonly prisma: PrismaService) {}

  private async organizationIds(userId: string): Promise<string[]> {
    const rows = await this.prisma.organizationMember.findMany({
      where: { userId },
      select: { organizationId: true },
    });
    return rows.map((row) => row.organizationId);
  }

  async upload(userId: string, dto: UploadTagDatasetDto) {
    if (dto.organizationId) {
      const member = await this.prisma.organizationMember.findUnique({
        where: {
          organizationId_userId: { organizationId: dto.organizationId, userId },
        },
      });
      if (!member) throw new ForbiddenException('You are not a member of that organization');
    }
    const payload = normalizeTagDataset(dto.payload);
    return this.prisma.tagDataset.create({
      data: {
        userId,
        organizationId: dto.organizationId ?? null,
        name: dto.name.trim(),
        schemaVersion: payload.schema,
        payload: payload as any,
        eventCount: payload.events.length,
      },
      select: {
        id: true,
        name: true,
        schemaVersion: true,
        eventCount: true,
        organizationId: true,
        createdAt: true,
      },
    });
  }

  async list(userId: string) {
    const orgs = await this.organizationIds(userId);
    return this.prisma.tagDataset.findMany({
      where: {
        OR: [{ userId }, ...(orgs.length ? [{ organizationId: { in: orgs } }] : [])],
      },
      orderBy: { createdAt: 'desc' },
      take: 100,
      select: {
        id: true,
        name: true,
        schemaVersion: true,
        eventCount: true,
        organizationId: true,
        userId: true,
        createdAt: true,
      },
    });
  }

  async get(userId: string, id: string) {
    const orgs = await this.organizationIds(userId);
    const row = await this.prisma.tagDataset.findFirst({
      where: {
        id,
        OR: [{ userId }, ...(orgs.length ? [{ organizationId: { in: orgs } }] : [])],
      },
    });
    if (!row) throw new NotFoundException('Dataset not found');
    return row;
  }
}
