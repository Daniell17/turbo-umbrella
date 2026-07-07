import { Injectable } from '@nestjs/common';
import { PrismaService } from '../../common/prisma/prisma.service';
import { PythonClientService } from '../../shared/integrations/python-client/python-client.service';

type ArchiveMatchRecord = {
  match_id: string;
  competition: string;
  date: string;
  home_team: string;
  away_team: string;
  score: string | null;
  style_archetype: string;
  pressing_intensity: string;
  formation_type: string;
  analysis_id: string | null;
  dna_summary: Record<string, number> | null;
  strengths: string[];
  weaknesses: string[];
  home_xg?: number | null;
  away_xg?: number | null;
  source?: string;
};

@Injectable()
export class ArchiveService {
  constructor(
    private readonly python: PythonClientService,
    private readonly prisma: PrismaService,
  ) {}

  async listSeasons() {
    const [matchGroups, teamGroups] = await Promise.all([
      this.prisma.matchSeasonStats.groupBy({
        by: ['competition', 'season'],
        _count: { id: true },
        orderBy: [{ season: 'desc' }, { competition: 'asc' }],
      }),
      this.prisma.teamSeasonStats.groupBy({
        by: ['league', 'season'],
        _count: { id: true },
        orderBy: [{ season: 'desc' }, { league: 'asc' }],
      }),
    ]);

    const seasonMap = new Map<
      string,
      { season: string; leagues: Set<string>; match_count: number; team_count: number }
    >();

    for (const row of matchGroups) {
      const key = row.season;
      const entry = seasonMap.get(key) ?? {
        season: row.season,
        leagues: new Set<string>(),
        match_count: 0,
        team_count: 0,
      };
      entry.leagues.add(row.competition);
      entry.match_count += row._count.id;
      seasonMap.set(key, entry);
    }

    for (const row of teamGroups) {
      const key = row.season;
      const entry = seasonMap.get(key) ?? {
        season: row.season,
        leagues: new Set<string>(),
        match_count: 0,
        team_count: 0,
      };
      if (row.league) {
        entry.leagues.add(row.league);
      }
      entry.team_count += row._count.id;
      seasonMap.set(key, entry);
    }

    const seasons = [...seasonMap.values()]
      .map((entry) => ({
        season: entry.season,
        leagues: [...entry.leagues].sort(),
        match_count: entry.match_count,
        team_count: entry.team_count,
      }))
      .sort((a, b) => b.season.localeCompare(a.season));

    return { seasons, total: seasons.length, source: 'warehouse' as const };
  }

  async listTeams(query: { league?: string; season?: string }) {
    const where: Record<string, unknown> = {};
    if (query.league) {
      where.league = { contains: query.league, mode: 'insensitive' };
    }
    if (query.season) {
      where.season = query.season;
    }

    const rows = await this.prisma.teamSeasonStats.findMany({
      where,
      orderBy: [{ teamName: 'asc' }, { updatedAt: 'desc' }],
      take: 200,
    });

    const teams = rows.map((row) => {
      const metrics = (row.metrics as Record<string, number>) ?? {};
      return {
        id: row.id,
        external_id: row.externalId,
        team_name: row.teamName,
        league: row.league,
        season: row.season,
        xg: Number(metrics.xg ?? metrics.xG ?? 0) || null,
        xga: Number(metrics.xga ?? metrics.xGA ?? 0) || null,
        metrics,
        source: row.source,
      };
    });

    return {
      teams,
      total: teams.length,
      league: query.league ?? null,
      season: query.season ?? null,
      source: 'warehouse' as const,
    };
  }

  async listMatches(query: Record<string, string | undefined>) {
    const warehouse = await this.listMatchesFromWarehouse(query);
    if (warehouse.matches.length > 0) {
      return warehouse;
    }

    const params: Record<string, string> = {};
    if (query.style) params.style = query.style;
    if (query.pressing) params.pressing = query.pressing;
    if (query.formation) params.formation = query.formation;
    if (query.competition) params.competition = query.competition;

    return this.python.getSafe('/archive/matches', { matches: [], total: 0 }, params);
  }

  private async listMatchesFromWarehouse(query: Record<string, string | undefined>) {
    const where: Record<string, unknown> = {};
    if (query.competition) {
      where.competition = { contains: query.competition, mode: 'insensitive' };
    }
    if (query.season) {
      where.season = query.season;
    }

    const rows = await this.prisma.matchSeasonStats.findMany({
      where,
      orderBy: [{ playedAt: 'desc' }, { scrapedAt: 'desc' }],
      take: 200,
    });

    let matches = rows.map((row) => this.mapWarehouseMatch(row));

    if (query.style) {
      matches = matches.filter((m) => m.style_archetype === query.style);
    }
    if (query.pressing) {
      matches = matches.filter((m) => m.pressing_intensity === query.pressing);
    }
    if (query.formation) {
      matches = matches.filter((m) => m.formation_type === query.formation);
    }

    return { matches, total: matches.length, source: 'warehouse' as const };
  }

  private mapWarehouseMatch(row: {
    id: string;
    externalId: string;
    competition: string;
    season: string;
    homeTeam: string;
    awayTeam: string;
    homeGoals: number | null;
    awayGoals: number | null;
    homeXg: number | null;
    awayXg: number | null;
    playedAt: Date | null;
    metrics: unknown;
    source: string;
  }): ArchiveMatchRecord {
    const metrics = (row.metrics as Record<string, unknown>) || {};
    const score =
      row.homeGoals != null && row.awayGoals != null
        ? `${row.homeGoals}-${row.awayGoals}`
        : null;

    return {
      match_id: row.externalId || row.id,
      competition: row.competition,
      date: row.playedAt?.toISOString() ?? row.season,
      home_team: row.homeTeam,
      away_team: row.awayTeam,
      score,
      style_archetype: String(metrics.style_archetype ?? metrics.style ?? 'balanced'),
      pressing_intensity: String(metrics.pressing ?? metrics.pressing_intensity ?? 'mid'),
      formation_type: String(metrics.formation ?? metrics.formation_type ?? '4-3-3'),
      analysis_id: null,
      dna_summary: (metrics.dna_summary as Record<string, number>) ?? null,
      strengths: Array.isArray(metrics.strengths) ? (metrics.strengths as string[]) : [],
      weaknesses: Array.isArray(metrics.weaknesses) ? (metrics.weaknesses as string[]) : [],
      home_xg: row.homeXg,
      away_xg: row.awayXg,
      source: row.source,
    };
  }

  async getMatch(matchId: string) {
    const warehouseMatch = await this.prisma.matchSeasonStats.findFirst({
      where: {
        OR: [{ externalId: matchId }, { id: matchId }],
      },
    });

    if (warehouseMatch) {
      return this.mapWarehouseMatch(warehouseMatch);
    }

    return this.python.get(`/archive/matches/${matchId}`);
  }
}
