import {
  Injectable,
  NotFoundException,
  BadRequestException,
  ConflictException,
} from '@nestjs/common';
import { Prisma } from '@prisma/client';
import { PrismaService } from '../../common/prisma/prisma.service';

type FavoritesJson = {
  playerIds?: string[];
  teams?: Array<{
    id: string;
    name: string;
    crest?: string;
    logoUrl?: string;
    league?: string;
    country?: string;
    addedAt: number;
  }>;
  alertTeamIds?: string[];
};

@Injectable()
export class UsersService {
  constructor(private readonly prisma: PrismaService) {}

  private async getFavoritesJson(userId: string): Promise<FavoritesJson> {
    const preferences = await this.prisma.userPreferences.findUnique({
      where: { userId },
      select: { favorites: true },
    });
    return (preferences?.favorites as FavoritesJson | null) ?? { playerIds: [], teams: [] };
  }

  private async saveFavoritesJson(userId: string, favorites: FavoritesJson) {
    await this.prisma.userPreferences.upsert({
      where: { userId },
      update: {
        favorites,
        updatedAt: new Date(),
      },
      create: {
        userId,
        theme: 'dark',
        language: 'en',
        favorites,
      },
    });
  }

  async getFavoritePlayers(userId: string) {
    const favorites = await this.getFavoritesJson(userId);
    const playerIds = favorites.playerIds ?? [];

    if (playerIds.length === 0) {
      return { player_ids: [], players: [] };
    }

    const players = await this.prisma.playerSeasonStats.findMany({
      where: { id: { in: playerIds } },
      select: {
        id: true,
        playerName: true,
        teamName: true,
        league: true,
        season: true,
        position: true,
      },
    });

    const playerMap = new Map(players.map((p) => [p.id, p]));
    const ordered = playerIds
      .map((id) => playerMap.get(id))
      .filter((p): p is NonNullable<typeof p> => p != null);

    return {
      player_ids: playerIds,
      players: ordered,
    };
  }

  async addFavoritePlayer(userId: string, playerStatsId: string) {
    const player = await this.prisma.playerSeasonStats.findUnique({
      where: { id: playerStatsId },
      select: { id: true },
    });

    if (!player) {
      throw new NotFoundException('Player not found in warehouse');
    }

    const favorites = await this.getFavoritesJson(userId);
    const playerIds = favorites.playerIds ?? [];

    if (playerIds.includes(playerStatsId)) {
      throw new ConflictException('Player is already in favorites');
    }

    const updated = [...playerIds, playerStatsId];
    await this.saveFavoritesJson(userId, { ...favorites, playerIds: updated });

    return {
      message: 'Player added to favorites',
      player_ids: updated,
    };
  }

  async removeFavoritePlayer(userId: string, playerStatsId: string) {
    const favorites = await this.getFavoritesJson(userId);
    const playerIds = favorites.playerIds ?? [];

    if (!playerIds.includes(playerStatsId)) {
      throw new NotFoundException('Player not in favorites');
    }

    const updated = playerIds.filter((id) => id !== playerStatsId);
    await this.saveFavoritesJson(userId, { ...favorites, playerIds: updated });

    return {
      message: 'Player removed from favorites',
      player_ids: updated,
    };
  }

  async getFavoriteTeams(userId: string) {
    const favorites = await this.getFavoritesJson(userId);
    const teams = [...(favorites.teams ?? [])].sort((a, b) => b.addedAt - a.addedAt);
    return {
      teams,
      alert_team_ids: favorites.alertTeamIds ?? [],
    };
  }

  async putFavoriteTeams(
    userId: string,
    body: {
      teams?: FavoritesJson['teams'];
      alert_team_ids?: string[];
    },
  ) {
    const favorites = await this.getFavoritesJson(userId);
    const teams = Array.isArray(body.teams) ? body.teams : favorites.teams ?? [];
    const alertTeamIds = Array.isArray(body.alert_team_ids)
      ? body.alert_team_ids
      : favorites.alertTeamIds ?? [];
    await this.saveFavoritesJson(userId, {
      ...favorites,
      teams,
      alertTeamIds,
    });
    return {
      teams: [...teams].sort((a, b) => b.addedAt - a.addedAt),
      alert_team_ids: alertTeamIds,
    };
  }

