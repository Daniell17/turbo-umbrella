import { Injectable } from '@nestjs/common';
import { PrismaService } from '../../common/prisma/prisma.service';

@Injectable()
export class SearchService {
  constructor(private prisma: PrismaService) {}

  async searchTeams(
    skip: number = 0,
    limit: number = 10,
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
          createdByUser: {
            select: {
              id: true,
              firstName: true,
              lastName: true,
              email: true,
            },
          },
          _count: {
            select: {
              players: {
                where: {
                  isActive: true,
                },
              },
            },
          },
        },
        orderBy: { createdAt: 'desc' },
        skip: skip || 0,
        take: limit || 10,
      }),
      this.prisma.team.count({ where }),
    ]);

    // Transform the response to match expected format
    const teamsWithPlayerCount = teams.map(team => ({
      ...team,
      playerCount: team._count.players,
      _count: undefined, // Remove the _count field
    }));

    return {
      teams: teamsWithPlayerCount,
      total,
      skip: skip || 0,
      limit: limit || 10,
      hasMore: (skip || 0) + (limit || 10) < total,
    };
  }

  async searchPlayers(
    skip: number = 0,
    limit: number = 10,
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
        take: limit || 10,
      }),
      this.prisma.player.count({ where }),
    ]);

    return {
      players,
      total,
      skip: skip || 0,
      limit: limit || 10,
      hasMore: (skip || 0) + (limit || 10) < total,
    };
  }

  async searchInsights(
    skip: number = 0,
    limit: number = 10,
    search?: string,
    insightType?: string,
    confidenceLevel?: string,
  ) {
    const where: any = {};

    if (search) {
      where.OR = [
        {
          title: {
            contains: search,
            mode: 'insensitive',
          },
        },
        {
          description: {
            contains: search,
            mode: 'insensitive',
          },
        },
      ];
    }

    if (insightType) {
      where.insightType = insightType;
    }

    if (confidenceLevel) {
      where.confidenceLevel = confidenceLevel;
    }

    const [insights, total] = await Promise.all([
      this.prisma.tacticalInsight.findMany({
        where,
        include: {
          analysis: {
            select: {
              id: true,
              title: true,
              status: true,
              createdAt: true,
            },
          },
        },
        orderBy: { createdAt: 'desc' },
        skip: skip || 0,
        take: limit || 10,
      }),
      this.prisma.tacticalInsight.count({ where }),
    ]);

    return {
      insights,
      total,
      skip: skip || 0,
      limit: limit || 10,
      hasMore: (skip || 0) + (limit || 10) < total,
    };
  }

  async searchAnalyses(
    skip: number = 0,
    limit: number = 10,
    search?: string,
    status?: string,
    teamId?: string,
  ) {
    const where: any = {};

    if (search) {
      where.OR = [
        {
          title: {
            contains: search,
            mode: 'insensitive',
          },
        },
        {
          description: {
            contains: search,
            mode: 'insensitive',
          },
        },
      ];
    }

    if (status) {
      where.status = status;
    }

    if (teamId) {
      where.teamId = teamId;
    }

    const [analyses, total] = await Promise.all([
      this.prisma.analysis.findMany({
        where,
        include: {
          user: {
            select: {
              id: true,
              firstName: true,
              lastName: true,
              email: true,
            },
          },
          team: {
            select: {
              id: true,
              name: true,
              league: true,
              country: true,
            },
          },
          _count: {
            select: {
              insights: true,
              predictions: true,
              comments: true,
            },
          },
        },
        orderBy: { createdAt: 'desc' },
        skip: skip || 0,
        take: limit || 10,
      }),
      this.prisma.analysis.count({ where }),
    ]);

    // Transform the response to match expected format
    const analysesWithCounts = analyses.map(analysis => ({
      ...analysis,
      insightsCount: analysis._count.insights,
      predictionsCount: analysis._count.predictions,
      commentsCount: analysis._count.comments,
      _count: undefined, // Remove the _count field
    }));

    return {
      analyses: analysesWithCounts,
      total,
      skip: skip || 0,
      limit: limit || 10,
      hasMore: (skip || 0) + (limit || 10) < total,
    };
  }
}
