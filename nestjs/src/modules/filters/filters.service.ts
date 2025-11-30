import {
  Injectable,
  NotFoundException,
  ForbiddenException,
  Logger,
} from '@nestjs/common';
import { PrismaService } from '../../common/prisma/prisma.service';
import {
  CreateFilterPresetDto,
  UpdateFilterPresetDto,
  FilterQueryDto,
  FilterType,
} from './dto/filter.dto';

@Injectable()
export class FiltersService {
  private readonly logger = new Logger(FiltersService.name);

  constructor(private prisma: PrismaService) {}

  async create(createFilterPresetDto: CreateFilterPresetDto, userId: string) {
    const filterPreset = await this.prisma.filterPreset.create({
      data: {
        userId,
        name: createFilterPresetDto.name,
        filterType: createFilterPresetDto.filterType,
        filters: createFilterPresetDto.filters,
        isPublic: createFilterPresetDto.isPublic || false,
      },
      include: {
        user: {
          select: {
            id: true,
            username: true,
            firstName: true,
            lastName: true,
          },
        },
      },
    });

    this.logger.log(`Filter preset created: ${filterPreset.id} by user ${userId}`);
    return filterPreset;
  }

  async findAll(userId: string, query: FilterQueryDto) {
    const where: any = {};

    if (query.filterType) {
      where.filterType = query.filterType;
    }

    if (query.publicOnly) {
      where.isPublic = true;
    } else {
      where.OR = [
        { userId },
        { isPublic: true },
      ];
    }

    const [presets, total] = await Promise.all([
      this.prisma.filterPreset.findMany({
        where,
        include: {
          user: {
            select: {
              id: true,
              username: true,
              firstName: true,
              lastName: true,
            },
          },
        },
        orderBy: { createdAt: 'desc' },
        skip: query.skip || 0,
        take: query.limit || 10,
      }),
      this.prisma.filterPreset.count({ where }),
    ]);

    return {
      presets,
      total,
      skip: query.skip || 0,
      limit: query.limit || 10,
      hasMore: (query.skip || 0) + (query.limit || 10) < total,
    };
  }

  async findOne(id: string, userId: string) {
    const preset = await this.prisma.filterPreset.findFirst({
      where: {
        id,
        OR: [
          { userId },
          { isPublic: true },
        ],
      },
      include: {
        user: {
          select: {
            id: true,
            username: true,
            firstName: true,
            lastName: true,
          },
        },
      },
    });

    if (!preset) {
      throw new NotFoundException('Filter preset not found');
    }

    return preset;
  }

  async update(
    id: string,
    updateFilterPresetDto: UpdateFilterPresetDto,
    userId: string,
  ) {
    const preset = await this.prisma.filterPreset.findFirst({
      where: { id, userId },
    });

    if (!preset) {
      throw new NotFoundException('Filter preset not found');
    }

    const updated = await this.prisma.filterPreset.update({
      where: { id },
      data: {
        ...updateFilterPresetDto,
        updatedAt: new Date(),
      },
      include: {
        user: {
          select: {
            id: true,
            username: true,
          },
        },
      },
    });

    return updated;
  }

  async remove(id: string, userId: string) {
    const preset = await this.prisma.filterPreset.findFirst({
      where: { id, userId },
    });

    if (!preset) {
      throw new NotFoundException('Filter preset not found');
    }

    await this.prisma.filterPreset.delete({
      where: { id },
    });

    return { message: 'Filter preset deleted successfully' };
  }

  async applyFilter(filterType: FilterType, filters: any, userId: string) {
    switch (filterType) {
      case FilterType.ANALYSIS:
        return this.applyAnalysisFilter(filters, userId);
      case FilterType.TEAM:
        return this.applyTeamFilter(filters, userId);
      case FilterType.PLAYER:
        return this.applyPlayerFilter(filters, userId);
      default:
        throw new NotFoundException('Invalid filter type');
    }
  }

  private async applyAnalysisFilter(filters: any, userId: string) {
    const where: any = {
      userId,
    };

    if (filters.search) {
      where.OR = [
        { title: { contains: filters.search, mode: 'insensitive' } },
        { description: { contains: filters.search, mode: 'insensitive' } },
      ];
    }

    if (filters.status) {
      where.status = filters.status;
    }

    if (filters.teamId) {
      where.teamId = filters.teamId;
    }

    if (filters.dateFrom || filters.dateTo) {
      where.createdAt = {};
      if (filters.dateFrom) {
        where.createdAt.gte = new Date(filters.dateFrom);
      }
      if (filters.dateTo) {
        where.createdAt.lte = new Date(filters.dateTo);
      }
    }

    return this.prisma.analysis.findMany({
      where,
      orderBy: { createdAt: 'desc' },
      take: filters.limit || 50,
    });
  }

  private async applyTeamFilter(filters: any, userId: string) {
    const where: any = {
      createdBy: userId,
      isActive: true,
    };

    if (filters.search) {
      where.name = { contains: filters.search, mode: 'insensitive' };
    }

    if (filters.league) {
      where.league = filters.league;
    }

    if (filters.country) {
      where.country = filters.country;
    }

    return this.prisma.team.findMany({
      where,
      orderBy: { createdAt: 'desc' },
      take: filters.limit || 50,
    });
  }

  private async applyPlayerFilter(filters: any, userId: string) {
    const where: any = {
      isActive: true,
      team: {
        createdBy: userId,
        isActive: true,
      },
    };

    if (filters.search) {
      where.name = { contains: filters.search, mode: 'insensitive' };
    }

    if (filters.position) {
      where.position = filters.position;
    }

    if (filters.teamId) {
      where.teamId = filters.teamId;
    }

    return this.prisma.player.findMany({
      where,
      include: {
        team: {
          select: {
            id: true,
            name: true,
            league: true,
          },
        },
      },
      orderBy: { name: 'asc' },
      take: filters.limit || 50,
    });
  }
}

