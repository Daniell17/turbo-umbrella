import { Injectable, Logger, NotFoundException } from '@nestjs/common';
import { PrismaService } from '../../common/prisma/prisma.service';
import { PythonClientService } from '../../shared/integrations/python-client/python-client.service';

@Injectable()
export class ScoutingService {
  private readonly logger = new Logger(ScoutingService.name);

  constructor(
    private readonly python: PythonClientService,
    private readonly prisma: PrismaService,
  ) {}

  async searchTeams(query: string) {
    const key = query.toLowerCase();
    const teams = await this.prisma.team.findMany({
      where: { name: { contains: key, mode: 'insensitive' } },
      take: 20,
    });
    if (teams.length > 0) {
      return teams.map((t) => ({ id: t.id, name: t.name, source: 'database' }));
    }
    return [
      { id: key.replace(/\s+/g, '_'), name: query, source: 'resolved' },
    ];
  }

  async generateOppositionReport(userId: string, teamName: string) {
    const teamId = teamName.toLowerCase().replace(/\s+/g, '_');
    let profile: Record<string, unknown>;
    try {
      profile = (await this.python.post('/dna/opponent-profile', {
        opponent_id: teamId,
        team_name: teamName,
      })) as Record<string, unknown>;
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error);
      this.logger.warn(`DNA opponent profile fallback: ${message}`);
      profile = {
        opponent_name: teamName,
        strengths: ['Build-up through midfield'],
        weaknesses: ['Vulnerable on transitions'],
      };
    }

    const warehouseStats = await this.loadWarehouseTeamStats(teamName);

    const report = {
      team_name: teamName,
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
        teamName,
        teamId,
        report: report as object,
      },
    });

    return { id: saved.id, ...report };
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
