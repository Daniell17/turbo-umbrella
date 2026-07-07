import { Injectable, NotFoundException } from '@nestjs/common';
import { PrismaService } from '../../common/prisma/prisma.service';
import { PaginationUtil } from '../../common/utils/pagination.util';
import { DRILL_LIBRARY } from './drills';

@Injectable()
export class TrainingService {
  constructor(private readonly prisma: PrismaService) {}

  async generate(
    userId: string,
    body: {
      focus: string;
      squad_size?: number;
      duration_minutes?: number;
      intensity?: string;
      analysis_id?: string;
    },
  ) {
    const focus = (body.focus || 'general').toLowerCase();
    const duration = body.duration_minutes || 90;
    const intensity = body.intensity || 'medium';

    const matched = DRILL_LIBRARY.filter((d) =>
      d.themes.some((t) => focus.includes(t)),
    );
    const drills = matched.length > 0 ? matched : DRILL_LIBRARY.slice(0, 3);

    const warmup = {
      title: 'Dynamic Warm-up & Rondo',
      duration_minutes: 15,
      coaching_points: ['Ball mastery', 'Scanning before receive', 'Quick tempo'],
    };
    const cooldown = {
      title: 'Cool-down & Review',
      duration_minutes: 10,
      coaching_points: ['Stretching', 'Review pressing triggers from session'],
    };

    const mainDrills = drills.map((d) => ({
      title: d.title,
      duration_minutes: d.duration_minutes,
      coaching_points: d.coaching_points,
      progression: d.progression,
    }));

    const exercises = [warmup, ...mainDrills, cooldown];
    const coachingPoints = drills.flatMap((d) => d.coaching_points);

    const session = await this.prisma.trainingSession.create({
      data: {
        userId,
        focus: body.focus,
        durationMinutes: duration,
        intensity,
        exercises,
        coachingPoints,
        analysisId: body.analysis_id,
      },
    });

    return {
      id: session.id,
      focus: body.focus,
      duration_minutes: duration,
      intensity,
      exercises,
      coaching_points: coachingPoints,
      progression: drills.map((d) => d.progression),
    };
  }

  async listSessions(
    userId: string,
    query: {
      skip?: number;
      limit?: number;
      focus?: string;
      intensity?: string;
      analysis_id?: string;
    } = {},
  ) {
    const { skip, limit } = PaginationUtil.normalize({
      skip: query.skip,
      limit: query.limit ?? 20,
    });
    const take = Math.min(Math.max(limit, 1), 100);

    const where: Record<string, unknown> = { userId };
    if (query.focus) {
      where.focus = { contains: query.focus, mode: 'insensitive' };
    }
    if (query.intensity) {
      where.intensity = query.intensity;
    }
    if (query.analysis_id) {
      where.analysisId = query.analysis_id;
    }

    const [sessions, total] = await Promise.all([
      this.prisma.trainingSession.findMany({
        where,
        orderBy: { createdAt: 'desc' },
        skip,
        take,
      }),
      this.prisma.trainingSession.count({ where }),
    ]);

    const mapped = sessions.map((session) => ({
      id: session.id,
      focus: session.focus,
      duration_minutes: session.durationMinutes,
      intensity: session.intensity,
      exercises: session.exercises,
      coaching_points: session.coachingPoints,
      analysis_id: session.analysisId,
      created_at: session.createdAt.toISOString(),
    }));

    return PaginationUtil.createResult(mapped, total, { skip, limit: take });
  }

  async deleteSession(sessionId: string, userId: string) {
    const session = await this.prisma.trainingSession.findFirst({
      where: { id: sessionId, userId },
    });
    if (!session) {
      throw new NotFoundException('Training session not found');
    }
    await this.prisma.trainingSession.delete({ where: { id: sessionId } });
    return { message: 'Training session deleted', id: sessionId };
  }

  async getSession(sessionId: string, userId: string) {
    const session = await this.prisma.trainingSession.findFirst({
      where: { id: sessionId, userId },
    });
    if (!session) {
      throw new NotFoundException('Training session not found');
    }
    return session;
  }

  async exportSession(sessionId: string, userId: string, format: 'json' | 'markdown' = 'json') {
    const session = await this.getSession(sessionId, userId);
    const exercises = (session.exercises as unknown[]) ?? [];
    const coachingPoints = (session.coachingPoints as string[]) ?? [];

    const payload = {
      id: session.id,
      focus: session.focus,
      duration_minutes: session.durationMinutes,
      intensity: session.intensity,
      exercises,
      coaching_points: coachingPoints,
      analysis_id: session.analysisId,
      created_at: session.createdAt.toISOString(),
    };

    if (format === 'markdown') {
      const lines = [
        `# Training Session — ${session.focus}`,
        '',
        `- **Duration:** ${session.durationMinutes} min`,
        `- **Intensity:** ${session.intensity}`,
        `- **Created:** ${session.createdAt.toISOString()}`,
        '',
        '## Exercises',
        '',
      ];

      for (const ex of exercises) {
        const block = ex as Record<string, unknown>;
        lines.push(`### ${block.title ?? 'Exercise'}`);
        lines.push(`- Duration: ${block.duration_minutes ?? '?'} min`);
        const points = (block.coaching_points as string[]) ?? [];
        if (points.length) {
          lines.push('- Coaching points:');
          for (const p of points) lines.push(`  - ${p}`);
        }
        lines.push('');
      }

      if (coachingPoints.length) {
        lines.push('## Session coaching points', '');
        for (const p of coachingPoints) lines.push(`- ${p}`);
      }

      return { format: 'markdown', content: lines.join('\n'), session: payload };
    }

    return { format: 'json', session: payload };
  }
}
