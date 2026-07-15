import { Injectable, NotFoundException } from '@nestjs/common';
import { PrismaService } from '../../common/prisma/prisma.service';

export type WarehousePlayerResult = {
  id: string;
  playerName: string;
  teamName: string | null;
  league: string | null;
  position: string | null;
  season: string | null;
  minutes: number;
  metrics: Record<string, number>;
  source: string;
};

export type PlayerDetailResult = WarehousePlayerResult & {
  externalId: string;
  scrapedAt: string;
  updatedAt: string;
  marketValue: {
    marketValueEur: number | null;
    contractExpiry: string | null;
    age: number | null;
    source: string;
    scrapedAt: string;
  } | null;
  seasonHistory: WarehousePlayerResult[];
};

export type LeaderEntry = {
  rank: number;
  id: string;
  playerName: string;
  teamName: string | null;
  league: string | null;
  position: string | null;
  season: string | null;
  minutes: number;
  value: number;
  metrics: Record<string, number>;
  source: string;
};

export type WarehouseTeamResult = {
  id: string;
  externalId: string;
  teamName: string;
  league: string | null;
  season: string;
  metrics: Record<string, number>;
  source: string;
};

export type TeamDetailResult = {
  id: string;
  externalId: string;
  teamName: string;
  league: string | null;
  season: string;
  metrics: Record<string, number>;
  source: string;
  scrapedAt: string;
  updatedAt: string;
  topPlayers: WarehousePlayerResult[];
};

@Injectable()
export class StatsQueryService {
  constructor(private readonly prisma: PrismaService) {}

  async searchPlayers(params: {
    q?: string;
    search?: string;
    limit?: number;
    league?: string;
    position?: string;
    season?: string;
  }): Promise<{ players: WarehousePlayerResult[]; total: number }> {
    const term = (params.q ?? params.search ?? '').trim();
    const limit = Math.min(Math.max(params.limit ?? 20, 1), 100);

    const where: Record<string, unknown> = {
      position: { not: 'TEAM' },
    };

    if (term) {
      where.playerName = { contains: term, mode: 'insensitive' };
    }
    if (params.league) {
      where.league = { contains: params.league, mode: 'insensitive' };
    }
    if (params.position) {
      where.position = { contains: params.position, mode: 'insensitive' };
    }
    if (params.season) {
      where.season = params.season;
    }

    const [rows, total] = await Promise.all([
      this.prisma.playerSeasonStats.findMany({
        where,
        orderBy: [{ updatedAt: 'desc' }, { playerName: 'asc' }],
        take: limit,
      }),
      this.prisma.playerSeasonStats.count({ where }),
    ]);

    const players = rows.map((row) => ({
      id: row.id,
      playerName: row.playerName,
      teamName: row.teamName,
      league: row.league,
      position: row.position,
      season: row.season,
      minutes: row.minutes,
      metrics: (row.metrics as Record<string, number>) ?? {},
      source: row.source,
    }));

    return { players, total };
  }

  async getPlayerById(id: string): Promise<PlayerDetailResult> {
    const row = await this.prisma.playerSeasonStats.findUnique({ where: { id } });
    if (!row || row.position === 'TEAM') {
      throw new NotFoundException('Player not found');
    }

    const [marketValue, seasonRows] = await Promise.all([
      this.prisma.playerMarketValue.findFirst({
        where: { externalId: row.externalId },
        orderBy: { scrapedAt: 'desc' },
      }),
      this.prisma.playerSeasonStats.findMany({
        where: { externalId: row.externalId, position: { not: 'TEAM' } },
        orderBy: [{ season: 'desc' }, { updatedAt: 'desc' }],
      }),
    ]);

    const toResult = (r: typeof row): WarehousePlayerResult => ({
      id: r.id,
      playerName: r.playerName,
      teamName: r.teamName,
      league: r.league,
      position: r.position,
      season: r.season,
      minutes: r.minutes,
      metrics: (r.metrics as Record<string, number>) ?? {},
      source: r.source,
    });

    return {
      ...toResult(row),
      externalId: row.externalId,
      scrapedAt: row.scrapedAt.toISOString(),
      updatedAt: row.updatedAt.toISOString(),
      marketValue: marketValue
        ? {
            marketValueEur: marketValue.marketValueEur,
            contractExpiry: marketValue.contractExpiry,
            age: marketValue.age,
            source: marketValue.source,
            scrapedAt: marketValue.scrapedAt.toISOString(),
          }
        : null,
      seasonHistory: seasonRows.map(toResult),
    };
  }

