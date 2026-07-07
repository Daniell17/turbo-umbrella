import { Injectable, NotFoundException, Logger, BadRequestException } from '@nestjs/common';
import { PrismaService } from '../../common/prisma/prisma.service';
import { PythonClientService } from '../../shared/integrations/python-client/python-client.service';
import { TOP_5_LEAGUES } from '../../shared/config/leagues.config';

type MetricRecord = Record<string, number>;

const LEAGUE_ID_TO_KEY: Record<number, string> = Object.fromEntries(
  TOP_5_LEAGUES.map((l) => [l.legacyLeagueId, l.key]),
);

@Injectable()
export class PredictionsService {
  private readonly logger = new Logger(PredictionsService.name);
  private readonly matchPredictionCache = new Map<
    string,
    { data: ReturnType<PredictionsService['formatMatchPrediction']>; expiresAt: number }
  >();
  private readonly matchPredictionTtlMs = 60_000;

  constructor(
    private prisma: PrismaService,
    private readonly python: PythonClientService,
  ) {}

  async generatePrediction(analysisId: string, predictionType: string, userId: string) {
    const analysis = await this.findAuthorizedAnalysis(analysisId, userId);

    if (analysis.status !== 'completed') {
      throw new NotFoundException('Analysis must be completed to generate predictions');
    }

    try {
      const responseData = (await this.python.post('/predict', {
        analysis_id: analysisId,
        prediction_type: predictionType,
      })) as { predicted_value: unknown; confidence_score: number };

      return this.prisma.prediction.create({
        data: {
          analysisId,
          predictionType,
          predictedValue: responseData.predicted_value as object,
          confidenceScore: responseData.confidence_score,
        },
      });
    } catch (error) {
      this.logger.warn(`Python predict failed, using warehouse fallback: ${error.message}`);
      const fallback = await this.buildAnalysisWarehouseFallback(
        analysisId,
        predictionType,
      );
      return this.prisma.prediction.create({
        data: {
          analysisId,
          predictionType,
          predictedValue: fallback.predicted_value as object,
          confidenceScore: fallback.confidence_score,
        },
      });
    }
  }

  async getMatchPrediction(
    homeTeam: string,
    awayTeam: string,
    leagueId?: number,
    season?: string,
  ) {
    if (!homeTeam?.trim() || !awayTeam?.trim()) {
      throw new BadRequestException('home_team and away_team are required');
    }

    const seasonStr = season ?? this.currentSeasonString();
    const leagueKey = leagueId ? LEAGUE_ID_TO_KEY[leagueId] : undefined;
    const cacheKey = this.buildMatchPredictionCacheKey(homeTeam, awayTeam, leagueKey, seasonStr);
    const cached = this.matchPredictionCache.get(cacheKey);
    if (cached && cached.expiresAt > Date.now()) {
      return { ...cached.data, cached: true };
    }

    const match = await this.prisma.matchSeasonStats.findFirst({
      where: {
        homeTeam: { contains: homeTeam.trim(), mode: 'insensitive' },
        awayTeam: { contains: awayTeam.trim(), mode: 'insensitive' },
        season: seasonStr,
        ...(leagueKey ? { competition: { contains: leagueKey, mode: 'insensitive' } } : {}),
      },
      orderBy: { playedAt: 'desc' },
    });

    if (match?.homeXg != null && match?.awayXg != null) {
      const result = this.formatMatchPrediction(
        homeTeam,
        awayTeam,
        match.homeXg,
        match.awayXg,
        'warehouse_match_xg',
        { matchId: match.externalId, season: match.season },
      );
      this.storeMatchPredictionCache(cacheKey, result);
      return result;
    }

    const [homeStats, awayStats] = await Promise.all([
      this.findTeamSeasonStats(homeTeam, seasonStr, leagueKey),
      this.findTeamSeasonStats(awayTeam, seasonStr, leagueKey),
    ]);

    const homeXg = this.teamXgPerMatch(homeStats);
    const awayXg = this.teamXgPerMatch(awayStats);

    const result = this.formatMatchPrediction(
      homeTeam,
      awayTeam,
      homeXg,
      awayXg,
      homeStats || awayStats ? 'warehouse_team_xg' : 'heuristic_default',
      { season: seasonStr, leagueId },
    );
    this.storeMatchPredictionCache(cacheKey, result);
    return result;
  }

  private buildMatchPredictionCacheKey(
    homeTeam: string,
    awayTeam: string,
    leagueKey: string | undefined,
    season: string,
  ): string {
    return [
      homeTeam.trim().toLowerCase(),
      awayTeam.trim().toLowerCase(),
      leagueKey ?? 'any',
      season,
    ].join('|');
  }

  private storeMatchPredictionCache(
    cacheKey: string,
    data: ReturnType<PredictionsService['formatMatchPrediction']>,
  ) {
    this.matchPredictionCache.set(cacheKey, {
      data,
      expiresAt: Date.now() + this.matchPredictionTtlMs,
    });

    if (this.matchPredictionCache.size > 500) {
      const now = Date.now();
      for (const [key, entry] of this.matchPredictionCache) {
        if (entry.expiresAt <= now) {
          this.matchPredictionCache.delete(key);
        }
      }
    }
  }

