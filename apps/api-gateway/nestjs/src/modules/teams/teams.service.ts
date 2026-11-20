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

  /** List teams from Football-Data.org API (teams list filtered by search) — no DB fallback. */
  async findAll(
    skip: number = 0,
    limit: number = 100,
    search?: string,
    league?: string,
    country?: string,
  ) {
    const s = Number(skip) || 0;
    const l = Number(limit) || 100;
    try {
      const { data: list } = await this.footballService.getClubsSearch(search ?? '');
      const raw = Array.isArray(list) ? list : [];
      let filtered = raw;
      if (league) {
        const leagueLower = String(league).toLowerCase();
        filtered = filtered.filter(
          (c: any) =>
            (c?.league?.name ?? c?.league ?? '').toLowerCase().includes(leagueLower) ||
            (c?.competition?.name ?? '').toLowerCase().includes(leagueLower),
        );
      }
      if (country) {
        const countryLower = String(country).toLowerCase();
        filtered = filtered.filter(
          (c: any) =>
            (c?.country?.name ?? c?.country ?? '').toLowerCase().includes(countryLower),
        );
      }
      const total = filtered.length;
      const page = filtered.slice(s, s + l).map((c: any) => ({
        id: String(c?.id ?? c?.clubId ?? ''),
        name: c?.name ?? c?.shortName ?? 'Unknown',
        country: c?.country?.name ?? c?.country ?? (typeof c?.country === 'string' ? c.country : undefined),
        league: c?.league?.name ?? c?.competition?.name ?? c?.league ?? undefined,
        logoUrl: c?.logo ?? c?.crest ?? c?.image ?? c?.logoUrl ?? undefined,
        playerCount: Array.isArray(c?.players) ? c.players.length : undefined,
      }));
      return { teams: page, total, skip: s, limit: l };
    } catch (err) {
      this.logger.warn(
        `findAll (API) failed (returning empty list): ${err instanceof Error ? err.message : String(err)}`,
      );
      return { teams: [], total: 0, skip: s, limit: l };
    }
  }

  async findOne(id: string) {
    const team = await this.prisma.team.findFirst({
      where: { id, isActive: true },
      include: {
        createdByUser: {
          select: {
            id: true,
            firstName: true,
            lastName: true,
            username: true,
            avatarUrl: true,
          },
        },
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
    const skipN = Number.isFinite(Number(skip)) ? Math.max(0, Number(skip)) : 0;
    const limitN = Number.isFinite(Number(limit)) && Number(limit) > 0
      ? Math.min(Number(limit), 500)
      : 100;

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
        skip: skipN,
        take: limitN,
      }),
      this.prisma.player.count({ where }),
    ]);

    return {
      players,
      total,
      skip: skipN,
      limit: limitN,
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
    if (!Array.isArray(teamIds) || teamIds.length < 2) {
      throw new BadRequestException('At least 2 teams required for comparison');
    }
    const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
    if (teamIds.some((id) => !uuid.test(id))) {
      throw new BadRequestException(
        'Each team id must be a UUID. Numeric Football-Data club ids are available at /football/teams/:id.',
      );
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

      if (teamsResponse?.response?.length) {
        type ApiTeam = { name?: string; logo?: string; crest?: string; logoUrl?: string; league?: string | { name?: string }; country?: string | { name?: string }; team?: ApiTeam };
        const list = teamsResponse.response as unknown as ApiTeam[];
        const matchingTeam = list.find((t) =>
          (t?.name ?? t?.team?.name ?? '')
            .toLowerCase()
            .includes(team.name.toLowerCase()),
        );

        if (matchingTeam) {
          const apiTeam = matchingTeam.team ?? matchingTeam;
          const updated = await this.prisma.team.update({
            where: { id: teamId },
            data: {
              logoUrl: apiTeam.logo ?? apiTeam.crest ?? apiTeam.logoUrl ?? team.logoUrl,
              league: (typeof apiTeam.league === 'string' ? apiTeam.league : apiTeam.league?.name) ?? team.league,
              country: (typeof apiTeam.country === 'string' ? apiTeam.country : apiTeam.country?.name) ?? team.country,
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

  async getAnalyticsDashboard(teamId: string, userId: string, userRole: string) {
    const team = await this.prisma.team.findFirst({
      where: { id: teamId, isActive: true },
    });

    if (!team) {
      throw new NotFoundException('Team not found');
    }

    if (team.createdBy !== userId && userRole !== 'admin') {
      throw new ForbiddenException('Not authorized to view this team analytics');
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
