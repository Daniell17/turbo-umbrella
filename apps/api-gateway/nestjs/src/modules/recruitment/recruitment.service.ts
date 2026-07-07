import {
  Injectable,
  NotFoundException,
  ForbiddenException,
  BadRequestException,
} from '@nestjs/common';
import { PrismaService } from '../../common/prisma/prisma.service';

type MetricRecord = Record<string, number>;

export const SHORTLIST_ITEM_STATUSES = ['watchlist', 'shortlist', 'contacted'] as const;
export type ShortlistItemStatus = (typeof SHORTLIST_ITEM_STATUSES)[number];

@Injectable()
export class RecruitmentService {
  constructor(private readonly prisma: PrismaService) {}

  private cosineSimilarity(a: number[], b: number[]): number {
    const dot = a.reduce((sum, v, i) => sum + v * b[i], 0);
    const magA = Math.sqrt(a.reduce((sum, v) => sum + v * v, 0));
    const magB = Math.sqrt(b.reduce((sum, v) => sum + v * v, 0));
    if (magA === 0 || magB === 0) return 0;
    return dot / (magA * magB);
  }

  private vectorFromMetrics(metrics: MetricRecord, keys: string[]): number[] {
    return keys.map((k) => Number(metrics[k] ?? 0));
  }

  private async assertShortlistOwner(shortlistId: string, userId: string) {
    const shortlist = await this.prisma.recruitmentShortlist.findUnique({
      where: { id: shortlistId },
    });
    if (!shortlist) {
      throw new NotFoundException('Shortlist not found');
    }
    if (shortlist.userId !== userId) {
      throw new ForbiddenException('Not authorized to access this shortlist');
    }
    return shortlist;
  }

  async comparePlayers(body: {
    player_ids?: string[];
    player_names?: string[];
    season?: string;
    league_filter?: string;
  }) {
    const ids = body.player_ids ?? [];
    const names = body.player_names ?? [];
    const total = ids.length + names.length;

    if (total < 2 || total > 3) {
      throw new BadRequestException('Provide 2–3 players via player_ids and/or player_names');
    }

    const resolved: Awaited<ReturnType<typeof this.prisma.playerSeasonStats.findUnique>>[] = [];

    for (const id of ids) {
      const row = await this.prisma.playerSeasonStats.findUnique({ where: { id } });
      if (!row) {
        throw new NotFoundException(`Player stats record not found: ${id}`);
      }
      resolved.push(row);
    }

    for (const name of names) {
      const row = await this.prisma.playerSeasonStats.findFirst({
        where: {
          playerName: { contains: name.trim(), mode: 'insensitive' },
          position: { not: 'TEAM' },
          ...(body.season ? { season: body.season } : {}),
          ...(body.league_filter
            ? { league: { contains: body.league_filter, mode: 'insensitive' } }
            : {}),
        },
        orderBy: { updatedAt: 'desc' },
      });
      if (!row) {
        throw new NotFoundException(`No stats found for player "${name}"`);
      }
      resolved.push(row);
    }

    const radarKeys = ['xg', 'xa', 'shots', 'key_passes', 'npg', 'goals', 'assists'];
    const rawMetrics = resolved.map((p) => {
      const m = (p!.metrics as MetricRecord) || {};
      return {
        id: p!.id,
        player_name: p!.playerName,
        team_name: p!.teamName,
        position: p!.position,
        season: p!.season,
        league: p!.league,
        minutes: p!.minutes,
        values: Object.fromEntries(
          radarKeys.map((k) => [k, Number(m[k] ?? m[k.toUpperCase()] ?? 0)]),
        ),
      };
    });

    const maxByKey: Record<string, number> = {};
    for (const key of radarKeys) {
      maxByKey[key] = Math.max(...rawMetrics.map((p) => p.values[key]), 0.01);
    }

    const players = rawMetrics.map((p) => ({
      ...p,
      radar: Object.fromEntries(
        radarKeys.map((k) => [k, Math.round((p.values[k] / maxByKey[k]) * 100)]),
      ),
    }));

    return {
      players,
      radar_axes: radarKeys,
      comparison_summary: {
        highest_xg: players.reduce((best, p) =>
          p.values.xg > best.values.xg ? p : best,
        ).player_name,
        highest_xa: players.reduce((best, p) =>
          p.values.xa > best.values.xa ? p : best,
        ).player_name,
      },
    };
  }

