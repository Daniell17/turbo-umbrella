import { Injectable, NotFoundException, ConflictException, ForbiddenException } from '@nestjs/common';
import { PrismaService } from '../../common/prisma/prisma.service';
import { CreateTeamDto, UpdateTeamDto } from './dto/team.dto';

@Injectable()
export class TeamsService {
  constructor(private prisma: PrismaService) {}

  async findAll(
    skip: number = 0,
    limit: number = 100,
    search?: string,
    league?: string,
    country?: string,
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

    if (league) {
      where.league = league;
    }

    if (country) {
      where.country = country;
    }

    const [teams, total] = await Promise.all([
      this.prisma.team.findMany({
        where,
        include: {
          createdByUser: true,
        },
        orderBy: { createdAt: 'desc' },
        skip: skip || 0,
        take: limit || 100,
      }),
      this.prisma.team.count({ where }),
    ]);

    // Get player counts for each team
    const teamsWithPlayerCounts = await Promise.all(
      teams.map(async (team) => {
        const playerCount = await this.prisma.player.count({
          where: { teamId: team.id, isActive: true },
        });
        return { ...team, playerCount };
      }),
    );

    return {
      teams: teamsWithPlayerCounts,
      total,
      skip,
      limit,
    };
  }

  async findOne(id: string) {
    const team = await this.prisma.team.findFirst({
      where: { id, isActive: true },
      include: {
        createdByUser: true,
        players: true,
      },
    });

    if (!team) {
      throw new NotFoundException('Team not found');
    }

    const playerCount = await this.prisma.player.count({
      where: { teamId: team.id, isActive: true },
    });

    return { ...team, playerCount };
  }

  async create(createTeamDto: CreateTeamDto, userId: string) {
    // Check if team name already exists
    const existingTeam = await this.prisma.team.findFirst({
      where: { name: createTeamDto.name, isActive: true },
    });

    if (existingTeam) {
      throw new ConflictException('Team name already exists');
    }

    const team = await this.prisma.team.create({
      data: {
        ...createTeamDto,
        createdBy: userId,
      },
    });

    return team;
  }

  async update(id: string, updateTeamDto: UpdateTeamDto, userId: string, userRole: string) {
    const team = await this.prisma.team.findFirst({
      where: { id, isActive: true },
    });

    if (!team) {
      throw new NotFoundException('Team not found');
    }

    // Check permissions
    if (team.createdBy !== userId && userRole !== 'admin') {
      throw new ForbiddenException('Not authorized to update this team');
    }

    const updatedTeam = await this.prisma.team.update({
      where: { id },
      data: {
        ...updateTeamDto,
        updatedAt: new Date(),
      },
    });

    return updatedTeam;
  }

  async remove(id: string, userId: string, userRole: string) {
    const team = await this.prisma.team.findFirst({
      where: { id, isActive: true },
    });

    if (!team) {
      throw new NotFoundException('Team not found');
    }

    // Check permissions
    if (team.createdBy !== userId && userRole !== 'admin') {
      throw new ForbiddenException('Not authorized to delete this team');
    }

    // Soft delete
    await this.prisma.team.update({
      where: { id },
      data: {
        isActive: false,
        updatedAt: new Date(),
      },
    });

    return { message: 'Team deleted successfully' };
  }

  async getTeamPlayers(
    teamId: string,
    skip: number = 0,
    limit: number = 100,
    position?: string,
  ) {
    const where: any = {
      teamId,
      isActive: true,
      team: {
        isActive: true,
      },
    };

    if (position) {
      where.position = position;
    }

    const [players, total] = await Promise.all([
      this.prisma.player.findMany({
        where,
        include: {
          team: true,
        },
        orderBy: { jerseyNumber: 'asc' },
        skip,
        take: limit,
      }),
      this.prisma.player.count({ where }),
    ]);

    return {
      players,
      total,
      skip,
      limit,
    };
  }
}
