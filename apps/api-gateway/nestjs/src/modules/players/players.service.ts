import { Injectable, NotFoundException, BadRequestException, Logger } from '@nestjs/common';
import { PrismaService } from '../../common/prisma/prisma.service';
import { FootballService } from '../football/football.service';
import { positionNeedles } from '../../common/position-groups';

@Injectable()
export class PlayersService {
  private readonly logger = new Logger(PlayersService.name);

  constructor(
    private prisma: PrismaService,
    private footballService: FootballService,
  ) {}

  /** List players from Football-Data.org API (scorers from multiple leagues), not from DB */
  async findAll(
    skip: number = 0,
    limit: number = 50,
    search?: string,
    position?: string,
    teamId?: string,
    nationality?: string,
  ) {
    const s = Number(skip) || 0;
    const l = Number(limit) || 50;
    try {
      const { data: list } = await this.footballService.getPlayersSearch(search ?? '');
      const raw = Array.isArray(list) ? list : [];
      let filtered = raw;
      if (position) {
        const needles = positionNeedles(String(position));
        filtered = filtered.filter((p: any) => {
          const label = (p?.position ?? p?.positionShort ?? '').toLowerCase();
          return needles.some((needle) => label.includes(needle));
        });
      }
      if (teamId) {
        const tid = String(teamId);
        filtered = filtered.filter(
          (p: any) =>
            String(p?.teamId ?? p?.team?.id ?? '').toLowerCase() === tid.toLowerCase(),
        );
      }
      if (nationality) {
        const nat = String(nationality).toLowerCase();
        filtered = filtered.filter(
          (p: any) => (p?.nationality ?? '').toLowerCase().includes(nat),
        );
      }
      const total = filtered.length;
      const page = filtered.slice(s, s + l).map((p: any) => ({
        id: String(p?.id ?? p?.playerId ?? ''),
        name: p?.name ?? (p?.firstName && p?.lastName ? `${p.firstName} ${p.lastName}` : 'Unknown'),
        position: p?.position ?? p?.positionShort ?? undefined,
        nationality: p?.nationality ?? p?.country?.name ?? p?.country ?? undefined,
        photoUrl: p?.photo ?? p?.image ?? p?.photoUrl ?? undefined,
        jerseyNumber: p?.shirtNumber ?? p?.jerseyNumber ?? undefined,
        goals: p?.goals ?? undefined,
        playedMatches: p?.playedMatches ?? undefined,
        team: p?.team
          ? {
              id: String(p.team?.id ?? ''),
              name: p.team?.name ?? p.team?.shortName ?? undefined,
              league: p.team?.league?.name ?? p.team?.league ?? undefined,
              country: p.team?.country?.name ?? p.team?.country ?? undefined,
            }
          : undefined,
        teamId: p?.team?.id ?? p?.teamId,
      }));
      return {
        players: page,
        total,
        skip: s,
        limit: l,
        hasMore: s + l < total,
      };
    } catch (err) {
      this.logger.warn(
        `findAll (API) failed (returning empty list): ${err instanceof Error ? err.message : String(err)}`,
      );
      return {
        players: [],
        total: 0,
        skip: s,
        limit: l,
        hasMore: false,
      };
    }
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

  async getPlayerStatistics(playerId: string) {
    const player = await this.prisma.player.findFirst({
      where: { id: playerId, isActive: true },
      include: {
        team: true,
      },
    });

    if (!player) {
      throw new NotFoundException('Player not found');
    }

    const analyses = await this.prisma.analysis.findMany({
      where: {
        teamId: player.teamId,
        status: 'completed',
      },
      include: {
        insights: true,
        predictions: true,
      },
    });

    const playerInsights = analyses.flatMap((a) =>
      a.insights.filter((insight) => {
        const data = insight.supportingData as any;
        return data?.playerId === playerId || data?.playerName === player.name;
      }),
    );

    const playerPredictions = analyses.flatMap((a) =>
      a.predictions.filter((pred) => {
        const value = pred.predictedValue as any;
        return value?.playerId === playerId || value?.playerName === player.name;
      }),
    );

    const positionMetrics = this.calculatePositionMetrics(player.position, playerInsights);

    return {
      playerId,
      playerName: player.name,
      position: player.position,
      team: player.team,
      totalAnalyses: analyses.length,
      totalInsights: playerInsights.length,
      totalPredictions: playerPredictions.length,
      positionMetrics,
      averageConfidence: playerInsights.length > 0
        ? playerInsights.reduce((sum, i) => {
            const conf = i.confidenceLevel === 'high' ? 3 : i.confidenceLevel === 'medium' ? 2 : 1;
            return sum + conf;
          }, 0) / playerInsights.length
        : 0,
      lastAnalysisDate: analyses.length > 0
        ? analyses.sort((a, b) => b.createdAt.getTime() - a.createdAt.getTime())[0].createdAt
        : null,
    };
  }

  async getPerformanceTrends(playerId: string, days: number = 30) {
    const player = await this.prisma.player.findFirst({
      where: { id: playerId, isActive: true },
    });

    if (!player) {
      throw new NotFoundException('Player not found');
    }

    const startDate = new Date();
    startDate.setDate(startDate.getDate() - days);

    const analyses = await this.prisma.analysis.findMany({
      where: {
        teamId: player.teamId,
        status: 'completed',
        createdAt: { gte: startDate },
      },
      include: {
        insights: true,
      },
      orderBy: { createdAt: 'asc' },
    });

    const trends = analyses.map((analysis) => {
      const playerInsights = analysis.insights.filter((insight) => {
        const data = insight.supportingData as any;
        return data?.playerId === playerId || data?.playerName === player.name;
      });

      return {
        date: analysis.createdAt,
        analysisId: analysis.id,
        insightsCount: playerInsights.length,
        averageConfidence: playerInsights.length > 0
          ? playerInsights.reduce((sum, i) => {
              const conf = i.confidenceLevel === 'high' ? 3 : i.confidenceLevel === 'medium' ? 2 : 1;
              return sum + conf;
            }, 0) / playerInsights.length
          : 0,
      };
    });

    return {
      playerId,
      playerName: player.name,
      period: `${days} days`,
      trends,
      summary: {
        totalAnalyses: trends.length,
        averageInsightsPerAnalysis: trends.length > 0
          ? trends.reduce((sum, t) => sum + t.insightsCount, 0) / trends.length
          : 0,
        averageConfidence: trends.length > 0
          ? trends.reduce((sum, t) => sum + t.averageConfidence, 0) / trends.length
          : 0,
      },
    };
  }

  async comparePlayers(playerIds: string[]) {
    if (playerIds.length < 2) {
      throw new BadRequestException('At least 2 players required for comparison');
    }

    const players = await Promise.all(
      playerIds.map(async (id) => {
        const player = await this.prisma.player.findFirst({
          where: { id, isActive: true },
          include: { team: true },
        });
        if (!player) {
          throw new NotFoundException(`Player ${id} not found`);
        }
        const stats = await this.getPlayerStatistics(id);
        return {
          player,
          statistics: stats,
        };
      }),
    );

    return {
      players,
      comparison: {
        totalAnalyses: players.map((p) => p.statistics.totalAnalyses),
        totalInsights: players.map((p) => p.statistics.totalInsights),
        averageConfidence: players.map((p) => p.statistics.averageConfidence),
        positions: players.map((p) => p.player.position),
      },
    };
  }

  async getPositionSpecificMetrics(position: string, teamId?: string) {
    const where: any = {
      isActive: true,
      position,
    };

    if (teamId) {
      where.teamId = teamId;
    }

    const players = await this.prisma.player.findMany({
      where,
      include: {
        team: true,
      },
    });

    const metrics = await Promise.all(
      players.map(async (player) => {
        const stats = await this.getPlayerStatistics(player.id);
        return {
          player: {
            id: player.id,
            name: player.name,
            jerseyNumber: player.jerseyNumber,
            team: player.team.name,
          },
          metrics: stats.positionMetrics,
          totalInsights: stats.totalInsights,
        };
      }),
    );

    return {
      position,
      teamId,
      playersCount: metrics.length,
      metrics,
      averageMetrics: this.calculateAveragePositionMetrics(metrics),
    };
  }

  private calculatePositionMetrics(position: string | null, insights: any[]) {
    if (!position) {
      return {};
    }

    const positionMap: Record<string, string[]> = {
      'GK': ['saves', 'clean_sheets', 'distribution'],
      'DEF': ['tackles', 'interceptions', 'clearances', 'aerial_duels'],
      'MID': ['passes', 'key_passes', 'dribbles', 'tackles'],
      'FWD': ['goals', 'shots', 'assists', 'dribbles'],
    };

    const relevantMetrics = positionMap[position] || [];
    const metrics: Record<string, number> = {};

    relevantMetrics.forEach((metric) => {
      const metricInsights = insights.filter((i) => {
        const data = i.supportingData as any;
        return data?.metrics?.includes(metric) || i.title?.toLowerCase().includes(metric.toLowerCase());
      });
      metrics[metric] = metricInsights.length;
    });

    return metrics;
  }

  private calculateAveragePositionMetrics(metrics: any[]) {
    if (metrics.length === 0) {
      return {};
    }

    const allMetricKeys = new Set<string>();
    metrics.forEach((m) => {
      Object.keys(m.metrics || {}).forEach((key) => allMetricKeys.add(key));
    });

    const averages: Record<string, number> = {};
    allMetricKeys.forEach((key) => {
      const sum = metrics.reduce((acc, m) => acc + (m.metrics[key] || 0), 0);
      averages[key] = sum / metrics.length;
    });

    return averages;
  }
}

