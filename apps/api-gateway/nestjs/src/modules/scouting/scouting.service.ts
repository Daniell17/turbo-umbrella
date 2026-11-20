import { Injectable, Logger, NotFoundException } from '@nestjs/common';
import { PrismaService } from '../../common/prisma/prisma.service';
import { PythonClientService } from '../../shared/integrations/python-client/python-client.service';
import { FootballService } from '../football/football.service';

/** Common short names so "Liverpool", "Arsenal", "Spurs" and "Man City" resolve. */
const CLUB_ALIASES: string[][] = [
  ['liverpool', 'liverpool fc', 'lfc'],
  ['arsenal', 'arsenal fc'],
  ['manchester city', 'man city', 'manchester city fc'],
  ['manchester united', 'man united', 'man utd', 'manchester utd'],
  ['tottenham hotspur', 'tottenham', 'spurs'],
  ['nottingham forest', "nott'm forest", 'nottm forest'],
  ['wolverhampton wanderers', 'wolverhampton', 'wolves'],
  ['brighton and hove albion', 'brighton'],
  ['west ham united', 'west ham'],
  ['newcastle united', 'newcastle'],
  ['crystal palace', 'palace'],
  ['aston villa', 'villa'],
  ['leicester city', 'leicester'],
  ['athletic bilbao', 'athletic club', 'ath bilbao'],
  ['atletico madrid', 'atletico de madrid'],
  ['real sociedad', 'sociedad'],
  ['bayern munich', 'bayern munchen', 'fc bayern'],
  ['borussia dortmund', 'dortmund'],
  ['paris saint germain', 'paris sg', 'psg'],
  ['inter milan', 'internazionale'],
  ['ac milan', 'milan'],
];

@Injectable()
export class ScoutingService {
  private readonly logger = new Logger(ScoutingService.name);

  constructor(
    private readonly python: PythonClientService,
    private readonly prisma: PrismaService,
    private readonly football: FootballService,
  ) {}

  async searchTeams(query: string) {
    const keys = this.lookupKeys(query);
    if (!keys.length) return { teams: [] as Array<{ id: string; name: string; source: string }> };

    const nameOr = keys.map((key) => ({ name: { contains: key, mode: 'insensitive' as const } }));
    const warehouseOr = keys.map((key) => ({ teamName: { contains: key, mode: 'insensitive' as const } }));

    const [dbTeams, warehouseTeams] = await Promise.all([
      this.prisma.team.findMany({
        where: { OR: nameOr },
        take: 20,
      }),
      this.prisma.teamSeasonStats.findMany({
        where: { OR: warehouseOr },
        take: 20,
        orderBy: { updatedAt: 'desc' },
        distinct: ['teamName'],
      }),
    ]);

    const seen = new Set<string>();
    const teams: Array<{ id: string; name: string; source: string; league?: string | null }> = [];

    for (const t of dbTeams) {
      const id = t.id;
      if (seen.has(id)) continue;
      seen.add(id);
      teams.push({ id, name: t.name, source: 'database', league: t.league });
    }
    for (const row of warehouseTeams) {
      const id = row.externalId || row.id;
      if (seen.has(id) || seen.has(row.teamName.toLowerCase())) continue;
      seen.add(id);
      seen.add(row.teamName.toLowerCase());
      teams.push({
        id,
        name: row.teamName,
        source: 'warehouse',
        league: row.league,
      });
    }

    return { teams };
  }

  async generateOppositionReport(userId: string, teamName: string) {
    const resolved = await this.resolveTeam(teamName);
    if (!resolved) {
      throw new NotFoundException(
        `No team found for "${teamName}". Sync the warehouse or pick a known club.`,
      );
    }

    const teamId = resolved.id;
    let profile: Record<string, unknown>;
    try {
      profile = (await this.python.post('/dna/opponent-profile', {
        opponent_id: teamId,
        team_name: resolved.name,
      })) as Record<string, unknown>;
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error);
      this.logger.warn(`DNA opponent profile fallback: ${message}`);
      profile = {
        opponent_name: resolved.name,
        strengths: ['Build-up through midfield'],
        weaknesses: ['Vulnerable on transitions'],
      };
    }

