import {
  Injectable,
  NotFoundException,
  ConflictException,
  ForbiddenException,
  BadRequestException,
  Logger,
} from '@nestjs/common';
import { PrismaService } from '../../common/prisma/prisma.service';
import { CreateTeamDto, UpdateTeamDto } from './dto/team.dto';
import { FootballService } from '../football/football.service';

@Injectable()
export class TeamsService {
  private readonly logger = new Logger(TeamsService.name);

  constructor(
    private prisma: PrismaService,
    private footballService: FootballService,
  ) {}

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

  async update(
    id: string,
    updateTeamDto: UpdateTeamDto,
    userId: string,
    userRole: string,
  ) {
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

  async getTeamStatistics(teamId: string) {
    const team = await this.prisma.team.findFirst({
      where: { id: teamId, isActive: true },
    });

    if (!team) {
      throw new NotFoundException('Team not found');
    }

    const analyses = await this.prisma.analysis.findMany({
      where: {
        teamId,
        status: 'completed',
      },
      include: {
        insights: true,
        predictions: true,
      },
    });

    const totalAnalyses = analyses.length;
    const totalInsights = analyses.reduce(
      (sum, a) => sum + a.insights.length,
      0,
    );
    const totalPredictions = analyses.reduce(
      (sum, a) => sum + a.predictions.length,
      0,
    );

    const insightTypes = analyses.reduce((acc, a) => {
      a.insights.forEach((insight) => {
        acc[insight.insightType] = (acc[insight.insightType] || 0) + 1;
      });
      return acc;
    }, {});

    const avgConfidence =
      analyses.length > 0
        ? analyses.reduce((sum, a) => {
            const confidences = a.insights.map((i) => {
              if (i.confidenceLevel === 'high') return 3;
              if (i.confidenceLevel === 'medium') return 2;
              return 1;
            });
            return (
              sum +
              (confidences.length > 0
                ? confidences.reduce((s, c) => s + c, 0) / confidences.length
                : 0)
            );
          }, 0) / analyses.length
        : 0;

    return {
      teamId,
      teamName: team.name,
      totalAnalyses,
      totalInsights,
      totalPredictions,
      insightTypes,
      averageConfidence: avgConfidence,
      lastAnalysisDate:
        analyses.length > 0
          ? analyses.sort(
              (a, b) => b.createdAt.getTime() - a.createdAt.getTime(),
            )[0].createdAt
          : null,
    };
  }

  async getTeamPerformanceMetrics(teamId: string) {
    const team = await this.prisma.team.findFirst({
      where: { id: teamId, isActive: true },
    });

    if (!team) {
      throw new NotFoundException('Team not found');
    }

    const analyses = await this.prisma.analysis.findMany({
      where: {
        teamId,
        status: 'completed',
      },
      include: {
        insights: true,
      },
    });

    const metrics = {
      formationAnalysis: analyses.filter((a) =>
        a.insights.some((i) => i.insightType === 'formation'),
      ).length,
      pressingAnalysis: analyses.filter((a) =>
        a.insights.some((i) => i.insightType === 'pressing'),
      ).length,
      transitionAnalysis: analyses.filter((a) =>
        a.insights.some((i) => i.insightType === 'transition'),
      ).length,
      setPieceAnalysis: analyses.filter((a) =>
        a.insights.some((i) => i.insightType === 'set_piece'),
      ).length,
    };

    return {
      teamId,
      teamName: team.name,
      metrics,
      totalAnalyses: analyses.length,
    };
  }

  async compareTeams(teamIds: string[]) {
    if (teamIds.length < 2) {
      throw new BadRequestException('At least 2 teams required for comparison');
    }

    const teams = await Promise.all(
      teamIds.map(async (id) => {
        const team = await this.prisma.team.findFirst({
          where: { id, isActive: true },
        });
        if (!team) {
          throw new NotFoundException(`Team ${id} not found`);
        }
        const stats = await this.getTeamStatistics(id);
        return {
          team,
          statistics: stats,
        };
      }),
    );

    return {
      teams,
      comparison: {
        totalAnalyses: teams.map((t) => t.statistics.totalAnalyses),
        totalInsights: teams.map((t) => t.statistics.totalInsights),
        averageConfidence: teams.map((t) => t.statistics.averageConfidence),
      },
    };
  }

  async syncWithFootballAPI(teamId: string) {
    const team = await this.prisma.team.findFirst({
      where: { id: teamId, isActive: true },
    });

    if (!team) {
      throw new NotFoundException('Team not found');
    }

    try {
      const teamsResponse = await this.footballService.getTeams();

      if (teamsResponse && teamsResponse.response) {
        const matchingTeam = teamsResponse.response.find((t: any) =>
          t.team?.name?.toLowerCase().includes(team.name.toLowerCase()),
        );

        if (matchingTeam) {
          const apiTeam = matchingTeam.team;
          const updated = await this.prisma.team.update({
            where: { id: teamId },
            data: {
              logoUrl: apiTeam.logo || team.logoUrl,
              league: apiTeam.league?.name || team.league,
              country: apiTeam.country?.name || team.country,
              updatedAt: new Date(),
            },
          });

          this.logger.log(`Team ${teamId} synced with Football API`);
          return updated;
        }
      }

      return team;
    } catch (error) {
      this.logger.error(
        `Failed to sync team ${teamId} with Football API: ${error.message}`,
      );
      return team;
    }
  }

  async getAnalyticsDashboard(teamId: string) {
    const team = await this.prisma.team.findFirst({
      where: { id: teamId, isActive: true },
    });

    if (!team) {
      throw new NotFoundException('Team not found');
    }

    const [statistics, performanceMetrics, analyses] = await Promise.all([
      this.getTeamStatistics(teamId),
      this.getTeamPerformanceMetrics(teamId),
      this.prisma.analysis.findMany({
        where: { teamId, status: 'completed' },
        orderBy: { createdAt: 'desc' },
        take: 10,
      }),
    ]);

    return {
      team,
      statistics,
      performanceMetrics,
      recentAnalyses: analyses,
    };
  }
}
