import { Injectable, Logger } from '@nestjs/common';
import { PrismaService } from '../../common/prisma/prisma.service';
import { CACHE_MANAGER } from '@nestjs/cache-manager';
import { Inject } from '@nestjs/common';
import { Cache } from 'cache-manager';

@Injectable()
export class SearchService {
  private readonly logger = new Logger(SearchService.name);
  private readonly searchHistory = new Map<string, number>();

  constructor(
    private prisma: PrismaService,
    @Inject(CACHE_MANAGER) private cacheManager: Cache,
  ) {}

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

  private calculateLevenshteinDistance(str1: string, str2: string): number {
    const matrix: number[][] = [];
    const len1 = str1.length;
    const len2 = str2.length;

    for (let i = 0; i <= len1; i++) {
      matrix[i] = [i];
    }

    for (let j = 0; j <= len2; j++) {
      matrix[0][j] = j;
    }

    for (let i = 1; i <= len1; i++) {
      for (let j = 1; j <= len2; j++) {
        if (str1[i - 1] === str2[j - 1]) {
          matrix[i][j] = matrix[i - 1][j - 1];
        } else {
          matrix[i][j] = Math.min(
            matrix[i - 1][j] + 1,
            matrix[i][j - 1] + 1,
            matrix[i - 1][j - 1] + 1,
          );
        }
      }
    }

    return matrix[len1][len2];
  }

  private fuzzyMatch(searchTerm: string, target: string, threshold: number = 2): boolean {
    const distance = this.calculateLevenshteinDistance(
      searchTerm.toLowerCase(),
      target.toLowerCase(),
    );
    return distance <= threshold;
  }

  private rankResults<T extends { name?: string; title?: string }>(
    results: T[],
    searchTerm: string,
  ): T[] {
    if (!searchTerm) {
      return results;
    }

    const searchLower = searchTerm.toLowerCase();
    return results
      .map((item) => {
        const text = (item.name || item.title || '').toLowerCase();
        let score = 0;

        if (text === searchLower) {
          score = 100;
        } else if (text.startsWith(searchLower)) {
          score = 80;
        } else if (text.includes(searchLower)) {
          score = 60;
        } else if (this.fuzzyMatch(searchTerm, text)) {
          score = 40;
        }

        return { item, score };
      })
      .filter(({ score }) => score > 0)
      .sort((a, b) => b.score - a.score)
      .map(({ item }) => item);
  }

  async getSearchSuggestions(query: string, type?: 'teams' | 'players' | 'analyses') {
    if (!query || query.length < 2) {
      return { suggestions: [] };
    }

    const cacheKey = `search_suggestions_${type}_${query}`;
    const cached = await this.cacheManager.get<string[]>(cacheKey);
    if (cached) {
      return { suggestions: cached };
    }

    const suggestions: string[] = [];
    const searchLower = query.toLowerCase();

    if (!type || type === 'teams') {
      const teams = await this.prisma.team.findMany({
        where: {
          isActive: true,
          name: {
            contains: searchLower,
            mode: 'insensitive',
          },
        },
        take: 5,
        select: { name: true },
      });
      suggestions.push(...teams.map((t) => t.name));
    }

    if (!type || type === 'players') {
      const players = await this.prisma.player.findMany({
        where: {
          isActive: true,
          name: {
            contains: searchLower,
            mode: 'insensitive',
          },
        },
        take: 5,
        select: { name: true },
      });
      suggestions.push(...players.map((p) => p.name));
    }

    if (!type || type === 'analyses') {
      const analyses = await this.prisma.analysis.findMany({
        where: {
          title: {
            contains: searchLower,
            mode: 'insensitive',
          },
        },
        take: 5,
        select: { title: true },
      });
      suggestions.push(...analyses.map((a) => a.title));
    }

    const uniqueSuggestions = Array.from(new Set(suggestions)).slice(0, 10);
    await this.cacheManager.set(cacheKey, uniqueSuggestions, 300);

    return { suggestions: uniqueSuggestions };
  }

  async searchTeamsAdvanced(
    skip: number = 0,
    limit: number = 10,
    search?: string,
    league?: string,
    country?: string,
    dateFrom?: string,
    dateTo?: string,
  ) {
    this.trackSearch('teams', search);

    const cacheKey = `search_teams_${JSON.stringify({ skip, limit, search, league, country, dateFrom, dateTo })}`;
    const cached = await this.cacheManager.get<any>(cacheKey);
    if (cached) {
      return cached;
    }

    const where: any = {
      isActive: true,
    };

    if (search) {
      where.OR = [
        { name: { contains: search, mode: 'insensitive' } },
        { league: { contains: search, mode: 'insensitive' } },
        { country: { contains: search, mode: 'insensitive' } },
      ];
    }

    if (league) {
      where.league = league;
    }

    if (country) {
      where.country = country;
    }

    if (dateFrom || dateTo) {
      where.createdAt = {};
      if (dateFrom) {
        where.createdAt.gte = new Date(dateFrom);
      }
      if (dateTo) {
        where.createdAt.lte = new Date(dateTo);
      }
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

    const rankedTeams = search ? this.rankResults(teams, search) : teams;
    const teamsWithPlayerCount = rankedTeams.map((team) => ({
      ...team,
      playerCount: team._count.players,
      _count: undefined,
    }));

    const result = {
      teams: teamsWithPlayerCount,
      total,
      skip: skip || 0,
      limit: limit || 10,
      hasMore: (skip || 0) + (limit || 10) < total,
    };

    await this.cacheManager.set(cacheKey, result, 300);
    return result;
  }

  async getPopularSearches(limit: number = 10) {
    const sorted = Array.from(this.searchHistory.entries())
      .sort((a, b) => b[1] - a[1])
      .slice(0, limit)
      .map(([term]) => term);

    return { searches: sorted };
  }

  private trackSearch(type: string, searchTerm?: string) {
    if (searchTerm) {
      const key = `${type}:${searchTerm}`;
      this.searchHistory.set(key, (this.searchHistory.get(key) || 0) + 1);
    }
  }
}