    const warehouseStats = await this.loadWarehouseTeamStats(resolved.name);

    const report = {
      team_name: resolved.name,
      team_id: teamId,
      team_source: resolved.source,
      build_up_patterns: profile['tactical_signature'] || {},
      pressing_triggers: (profile['tactical_signature'] as Record<string, string>)?.pressing_style || 'mid',
      attacking_zones: (profile['strengths'] as string[]) || [],
      corners: (profile['tactical_signature'] as Record<string, string>)?.set_piece_specialty || 'corners',
      weaknesses: profile['weaknesses'] || [],
      full_profile: profile,
      ...(warehouseStats
        ? {
            warehouse_xg: warehouseStats.xg,
            warehouse_xga: warehouseStats.xga,
            warehouse_season: warehouseStats.season,
            warehouse_league: warehouseStats.league,
            warehouse_source: warehouseStats.source,
          }
        : {}),
    };

    const saved = await this.prisma.oppositionReport.create({
      data: {
        userId,
        teamName: resolved.name,
        teamId,
        report: report as object,
      },
    });

    return { id: saved.id, ...report };
  }

  private async resolveTeam(teamName: string): Promise<{ id: string; name: string; source: string } | null> {
    const key = teamName.trim();
    if (!key) return null;

    const db = await this.prisma.team.findFirst({
      where: { name: { equals: key, mode: 'insensitive' } },
    });
    if (db) return { id: db.id, name: db.name, source: 'database' };

    const warehouse = await this.prisma.teamSeasonStats.findFirst({
      where: { teamName: { equals: key, mode: 'insensitive' } },
      orderBy: { updatedAt: 'desc' },
    });
    if (warehouse) {
      return {
        id: warehouse.externalId || warehouse.id,
        name: warehouse.teamName,
        source: 'warehouse',
      };
    }

    const fuzzy = await this.searchTeams(key);
    const ranked = [...fuzzy.teams].sort(
      (a, b) => this.nameDistance(key, a.name) - this.nameDistance(key, b.name),
    );
    const best = ranked[0];
    if (best && this.nameDistance(key, best.name) <= 1) {
      return { id: best.id, name: best.name, source: best.source };
    }

    try {
      const live = await this.football.resolveTeam(key);
      if (live?.name) {
        return {
          id: String(live.footballDataId ?? live.externalId ?? live.id ?? live.name),
          name: live.name,
          source: live.source || 'football_data',
        };
      }
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error);
      this.logger.warn(`Football-Data team resolve failed for "${key}": ${message}`);
    }
    return null;
  }

  private lookupKeys(query: string): string[] {
    const raw = query.trim();
    const norm = this.normalizeClub(raw);
    if (!norm) return [];
    const keys = new Set<string>([raw, norm]);
    for (const group of CLUB_ALIASES) {
      if (group.some((alias) => this.normalizeClub(alias) === norm)) {
        group.forEach((alias) => keys.add(alias));
      }
    }
    return [...keys].filter((key) => key.length >= 3);
  }

  private normalizeClub(name: string): string {
    return name
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .toLowerCase()
      .replace(/&/g, ' and ')
      .replace(/\b(fc|afc|cf|sc)\b/g, ' ')
      .replace(/[^a-z0-9\s']/g, ' ')
      .replace(/\s+/g, ' ')
      .trim();
  }

  /** 0 when the names are the same club; otherwise a small edit distance, or a large number. */
  private nameDistance(query: string, candidate: string): number {
    const a = this.normalizeClub(query);
    const b = this.normalizeClub(candidate);
    if (!a || !b) return 99;
    if (a === b) return 0;
    const keys = this.lookupKeys(query).map((key) => this.normalizeClub(key));
    if (keys.includes(b)) return 0;
    if (Math.abs(a.length - b.length) > 2 || a.length < 5) return 99;
    return this.levenshtein(a, b);
  }

  private levenshtein(a: string, b: string): number {
    const prev = Array.from({ length: b.length + 1 }, (_, i) => i);
    for (let i = 1; i <= a.length; i++) {
      let corner = prev[0];
      prev[0] = i;
      for (let j = 1; j <= b.length; j++) {
        const upper = prev[j];
        prev[j] = a[i - 1] === b[j - 1] ? corner : Math.min(corner, upper, prev[j - 1]) + 1;
        corner = upper;
      }
    }
    return prev[b.length];
  }

  private async loadWarehouseTeamStats(teamName: string) {
    const row = await this.prisma.teamSeasonStats.findFirst({
      where: { teamName: { contains: teamName, mode: 'insensitive' } },
      orderBy: { scrapedAt: 'desc' },
    });

    if (!row) {
      return null;
    }

    const metrics = (row.metrics as Record<string, number>) || {};
    return {
      xg: metrics.xg ?? null,
      xga: metrics.xga ?? null,
      season: row.season,
      league: row.league,
      source: row.source,
    };
  }

  async listReports(userId: string) {
    return this.prisma.oppositionReport.findMany({
      where: { userId },
      orderBy: { createdAt: 'desc' },
      take: 50,
    });
  }

  async getReport(userId: string, reportId: string) {
    const report = await this.prisma.oppositionReport.findFirst({
      where: { id: reportId, userId },
    });
    if (!report) {
      throw new NotFoundException('Scouting report not found');
    }
    return report;
  }

  exportReport(
    report: { id: string; teamName: string; createdAt: Date; report: unknown },
    format: 'markdown' | 'json',
  ) {
    const payload = report.report as Record<string, unknown>;

    if (format === 'json') {
      return {
        contentType: 'application/json',
        body: JSON.stringify(
          {
            id: report.id,
            team_name: report.teamName,
            created_at: report.createdAt.toISOString(),
            ...payload,
          },
          null,
          2,
        ),
        filename: `scouting-${report.teamName.replace(/\s+/g, '-').toLowerCase()}.json`,
      };
    }

    const lines: string[] = [
      `# Opposition Scouting Report: ${report.teamName}`,
      '',
      `Generated: ${report.createdAt.toISOString()}`,
      '',
    ];

    const weaknesses = (payload.weaknesses as string[]) ?? [];
    if (weaknesses.length) {
      lines.push('## Weaknesses', '');
      weaknesses.forEach((w) => lines.push(`- ${w}`));
      lines.push('');
    }

    const attackingZones = (payload.attacking_zones as string[]) ?? [];
    if (attackingZones.length) {
      lines.push('## Attacking Zones', '');
      attackingZones.forEach((z) => lines.push(`- ${z}`));
      lines.push('');
    }

    if (payload.pressing_triggers) {
      lines.push('## Pressing Triggers', '', String(payload.pressing_triggers), '');
    }
    if (payload.corners) {
      lines.push('## Set Pieces', '', String(payload.corners), '');
    }
    if (payload.warehouse_xg != null || payload.warehouse_xga != null) {
      lines.push(
        '## Warehouse Stats',
        '',
        `- xG: ${payload.warehouse_xg ?? '—'}`,
        `- xGA: ${payload.warehouse_xga ?? '—'}`,
        `- Season: ${payload.warehouse_season ?? '—'}`,
        `- League: ${payload.warehouse_league ?? '—'}`,
        '',
      );
    }

    const buildUp = payload.build_up_patterns as Record<string, unknown> | undefined;
    if (buildUp && Object.keys(buildUp).length) {
      lines.push('## Build-up Patterns', '', '```json', JSON.stringify(buildUp, null, 2), '```', '');
    }

    return {
      contentType: 'text/markdown; charset=utf-8',
      body: lines.join('\n'),
      filename: `scouting-${report.teamName.replace(/\s+/g, '-').toLowerCase()}.md`,
    };
  }
}