  async findSimilar(body: {
    reference_player_name: string;
    position_filter?: string;
    league_filter?: string;
    limit?: number;
  }) {
    const limit = body.limit || 20;
    const nameQuery = body.reference_player_name.toLowerCase();

    const reference = await this.prisma.playerSeasonStats.findFirst({
      where: {
        playerName: { contains: nameQuery, mode: 'insensitive' },
        position: { not: 'TEAM' },
        ...(body.position_filter
          ? { position: { contains: body.position_filter, mode: 'insensitive' } }
          : {}),
      },
    });

    if (!reference) {
      return {
        reference: null,
        similar: [],
        message: `No player found matching "${body.reference_player_name}". Run stats sync first.`,
      };
    }

    const refMetrics = (reference.metrics as MetricRecord) || {};
    let metricKeys = Object.keys(refMetrics);
    if (metricKeys.length === 0) {
      metricKeys = ['xg', 'xa', 'shots', 'key_passes', 'npg'];
    }

    const refVector = this.vectorFromMetrics(refMetrics, metricKeys);

    const candidates = await this.prisma.playerSeasonStats.findMany({
      where: {
        id: { not: reference.id },
        position: { not: 'TEAM' },
        ...(body.position_filter
          ? { position: { contains: body.position_filter, mode: 'insensitive' } }
          : {}),
        ...(body.league_filter
          ? { league: { contains: body.league_filter, mode: 'insensitive' } }
          : {}),
      },
      take: 500,
    });

    const scored = candidates
      .map((p) => {
        const vec = this.vectorFromMetrics(p.metrics as MetricRecord, metricKeys);
        return {
          player: p,
          similarity: this.cosineSimilarity(refVector, vec),
        };
      })
      .sort((a, b) => b.similarity - a.similarity)
      .slice(0, limit);

    return { reference, similar: scored };
  }

  async createShortlist(userId: string, name: string) {
    return this.prisma.recruitmentShortlist.create({ data: { userId, name } });
  }

  async listShortlists(userId: string) {
    return this.prisma.recruitmentShortlist.findMany({
      where: { userId },
      include: { items: { include: { playerStats: true } } },
      orderBy: { updatedAt: 'desc' },
    });
  }

  async getShortlist(shortlistId: string, userId: string) {
    await this.assertShortlistOwner(shortlistId, userId);
    return this.prisma.recruitmentShortlist.findUnique({
      where: { id: shortlistId },
      include: { items: { include: { playerStats: true } } },
    });
  }

  async updateShortlist(shortlistId: string, userId: string, name: string) {
    await this.assertShortlistOwner(shortlistId, userId);
    return this.prisma.recruitmentShortlist.update({
      where: { id: shortlistId },
      data: { name },
      include: { items: { include: { playerStats: true } } },
    });
  }

  async deleteShortlist(shortlistId: string, userId: string) {
    await this.assertShortlistOwner(shortlistId, userId);
    await this.prisma.recruitmentShortlist.delete({ where: { id: shortlistId } });
    return { message: 'Shortlist deleted successfully' };
  }

  async addToShortlist(shortlistId: string, userId: string, playerStatsId: string, notes?: string) {
    await this.assertShortlistOwner(shortlistId, userId);

    const player = await this.prisma.playerSeasonStats.findUnique({
      where: { id: playerStatsId },
    });
    if (!player) {
      throw new NotFoundException('Player stats record not found');
    }

    return this.prisma.recruitmentShortlistItem.create({
      data: { shortlistId, playerStatsId, notes, status: 'watchlist' },
      include: { playerStats: true },
    });
  }

  async updateShortlistItem(
    shortlistId: string,
    itemId: string,
    userId: string,
    notes?: string,
  ) {
    await this.assertShortlistOwner(shortlistId, userId);

    const item = await this.prisma.recruitmentShortlistItem.findFirst({
      where: { id: itemId, shortlistId },
    });
    if (!item) {
      throw new NotFoundException('Shortlist item not found');
    }

    return this.prisma.recruitmentShortlistItem.update({
      where: { id: itemId },
      data: { notes },
      include: { playerStats: true },
    });
  }

  async updateShortlistItemStatus(
    shortlistId: string,
    itemId: string,
    userId: string,
    status: ShortlistItemStatus,
  ) {
    if (!SHORTLIST_ITEM_STATUSES.includes(status)) {
      throw new BadRequestException(
        `status must be one of: ${SHORTLIST_ITEM_STATUSES.join(', ')}`,
      );
    }

    await this.assertShortlistOwner(shortlistId, userId);

    const item = await this.prisma.recruitmentShortlistItem.findFirst({
      where: { id: itemId, shortlistId },
    });
    if (!item) {
      throw new NotFoundException('Shortlist item not found');
    }

    return this.prisma.recruitmentShortlistItem.update({
      where: { id: itemId },
      data: { status },
      include: { playerStats: true },
    });
  }

  async removeFromShortlist(shortlistId: string, itemId: string, userId: string) {
    await this.assertShortlistOwner(shortlistId, userId);

    const item = await this.prisma.recruitmentShortlistItem.findFirst({
      where: { id: itemId, shortlistId },
    });
    if (!item) {
      throw new NotFoundException('Shortlist item not found');
    }

    await this.prisma.recruitmentShortlistItem.delete({ where: { id: itemId } });
    return { message: 'Player removed from shortlist' };
  }
}
