import { Injectable, Logger } from '@nestjs/common';
import { PrismaService } from '../../common/prisma/prisma.service';

@Injectable()
export class AnalyticsService {
  private readonly logger = new Logger(AnalyticsService.name);

  constructor(private prisma: PrismaService) {}

  async getUserActivity(userId: string, days: number = 30) {
    const startDate = new Date();
    startDate.setDate(startDate.getDate() - days);

    const [analyses, teams, exports] = await Promise.all([
      this.prisma.analysis.count({
        where: {
          userId,
          createdAt: { gte: startDate },
        },
      }),
      this.prisma.team.count({
        where: {
          createdBy: userId,
          createdAt: { gte: startDate },
        },
      }),
      this.prisma.dataExport.count({
        where: {
          userId,
          createdAt: { gte: startDate },
        },
      }),
    ]);

    return {
      userId,
      period: `${days} days`,
      activities: {
        analysesCreated: analyses,
        teamsCreated: teams,
        exportsGenerated: exports,
      },
    };
  }

  async getApiUsageStatistics(userId?: string) {
    const [totalAnalyses, totalTeams, totalPlayers, totalExports] =
      await Promise.all([
        this.prisma.analysis.count({ where: userId ? { userId } : {} }),
        this.prisma.team.count({ where: userId ? { createdBy: userId } : {} }),
        this.prisma.player.count({
          where: userId
            ? {
                team: {
                  createdBy: userId,
                },
              }
            : {},
        }),
        this.prisma.dataExport.count({ where: userId ? { userId } : {} }),
      ]);

    return {
      statistics: {
        totalAnalyses,
        totalTeams,
        totalPlayers,
        totalExports,
      },
    };
  }

  async getDashboardData(userId: string) {
    const [recentAnalyses, teamStats, playerStats] = await Promise.all([
      this.prisma.analysis.findMany({
        where: { userId },
        orderBy: { createdAt: 'desc' },
        take: 5,
        include: {
          team: {
            select: {
              id: true,
              name: true,
            },
          },
          _count: {
            select: {
              insights: true,
              predictions: true,
            },
          },
        },
      }),
      this.prisma.team.count({
        where: { createdBy: userId, isActive: true },
      }),
      this.prisma.player.count({
        where: {
          team: {
            createdBy: userId,
            isActive: true,
          },
          isActive: true,
        },
      }),
    ]);

    return {
      recentAnalyses,
      summary: {
        totalTeams: teamStats,
        totalPlayers: playerStats,
        recentAnalysesCount: recentAnalyses.length,
      },
    };
  }
}
