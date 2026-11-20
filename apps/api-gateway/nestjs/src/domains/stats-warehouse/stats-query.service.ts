import { Injectable, NotFoundException } from '@nestjs/common';
import { Prisma } from '@prisma/client';
import { PrismaService } from '../../common/prisma/prisma.service';
import { positionNeedles } from '../../common/position-groups';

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

export type WarehouseMatchResult = {
  match_id: string;
  date: string;
  home: string;
  away: string;
  score: { home: number | null; away: number | null };
  competition: string;
  season: string;
  source: string;
  homeXg?: number | null;
  awayXg?: number | null;
};

export type WarehouseTeamSeasonRow = WarehouseTeamResult & {
  scrapedAt?: string;
  updatedAt?: string;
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
      const needles = positionNeedles(params.position);
      delete where.position;
      where.AND = [
        { position: { not: 'TEAM' } },
        {
          OR: needles.map((needle) => ({
            position: { contains: needle, mode: 'insensitive' as const },
          })),
        },
      ];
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

  async getTeamMatchHistory(teamKey: string, limit = 12, season?: string) {
    const key = teamKey.trim();
    if (!key) return { teamName: null, matches: [] as WarehouseMatchResult[] };

    const teamRow = await this.resolveTeamRow(key);
    const teamName = teamRow?.teamName ?? key;

    const where: Record<string, unknown> = {
      OR: [
        { homeTeam: { contains: teamName, mode: 'insensitive' } },
        { awayTeam: { contains: teamName, mode: 'insensitive' } },
      ],
    };
    if (season) where.season = season;

    const rows = await this.prisma.matchSeasonStats.findMany({
      where,
      orderBy: { playedAt: season ? 'asc' : 'desc' },
      take: Math.min(Math.max(limit, 1), 80),
    });

    return {
      teamName,
      matches: rows.map((m) => this.mapMatch(m)),
    };
  }

  async getTeamSeasons(teamKey: string) {
    const key = teamKey.trim();
    if (!key) return { teamName: null, seasons: [] as WarehouseTeamSeasonRow[] };

    const teamRow = await this.resolveTeamRow(key);
    const teamName = teamRow?.teamName ?? key;
    const externalId = teamRow?.externalId;

    const rows = await this.prisma.teamSeasonStats.findMany({
      where: externalId
        ? {
            OR: [
              { externalId },
              { teamName: { equals: teamName, mode: 'insensitive' } },
            ],
          }
        : { teamName: { equals: teamName, mode: 'insensitive' } },
      orderBy: { season: 'desc' },
      take: 24,
    });

    const seen = new Set<string>();
    const seasons: WarehouseTeamSeasonRow[] = [];
    for (const row of rows) {
      if (seen.has(row.season)) continue;
      seen.add(row.season);
      seasons.push({
        id: row.id,
        externalId: row.externalId,
        teamName: row.teamName,
        league: row.league,
        season: row.season,
        metrics: (row.metrics as Record<string, number>) ?? {},
        source: row.source,
        scrapedAt: row.scrapedAt.toISOString(),
        updatedAt: row.updatedAt.toISOString(),
      });
    }

    return {
      teamName: teamRow?.teamName ?? seasons[0]?.teamName ?? teamName,
      externalId: teamRow?.externalId ?? seasons[0]?.externalId ?? null,
      league: teamRow?.league ?? seasons[0]?.league ?? null,
      seasons,
    };
  }

  async getNights(params: {
    month: number;
    day: number;
    teams?: string[];
    limit?: number;
  }) {
    const month = Math.min(12, Math.max(1, Math.round(params.month) || 1));
    const day = Math.min(31, Math.max(1, Math.round(params.day) || 1));
    const take = Math.min(Math.max(params.limit ?? 24, 1), 80);
    const names = (params.teams ?? [])
      .map((n) => n.trim())
      .filter((n) => n.length > 0)
      .slice(0, 12);

    type NightRow = {
      id: string;
      external_id: string;
      competition: string;
      season: string;
      home_team: string;
      away_team: string;
      home_goals: number | null;
      away_goals: number | null;
      home_xg: number | null;
      away_xg: number | null;
      played_at: Date;
      source: string;
    };

    const rows = await this.prisma.$queryRaw<NightRow[]>(Prisma.sql`
      SELECT id, external_id, competition, season, home_team, away_team,
             home_goals, away_goals, home_xg, away_xg, played_at, source
      FROM match_season_stats
      WHERE played_at IS NOT NULL
        AND EXTRACT(MONTH FROM played_at) = ${month}
        AND EXTRACT(DAY FROM played_at) = ${day}
      ORDER BY played_at DESC
      LIMIT ${take * 2}
    `);

    const mapped = rows.map((m) =>
      this.mapMatch({
        id: m.id,
        externalId: m.external_id,
        competition: m.competition,
        season: m.season,
        homeTeam: m.home_team,
        awayTeam: m.away_team,
        homeGoals: m.home_goals,
        awayGoals: m.away_goals,
        homeXg: m.home_xg,
        awayXg: m.away_xg,
        playedAt: m.played_at,
        source: m.source,
        scrapedAt: m.played_at,
      }),
    );

    const followed = names.map((n) => n.toLowerCase());
    const ranked = [...mapped].sort((a, b) => {
      const aHit = followed.some(
        (n) => a.home.toLowerCase().includes(n) || a.away.toLowerCase().includes(n),
      );
      const bHit = followed.some(
        (n) => b.home.toLowerCase().includes(n) || b.away.toLowerCase().includes(n),
      );
      if (aHit === bHit) return 0;
      return aHit ? -1 : 1;
    });

    return {
      month,
      day,
      matches: ranked.slice(0, take),
    };
  }

  async getHeadToHead(params: { teamA: string; teamB: string; limit?: number }) {
    const teamA = params.teamA.trim();
    const teamB = params.teamB.trim();
    const take = Math.min(Math.max(params.limit ?? 16, 1), 40);
    if (!teamA || !teamB) return { teamA, teamB, meetings: [] as WarehouseMatchResult[] };

    const [rowA, rowB] = await Promise.all([
      this.resolveTeamRow(teamA),
      this.resolveTeamRow(teamB),
    ]);
    const nameA = rowA?.teamName ?? teamA;
    const nameB = rowB?.teamName ?? teamB;

    const rows = await this.prisma.matchSeasonStats.findMany({
      where: {
        OR: [
          {
            AND: [
              { homeTeam: { contains: nameA, mode: 'insensitive' } },
              { awayTeam: { contains: nameB, mode: 'insensitive' } },
            ],
          },
          {
            AND: [
              { homeTeam: { contains: nameB, mode: 'insensitive' } },
              { awayTeam: { contains: nameA, mode: 'insensitive' } },
            ],
          },
        ],
      },
      orderBy: { playedAt: 'asc' },
      take,
    });

    return {
      teamA: nameA,
      teamB: nameB,
      meetings: rows.map((m) => this.mapMatch(m)),
    };
  }

  private async resolveTeamRow(key: string) {
    const isUuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(key);
    return this.prisma.teamSeasonStats.findFirst({
      where: {
        OR: [
          ...(isUuid ? [{ id: key }] : []),
          { externalId: key },
          { teamName: { equals: key, mode: 'insensitive' as const } },
          { teamName: { contains: key, mode: 'insensitive' as const } },
        ],
      },
      orderBy: { updatedAt: 'desc' },
    });
  }

  private mapMatch(m: {
    id: string;
    externalId: string;
    competition: string;
    season: string;
    homeTeam: string;
    awayTeam: string;
    homeGoals: number | null;
    awayGoals: number | null;
    homeXg?: number | null;
    awayXg?: number | null;
    playedAt: Date | null;
    source: string;
    scrapedAt: Date;
  }): WarehouseMatchResult {
    return {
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
      homeXg: m.homeXg ?? null,
      awayXg: m.awayXg ?? null,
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
