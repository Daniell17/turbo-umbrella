import { Injectable, Logger } from '@nestjs/common';
import { PythonClientService } from '../../shared/integrations/python-client/python-client.service';
import { PrismaService } from '../../common/prisma/prisma.service';

@Injectable()
export class DNAService {
  private readonly logger = new Logger(DNAService.name);

  constructor(
    private readonly python: PythonClientService,
    private readonly prisma: PrismaService,
  ) {}
  async listTeamsWithDna() {
    const pythonTeams = await this.python.getSafe<{ teams?: unknown[] }>('/dna/teams', { teams: [] });
    if (Array.isArray(pythonTeams.teams) && pythonTeams.teams.length > 0) {
      return { teams: pythonTeams.teams, source: 'ml_core' };
    }

    const [dbTeams, warehouseTeams] = await Promise.all([
      this.prisma.team.findMany({
        where: { isActive: true },
        select: {
          id: true,
          name: true,
          league: true,
          country: true,
          tacticalStyle: true,
          formationPreference: true,
        },
        orderBy: { name: 'asc' },
      }),
      this.prisma.teamSeasonStats.findMany({
        distinct: ['teamName'],
        select: {
          id: true,
          externalId: true,
          teamName: true,
          league: true,
          season: true,
          metrics: true,
          source: true,
        },
        orderBy: { teamName: 'asc' },
        take: 200,
      }),
    ]);

    const warehouseByName = new Map(
      warehouseTeams.map((row) => [row.teamName.toLowerCase(), row]),
    );

    const teams = dbTeams.map((team) => {
      const warehouse = warehouseByName.get(team.name.toLowerCase());
      return {
        id: team.id,
        name: team.name,
        league: team.league,
        country: team.country,
        tacticalStyle: team.tacticalStyle,
        formationPreference: team.formationPreference,
        hasDna: Boolean(warehouse || team.tacticalStyle),
        warehouseId: warehouse?.externalId ?? null,
        season: warehouse?.season ?? null,
        source: warehouse ? 'warehouse' : 'database',
      };
    });

    const dbNames = new Set(dbTeams.map((t) => t.name.toLowerCase()));
    for (const row of warehouseTeams) {
      if (!dbNames.has(row.teamName.toLowerCase())) {
        teams.push({
          id: row.externalId,
          name: row.teamName,
          league: row.league,
          country: null,
          tacticalStyle: null,
          formationPreference: null,
          hasDna: true,
          warehouseId: row.externalId,
          season: row.season,
          source: 'warehouse',
        });
      }
    }

    return { teams, source: 'warehouse' };
  }

  async getDNAInfo() {
    this.logger.log(`Fetching DNA info from Python API`);
    return this.python.getSafe('/dna/', {
      status: 'error',
      message: 'Could not connect to DNA analysis engine',
    });
  }

  async getTeamDNA(teamId: string) {
    return this.python.getSafe(`/dna/team/${teamId}`, {
      status: 'error',
      message: 'Could not fetch team DNA',
    });
  }

  async getTeamVector(teamId: string) {
    return this.python.getSafe(`/dna/team/${teamId}/vector`, {
      status: 'error',
      message: 'Could not fetch team vector',
    });
  }

  analyzeCompatibility(data: unknown) {
    return this.python.post('/dna/compatibility', data);
  }

  getCounterStrategies(data: unknown) {
    return this.python.post('/dna/counter-strategies', data);
  }

  analyzeDNA(data: unknown) {
    return this.python.post('/dna/analyze', data);
  }

  getDNASummary(teamId: string) {
    return this.python.get(`/dna/${teamId}/summary`);
  }

  createOpponentProfile(data: unknown) {
    return this.python.post('/dna/opponent-profile', data);
  }

  getOpponentProfile(opponentId: string) {
    return this.python.get(`/dna/opponent/${opponentId}`);
  }

  predictPerformance(data: unknown) {
    return this.python.post('/dna/predict-performance', data);
  }

  getEvolution(teamId: string, params?: Record<string, string>) {
    return this.python.get(`/dna/${teamId}/evolution`, params);
  }

  predictEvolution(teamId: string) {
    return this.python.get(`/dna/${teamId}/evolution/predict`);
  }

  compareTeams(data: unknown) {
    return this.python.post('/dna/compare', data);
  }

  async exportTeamDNA(teamId: string) {
    const [dna, vector, summary, evolution, dbTeam, warehouseStats] = await Promise.all([
      this.getTeamDNA(teamId),
      this.getTeamVector(teamId),
      this.getDNASummary(teamId).catch(() => null),
      this.getEvolution(teamId, { limit: '12' }).catch(() => null),
      this.prisma.team.findFirst({
        where: { OR: [{ id: teamId }, { name: { equals: teamId, mode: 'insensitive' } }] },
        select: {
          id: true,
          name: true,
          league: true,
          country: true,
          tacticalStyle: true,
          formationPreference: true,
        },
      }),
      this.prisma.teamSeasonStats.findFirst({
        where: {
          OR: [{ externalId: teamId }, { teamName: { equals: teamId, mode: 'insensitive' } }],
        },
        orderBy: { updatedAt: 'desc' },
      }),
    ]);

    return {
      exported_at: new Date().toISOString(),
      team_id: teamId,
      team: dbTeam ?? {
        id: teamId,
        name: (warehouseStats?.teamName as string | undefined) ?? teamId,
        league: warehouseStats?.league ?? null,
      },
      profile: {
        dna,
        vector,
        summary,
        evolution,
      },
      warehouse: warehouseStats
        ? {
            season: warehouseStats.season,
            league: warehouseStats.league,
            metrics: warehouseStats.metrics,
            source: warehouseStats.source,
          }
        : null,
    };
  }
}