  async addFavoriteTeam(
    userId: string,
    team: {
      id: string;
      name: string;
      crest?: string;
      logoUrl?: string;
      league?: string;
      country?: string;
    },
  ) {
    if (!team?.id?.trim() || !team?.name?.trim()) {
      throw new BadRequestException('team id and name are required');
    }
    const favorites = await this.getFavoritesJson(userId);
    const teams = (favorites.teams ?? []).filter((t) => t.id !== team.id);
    teams.push({ ...team, addedAt: Date.now() });
    await this.saveFavoritesJson(userId, { ...favorites, teams });
    return this.getFavoriteTeams(userId);
  }

  async removeFavoriteTeam(userId: string, teamId: string) {
    const favorites = await this.getFavoritesJson(userId);
    const teams = favorites.teams ?? [];
    if (!teams.some((t) => t.id === teamId)) {
      throw new NotFoundException('Team not in favorites');
    }
    await this.saveFavoritesJson(userId, {
      ...favorites,
      teams: teams.filter((t) => t.id !== teamId),
      alertTeamIds: (favorites.alertTeamIds ?? []).filter((id) => id !== teamId),
    });
    return this.getFavoriteTeams(userId);
  }

  async getActivity(userId: string, limit = 20) {
    const take = Math.min(Math.max(limit, 1), 100);

    const [logged, analyses, exports, shares] = await Promise.all([
      this.prisma.activityLog.findMany({
        where: { userId },
        orderBy: { createdAt: 'desc' },
        take,
      }),
      this.prisma.analysis.findMany({
        where: { userId },
        select: { id: true, title: true, createdAt: true },
        orderBy: { createdAt: 'desc' },
        take,
      }),
      this.prisma.dataExport.findMany({
        where: { userId },
        select: { id: true, exportType: true, format: true, createdAt: true },
        orderBy: { createdAt: 'desc' },
        take,
      }),
      this.prisma.analysisShareLink.findMany({
        where: { createdBy: userId },
        select: {
          id: true,
          analysisId: true,
          createdAt: true,
          analysis: { select: { title: true } },
        },
        orderBy: { createdAt: 'desc' },
        take,
      }),
    ]);

    const synthesized = [
      ...analyses.map((a) => ({
        id: `analysis-${a.id}`,
        action: 'analysis_created',
        resource_type: 'analysis',
        resource_id: a.id,
        metadata: { title: a.title },
        created_at: a.createdAt.toISOString(),
      })),
      ...exports.map((e) => ({
        id: `export-${e.id}`,
        action: 'export',
        resource_type: 'data_export',
        resource_id: e.id,
        metadata: { export_type: e.exportType, format: e.format },
        created_at: e.createdAt.toISOString(),
      })),
      ...shares.map((s) => ({
        id: `share-${s.id}`,
        action: 'share',
        resource_type: 'analysis',
        resource_id: s.analysisId,
        metadata: { title: s.analysis?.title ?? null },
        created_at: s.createdAt.toISOString(),
      })),
      ...logged.map((entry) => ({
        id: entry.id,
        action: entry.action,
        resource_type: entry.resourceType,
        resource_id: entry.resourceId,
        metadata: entry.metadata,
        created_at: entry.createdAt.toISOString(),
      })),
    ];

    synthesized.sort(
      (a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime(),
    );

    return {
      events: synthesized.slice(0, take),
      total: synthesized.length,
    };
  }

  async logActivity(
    userId: string,
    action: string,
    resourceType?: string,
    resourceId?: string,
    metadata?: Record<string, unknown>,
  ) {
    if (!userId || !action) {
      throw new BadRequestException('userId and action are required');
    }

    return this.prisma.activityLog.create({
      data: {
        userId,
        action,
        resourceType,
        resourceId,
        metadata: (metadata ?? {}) as Prisma.InputJsonValue,
      },
    });
  }
}