  async getLeaders(params: {
    metric: string;
    league?: string;
    season?: string;
    limit?: number;
  }): Promise<{ metric: string; league: string | null; leaders: LeaderEntry[] }> {
    const metric = (params.metric || 'xg').trim().toLowerCase();
    const limit = Math.min(Math.max(params.limit ?? 20, 1), 100);

    const where: Record<string, unknown> = {
      position: { not: 'TEAM' },
    };
    if (params.league) {
      where.league = { contains: params.league, mode: 'insensitive' };
    }
    if (params.season) {
      where.season = params.season;
    }

    const rows = await this.prisma.playerSeasonStats.findMany({
      where,
      orderBy: { updatedAt: 'desc' },
      take: 500,
    });

    const ranked = rows
      .map((row) => {
        const metrics = (row.metrics as Record<string, number>) ?? {};
        const value = this.resolveMetricValue(metrics, metric);
        return { row, value, metrics };
      })
      .filter((entry) => entry.value > 0)
      .sort((a, b) => b.value - a.value)
      .slice(0, limit);

    return {
      metric,
      league: params.league ?? null,
      leaders: ranked.map((entry, index) => ({
        rank: index + 1,
        id: entry.row.id,
        playerName: entry.row.playerName,
        teamName: entry.row.teamName,
        league: entry.row.league,
        position: entry.row.position,
        season: entry.row.season,
        minutes: entry.row.minutes,
        value: entry.value,
        metrics: entry.metrics,
        source: entry.row.source,
      })),
    };
  }

  private resolveMetricValue(metrics: Record<string, number>, metric: string): number {
    if (metrics[metric] != null) {
      return Number(metrics[metric]) || 0;
    }
    const normalized = metric.replace(/[_\s-]/g, '').toLowerCase();
    for (const [key, raw] of Object.entries(metrics)) {
      if (key.replace(/[_\s-]/g, '').toLowerCase() === normalized) {
        return Number(raw) || 0;
      }
    }
    return 0;
  }

  async searchTeams(params: {
    q?: string;
    search?: string;
    limit?: number;
    league?: string;
    season?: string;
  }): Promise<{ teams: WarehouseTeamResult[]; total: number }> {
    const term = (params.q ?? params.search ?? '').trim();
    const limit = Math.min(Math.max(params.limit ?? 20, 1), 100);

    const where: Record<string, unknown> = {};
    if (term) {
      where.teamName = { contains: term, mode: 'insensitive' };
    }
    if (params.league) {
      where.league = { contains: params.league, mode: 'insensitive' };
    }
    if (params.season) {
      where.season = params.season;
    }

    const [rows, total] = await Promise.all([
      this.prisma.teamSeasonStats.findMany({
        where,
        orderBy: [{ updatedAt: 'desc' }, { teamName: 'asc' }],
        take: limit,
      }),
      this.prisma.teamSeasonStats.count({ where }),
    ]);

    const teams = rows.map((row) => ({
      id: row.id,
      externalId: row.externalId,
      teamName: row.teamName,
      league: row.league,
      season: row.season,
      metrics: (row.metrics as Record<string, number>) ?? {},
      source: row.source,
    }));

    return { teams, total };
  }

  async getWarehouseCounts() {
    const [players, teams, matches, marketValues] = await Promise.all([
      this.prisma.playerSeasonStats.count({ where: { position: { not: 'TEAM' } } }),
      this.prisma.teamSeasonStats.count(),
      this.prisma.matchSeasonStats.count(),
      this.prisma.playerMarketValue.count(),
    ]);

    return { players, teams, matches, marketValues };
  }

  async getTeamById(id: string): Promise<TeamDetailResult> {
    const row = await this.prisma.teamSeasonStats.findUnique({ where: { id } });
    if (!row) {
      throw new NotFoundException('Team not found');
    }

    const topPlayers = await this.prisma.playerSeasonStats.findMany({
      where: {
        teamName: { equals: row.teamName, mode: 'insensitive' },
        season: row.season,
        position: { not: 'TEAM' },
      },
      orderBy: { updatedAt: 'desc' },
      take: 50,
    });

    const ranked = topPlayers
      .map((player) => ({
        player,
        xg: Number((player.metrics as Record<string, number>)?.xg) || 0,
      }))
      .sort((a, b) => b.xg - a.xg)
      .slice(0, 10)
      .map(({ player }) => ({
        id: player.id,
        playerName: player.playerName,
        teamName: player.teamName,
        league: player.league,
        position: player.position,
        season: player.season,
        minutes: player.minutes,
        metrics: (player.metrics as Record<string, number>) ?? {},
        source: player.source,
      }));

    return {
      id: row.id,
      externalId: row.externalId,
      teamName: row.teamName,
      league: row.league,
      season: row.season,
      metrics: (row.metrics as Record<string, number>) ?? {},
      source: row.source,
      scrapedAt: row.scrapedAt.toISOString(),
      updatedAt: row.updatedAt.toISOString(),
      topPlayers: ranked,
    };
  }

