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

    if (total < 2 || total > 4) {
      throw new BadRequestException('Provide 2–4 players via player_ids and/or player_names');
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

  private cleanOpenItem(raw: unknown) {
    const row = (raw ?? {}) as Record<string, unknown>;
    const setKey = String(row.set ?? row.setKey ?? '');
    const playerId = Number(row.id ?? row.playerId);
    const name = String(row.name ?? '').trim();
    const team = String(row.team ?? '').trim();
    const positionGroup = String(row.group ?? row.positionGroup ?? '').trim();
    if (!/^[a-z0-9-]{1,64}$/.test(setKey)) {
      throw new BadRequestException('Invalid competition key');
    }
    if (!Number.isInteger(playerId) || playerId <= 0) {
      throw new BadRequestException('Invalid player id');
    }
    if (!name || name.length > 160 || team.length > 160) {
      throw new BadRequestException('Name and team are required');
    }
    const note = row.note == null || row.note === '' ? null : String(row.note).slice(0, 4000);
    const added = row.addedAt ? new Date(String(row.addedAt)) : new Date();
    return {
      setKey,
      playerId,
      name,
      team,
      positionGroup: positionGroup.slice(0, 16) || 'MF',
      note,
      addedAt: Number.isNaN(added.getTime()) ? new Date() : added,
    };
  }

  private toOpen(row: {
    id: string;
    setKey: string;
    playerId: number;
    name: string;
    team: string;
    positionGroup: string;
    note: string | null;
    addedAt: Date;
  }) {
    return {
      id: row.playerId,
      recordId: row.id,
      set: row.setKey,
      name: row.name,
      team: row.team,
      group: row.positionGroup,
      note: row.note ?? undefined,
      addedAt: row.addedAt.toISOString(),
    };
  }

  async listOpenShortlist(userId: string) {
    const rows = await this.prisma.openDataShortlistItem.findMany({
      where: { userId },
      orderBy: { addedAt: 'asc' },
    });
    return { items: rows.map((r) => this.toOpen(r)) };
  }

  async replaceOpenShortlist(userId: string, items: unknown) {
    if (!Array.isArray(items) || items.length > 200) {
      throw new BadRequestException('items must be an array of at most 200 players');
    }
    const clean = items.map((item) => this.cleanOpenItem(item));
    await this.prisma.$transaction(async (tx) => {
      await tx.openDataShortlistItem.deleteMany({ where: { userId } });
      if (clean.length) {
        await tx.openDataShortlistItem.createMany({
          data: clean.map((c) => ({ ...c, userId })),
        });
      }
    });
    return this.listOpenShortlist(userId);
  }

  async upsertOpenShortlist(userId: string, raw: unknown) {
    const c = this.cleanOpenItem(raw);
    const row = await this.prisma.openDataShortlistItem.upsert({
      where: { userId_setKey_playerId: { userId, setKey: c.setKey, playerId: c.playerId } },
      create: { ...c, userId },
      update: { name: c.name, team: c.team, positionGroup: c.positionGroup, note: c.note },
    });
    return this.toOpen(row);
  }

  async removeOpenShortlist(userId: string, setKey: string, playerId: number) {
    await this.prisma.openDataShortlistItem.deleteMany({ where: { userId, setKey, playerId } });
    return { message: 'Removed from shortlist' };
  }

  private toReport(row: {
    id: string;
    userId: string;
    playerId: number;
    dataSet: string;
    playerName: string;
    team: string | null;
    position: string | null;
    overall: number;
    potential: number | null;
    ratings: unknown;
    recommendation: string;
    strengths: string | null;
    weaknesses: string | null;
    notes: string | null;
    createdAt: Date;
    updatedAt: Date;
  }) {
    return {
      id: row.id,
      owner_id: row.userId,
      player_id: row.playerId,
      player_name: row.playerName,
      data_set: row.dataSet,
      team: row.team,
      position: row.position,
      overall: row.overall,
      potential: row.potential,
      ratings: (row.ratings as Record<string, number>) ?? {},
      recommendation: row.recommendation,
      strengths: row.strengths,
      weaknesses: row.weaknesses,
      notes: row.notes,
      created_at: row.createdAt.toISOString(),
      updated_at: row.updatedAt.toISOString(),
    };
  }

  private cleanReport(raw: unknown, partial = false) {
    const row = (raw ?? {}) as Record<string, unknown>;
    const rec = String(row.recommendation ?? 'monitor');
    if (!['sign', 'monitor', 'reject'].includes(rec)) {
      throw new BadRequestException('recommendation must be sign, monitor or reject');
    }
    const overall = Number(row.overall ?? 6);
    const potential = row.potential == null || row.potential === '' ? null : Number(row.potential);
    if (!Number.isInteger(overall) || overall < 1 || overall > 10) {
      throw new BadRequestException('overall must be 1–10');
    }
    if (potential != null && (!Number.isInteger(potential) || potential < 1 || potential > 10)) {
      throw new BadRequestException('potential must be 1–10');
    }
    const ratings = row.ratings && typeof row.ratings === 'object' ? row.ratings : {};
    const data: Record<string, unknown> = {
      overall,
      potential,
      ratings,
      recommendation: rec,
      strengths: row.strengths == null ? null : String(row.strengths).slice(0, 4000),
      weaknesses: row.weaknesses == null ? null : String(row.weaknesses).slice(0, 4000),
      notes: row.notes == null ? null : String(row.notes).slice(0, 4000),
    };
    if (!partial) {
      const playerId = Number(row.player_id ?? row.playerId);
      const dataSet = String(row.data_set ?? row.dataSet ?? '');
      const playerName = String(row.player_name ?? row.playerName ?? '').trim();
      if (!Number.isInteger(playerId) || playerId <= 0) throw new BadRequestException('Invalid player id');
      if (!/^[a-z0-9-]{1,64}$/.test(dataSet)) throw new BadRequestException('Invalid data set');
      if (!playerName) throw new BadRequestException('Player name is required');
      data.playerId = playerId;
      data.dataSet = dataSet;
      data.playerName = playerName.slice(0, 160);
      data.team = row.team == null ? null : String(row.team).slice(0, 160);
      data.position = row.position == null ? null : String(row.position).slice(0, 80);
    }
    return data;
  }

  async listScoutingReports(userId: string, playerId?: number, dataSet?: string) {
    const rows = await this.prisma.scoutingReport.findMany({
      where: {
        userId,
        ...(playerId ? { playerId } : {}),
        ...(dataSet ? { dataSet } : {}),
      },
      orderBy: { updatedAt: 'desc' },
      take: 200,
    });
    return { reports: rows.map((r) => this.toReport(r)) };
  }

  async createScoutingReport(userId: string, raw: unknown) {
    const data = this.cleanReport(raw);
    const row = await this.prisma.scoutingReport.create({
      data: { ...(data as object), userId } as never,
    });
    return this.toReport(row);
  }

  async updateScoutingReport(userId: string, id: string, raw: unknown) {
    const existing = await this.prisma.scoutingReport.findFirst({ where: { id, userId } });
    if (!existing) throw new NotFoundException('Report not found');
    const data = this.cleanReport(raw, true);
    const row = await this.prisma.scoutingReport.update({ where: { id }, data: data as never });
    return this.toReport(row);
  }

  async deleteScoutingReport(userId: string, id: string) {
    const existing = await this.prisma.scoutingReport.findFirst({ where: { id, userId } });
    if (!existing) throw new NotFoundException('Report not found');
    await this.prisma.scoutingReport.delete({ where: { id } });
    return { message: 'Report deleted' };
  }

  async getScoutNote(userId: string, scope: string, refKey: string) {
    if (!scope || !refKey || scope.length > 40 || refKey.length > 160) {
      throw new BadRequestException('Invalid note key');
    }
    const row = await this.prisma.scoutNote.findUnique({
      where: { userId_scope_refKey: { userId, scope, refKey } },
    });
    return { note: row ? { scope: row.scope, refKey: row.refKey, body: row.body, updatedAt: row.updatedAt.toISOString() } : null };
  }

  async putScoutNote(userId: string, raw: unknown) {
    const row = (raw ?? {}) as Record<string, unknown>;
    const scope = String(row.scope ?? '');
    const refKey = String(row.refKey ?? row.ref ?? '');
    const body = String(row.body ?? '').slice(0, 8000);
    if (!/^[a-z0-9-]{1,40}$/.test(scope) || !refKey || refKey.length > 160) {
      throw new BadRequestException('Invalid note key');
    }
    const saved = await this.prisma.scoutNote.upsert({
      where: { userId_scope_refKey: { userId, scope, refKey } },
      create: { userId, scope, refKey, body },
      update: { body },
    });
    return { scope: saved.scope, refKey: saved.refKey, body: saved.body, updatedAt: saved.updatedAt.toISOString() };
  }
}