  async getTeamPrediction(teamName: string, leagueId?: number, season?: string) {
    if (!teamName?.trim()) {
      throw new BadRequestException('team name is required');
    }

    const seasonStr = season ?? this.currentSeasonString();
    const leagueKey = leagueId ? LEAGUE_ID_TO_KEY[leagueId] : undefined;
    const stats = await this.findTeamSeasonStats(teamName, seasonStr, leagueKey);

    if (!stats) {
      return {
        team: teamName,
        season: seasonStr,
        source: 'unavailable',
        message: 'No warehouse data found. Run POST /stats/sync first.',
        predicted_goals_per_match: null,
        predicted_xg_per_match: null,
        confidence: 0,
      };
    }

    const metrics = (stats.metrics as MetricRecord) || {};
    const xg = Number(metrics.xg ?? metrics.xG ?? metrics.npxg ?? 0);
    const goals = Number(metrics.goals ?? metrics.scored ?? 0);
    const matches = Number(metrics.matches ?? metrics.games ?? metrics.mp ?? 1) || 1;

    return {
      team: stats.teamName,
      season: stats.season,
      league: stats.league,
      source: stats.source,
      predicted_goals_per_match: round(goals / matches, 2),
      predicted_xg_per_match: round(xg / matches, 2),
      metrics: {
        total_xg: xg,
        total_goals: goals,
        matches,
        xga: Number(metrics.xga ?? metrics.xGA ?? 0),
      },
      confidence: 0.65,
    };
  }

  async listAnalysisPredictions(analysisId: string, userId: string) {
    await this.findAuthorizedAnalysis(analysisId, userId);
    return this.prisma.prediction.findMany({
      where: { analysisId },
      orderBy: { createdAt: 'desc' },
    });
  }

  async getPredictionAccuracy(predictionId: string) {
    const prediction = await this.prisma.prediction.findUnique({
      where: { id: predictionId },
    });

    if (!prediction) {
      throw new NotFoundException('Prediction not found');
    }

    return {
      predictionId,
      accuracyScore: prediction.accuracyScore,
      confidenceScore: prediction.confidenceScore,
      verified: !!prediction.verifiedAt,
    };
  }

  async updatePredictionWithActual(
    predictionId: string,
    actualValue: any,
    userId: string,
  ) {
    const prediction = await this.prisma.prediction.findUnique({
      where: { id: predictionId },
      include: { analysis: true },
    });

    if (!prediction) {
      throw new NotFoundException('Prediction not found');
    }

    if (prediction.analysis.userId !== userId) {
      throw new NotFoundException('Not authorized');
    }

    const accuracy = this.calculateAccuracy(
      prediction.predictedValue,
      actualValue,
    );

    return this.prisma.prediction.update({
      where: { id: predictionId },
      data: {
        actualValue,
        accuracyScore: accuracy,
        verifiedAt: new Date(),
      },
    });
  }

  private async findAuthorizedAnalysis(analysisId: string, userId: string) {
    const analysis = await this.prisma.analysis.findFirst({
      where: {
        id: analysisId,
        OR: [
          { userId },
          {
            collaborators: {
              some: { userId, status: 'accepted' },
            },
          },
        ],
      },
    });

    if (!analysis) {
      throw new NotFoundException('Analysis not found');
    }
    return analysis;
  }

  private async buildAnalysisWarehouseFallback(
    analysisId: string,
    predictionType: string,
  ) {
    const matchPred = await this.getMatchPrediction('Home', 'Away');

    return {
      predicted_value: {
        ...matchPred,
        prediction_type: predictionType,
        fallback: true,
      },
      confidence_score: 0.5,
    };
  }

  private async findTeamSeasonStats(
    teamName: string,
    season: string,
    leagueKey?: string,
  ) {
    return this.prisma.teamSeasonStats.findFirst({
      where: {
        teamName: { contains: teamName.trim(), mode: 'insensitive' },
        season,
        ...(leagueKey
          ? { league: { contains: leagueKey, mode: 'insensitive' } }
          : {}),
      },
      orderBy: { updatedAt: 'desc' },
    });
  }

  private teamXgPerMatch(stats: { metrics: unknown } | null): number {
    if (!stats) return 1.2;
    const metrics = (stats.metrics as MetricRecord) || {};
    const xg = Number(metrics.xg ?? metrics.xG ?? metrics.npxg ?? 0);
    const matches = Number(metrics.matches ?? metrics.games ?? metrics.mp ?? 1) || 1;
    return xg / matches || 1.2;
  }

  private formatMatchPrediction(
    homeTeam: string,
    awayTeam: string,
    homeXg: number,
    awayXg: number,
    source: string,
    meta: Record<string, unknown> = {},
  ) {
    const total = Math.max(homeXg + awayXg, 0.01);
    let homeWin = homeXg / total + 0.1;
    let awayWin = awayXg / total + 0.1;
    let draw = Math.max(0.05, 1 - homeWin - awayWin);
    const norm = homeWin + awayWin + draw;
    homeWin /= norm;
    awayWin /= norm;
    draw /= norm;

    return {
      home_team: homeTeam,
      away_team: awayTeam,
      predicted_score: { home: round(homeXg, 2), away: round(awayXg, 2) },
      probabilities: {
        home_win: round(homeWin, 3),
        draw: round(draw, 3),
        away_win: round(awayWin, 3),
      },
      source,
      confidence: round(0.55 + Math.min(homeXg, awayXg) * 0.08, 2),
      ...meta,
    };
  }

  private currentSeasonString(): string {
    const d = new Date();
    const year = d.getMonth() < 7 ? d.getFullYear() - 1 : d.getFullYear();
    return String(year);
  }

  private calculateAccuracy(predicted: any, actual: any): number {
    if (typeof predicted === 'number' && typeof actual === 'number') {
      const diff = Math.abs(predicted - actual);
      const max = Math.max(predicted, actual, 1);
      return Math.max(0, 1 - diff / max);
    }
    return predicted === actual ? 1 : 0;
  }
}

function round(n: number, digits: number): number {
  const f = 10 ** digits;
  return Math.round(n * f) / f;
}