  async getTeamMatchHistory(teamKey: string, limit = 12) {
    const key = teamKey.trim();
    if (!key) return { teamName: null, matches: [] as unknown[] };

    const teamRow = await this.prisma.teamSeasonStats.findFirst({
      where: {
        OR: [
          { id: key },
          { externalId: key },
          { teamName: { equals: key, mode: 'insensitive' } },
        ],
      },
      orderBy: { updatedAt: 'desc' },
    });
    const teamName = teamRow?.teamName ?? key;

    const rows = await this.prisma.matchSeasonStats.findMany({
      where: {
        OR: [
          { homeTeam: { contains: teamName, mode: 'insensitive' } },
          { awayTeam: { contains: teamName, mode: 'insensitive' } },
        ],
      },
      orderBy: { playedAt: 'desc' },
      take: Math.min(Math.max(limit, 1), 40),
    });

    return {
      teamName,
      matches: rows.map((m) => ({
        match_id: m.externalId || m.id,
        date: m.playedAt?.toISOString?.() ?? m.scrapedAt.toISOString(),
        home: m.homeTeam,
        away: m.awayTeam,
        score: {
          home: m.homeGoals,
          away: m.awayGoals,
        },
        competition: m.competition,
        season: m.season,
        source: m.source,
        results: [],
      })),
    };
  }

  /** Normalize player/team names for fuzzy warehouse matching. */
  normalizeName(name: string): string {
    return name
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .toLowerCase()
      .replace(/[^a-z0-9\s]/g, ' ')
      .replace(/\s+/g, ' ')
      .trim();
  }

  /**
   * Resolve warehouse entities by query string.
   * Checks ExternalEntityMap first, then falls back to PlayerSeasonStats name match.
   */
  async resolveEntities(params: {
    q: string;
    source?: string;
    entityType?: string;
    limit?: number;
  }): Promise<{
    query: string;
    normalizedQuery: string;
    matches: Array<{
      score: number;
      entityType: string;
      source: string;
      externalId: string;
      canonicalId: string;
      displayName: string;
      fromMap: boolean;
      season?: string | null;
      teamName?: string | null;
      warehouseId?: string;
    }>;
  }> {
    const query = (params.q ?? '').trim();
    const normalizedQuery = this.normalizeName(query);
    const limit = Math.min(Math.max(params.limit ?? 10, 1), 50);
    const entityType = params.entityType ?? 'player';

    if (!normalizedQuery) {
      return { query, normalizedQuery, matches: [] };
    }

    const mapWhere: Record<string, unknown> = {
      entityType,
      OR: [
        { normalizedName: { contains: normalizedQuery } },
        { displayName: { contains: query, mode: 'insensitive' } },
        { externalId: query },
        { canonicalId: query },
      ],
    };
    if (params.source) {
      mapWhere.source = params.source;
    }

    const mapped = await this.prisma.externalEntityMap.findMany({
      where: mapWhere,
      take: limit,
      orderBy: { updatedAt: 'desc' },
    });

    const mapMatches = mapped.map((row) => {
      const exact =
        row.normalizedName === normalizedQuery ||
        row.externalId === query ||
        row.canonicalId === query;
      return {
        score: exact ? 1 : row.normalizedName.startsWith(normalizedQuery) ? 0.85 : 0.7,
        entityType: row.entityType,
        source: row.source,
        externalId: row.externalId,
        canonicalId: row.canonicalId,
        displayName: row.displayName,
        fromMap: true,
      };
    });

    const playerWhere: Record<string, unknown> = {
      position: { not: 'TEAM' },
      playerName: { contains: query, mode: 'insensitive' },
    };
    if (params.source) {
      playerWhere.source = params.source;
    }

    const players = await this.prisma.playerSeasonStats.findMany({
      where: playerWhere,
      take: limit,
      orderBy: { updatedAt: 'desc' },
    });

    const playerMatches = players.map((row) => {
      const normalized = this.normalizeName(row.playerName);
      const exact = normalized === normalizedQuery;
      return {
        score: exact ? 0.95 : normalized.startsWith(normalizedQuery) ? 0.75 : 0.55,
        entityType: 'player',
        source: row.source,
        externalId: row.externalId,
        canonicalId: row.id,
        displayName: row.playerName,
        fromMap: false,
        season: row.season,
        teamName: row.teamName,
        warehouseId: row.id,
      };
    });

    const seen = new Set<string>();
    const matches = [...mapMatches, ...playerMatches]
      .sort((a, b) => b.score - a.score)
      .filter((m) => {
        const key = `${m.source}:${m.externalId}:${m.entityType}`;
        if (seen.has(key)) return false;
        seen.add(key);
        return true;
      })
      .slice(0, limit);

    return { query, normalizedQuery, matches };
  }
}
