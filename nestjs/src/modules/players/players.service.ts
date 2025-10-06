import { Injectable, NotFoundException } from '@nestjs/common';
import { PrismaService } from '../../common/prisma/prisma.service';

@Injectable()
export class PlayersService {
  constructor(private prisma: PrismaService) {}

  async findAll(
    skip: number = 0,
    limit: number = 50,
    search?: string,
    position?: string,
    teamId?: string,
  ) {
    const where: any = {
      isActive: true,
    };

    if (search) {
      where.name = {
        contains: search,
        mode: 'insensitive',
      };
    }

    if (position) {
      where.position = position;
    }

    if (teamId) {
      where.teamId = teamId;
    }

    const [players, total] = await Promise.all([
      this.prisma.player.findMany({
        where,
        include: {
          team: {
            select: {
              id: true,
              name: true,
              league: true,
              country: true,
            },
          },
        },
        orderBy: { name: 'asc' },
        skip: skip || 0,
        take: limit || 50,
      }),
      this.prisma.player.count({ where }),
    ]);

    return {
      players,
      total,
      skip: skip || 0,
      limit: limit || 50,
      hasMore: (skip || 0) + (limit || 50) < total,
    };
  }

  async findOne(id: string) {
    const player = await this.prisma.player.findFirst({
      where: { id, isActive: true },
      include: {
        team: true,
      },
    });

    if (!player) {
      throw new NotFoundException('Player not found');
    }

    return player;
  }
}

