import { BadRequestException } from '@nestjs/common';

export const TAG_DATASET_SCHEMA = 'pitchside.tag-dataset.v1';

const EVENT_TYPES = new Set([
  'pass',
  'shot',
  'dribble',
  'pressure',
  'tackle',
  'interception',
  'foul',
  'set_piece',
  'turnover',
]);

export interface NormalizedTagDataset {
  schema: typeof TAG_DATASET_SCHEMA;
  purpose: string;
  exported_at: string | null;
  match: {
    title: string;
    home: string;
    away: string;
    video_kind: string | null;
    video_ref: string | null;
    competition: string | null;
    country: string | null;
  };
  events: Array<{
    id: string;
    t: number;
    type: string;
    team: 'home' | 'away';
    team_name: string | null;
    player: string | null;
    outcome: string | null;
    note: string | null;
  }>;
}

function text(value: unknown, max: number): string | null {
  if (typeof value !== 'string') return null;
  const trimmed = value.trim();
  if (!trimmed) return null;
  return trimmed.slice(0, max);
}

/** Keep only events that already match the Studio tag schema. Rejects anything that is not a dataset. */
export function normalizeTagDataset(payload: unknown): NormalizedTagDataset {
  if (!payload || typeof payload !== 'object' || Array.isArray(payload)) {
    throw new BadRequestException('payload must be an object');
  }
  const raw = payload as Record<string, unknown>;
  if (raw.schema !== TAG_DATASET_SCHEMA) {
    throw new BadRequestException(`schema must be ${TAG_DATASET_SCHEMA}`);
  }
  const matchRaw = raw.match;
  if (!matchRaw || typeof matchRaw !== 'object' || Array.isArray(matchRaw)) {
    throw new BadRequestException('match meta is required');
  }
  const match = matchRaw as Record<string, unknown>;
  const home = text(match.home, 120) ?? 'Home';
  const away = text(match.away, 120) ?? 'Away';
  if (!Array.isArray(raw.events)) {
    throw new BadRequestException('events must be an array');
  }
  if (raw.events.length > 5000) {
    throw new BadRequestException('A dataset can hold at most 5000 events');
  }
  const events = [];
  for (const [index, event] of raw.events.entries()) {
    if (!event || typeof event !== 'object') {
      throw new BadRequestException(`Event ${index} is not an object`);
    }
    const row = event as Record<string, unknown>;
    const type = text(row.type, 40);
    if (!type || !EVENT_TYPES.has(type)) {
      throw new BadRequestException(`Event ${index} has an unknown type`);
    }
    if (typeof row.t !== 'number' || !Number.isFinite(row.t) || row.t < 0 || row.t > 20000) {
      throw new BadRequestException(`Event ${index} needs a time in seconds`);
    }
    const team = row.team === 'away' ? 'away' : row.team === 'home' ? 'home' : null;
    if (!team) throw new BadRequestException(`Event ${index} team must be home or away`);
    events.push({
      id: text(row.id, 80) ?? `e${index}`,
      t: row.t,
      type,
      team,
      team_name: text(row.team_name, 120) ?? (team === 'home' ? home : away),
      player: text(row.player, 120),
      outcome: text(row.outcome, 40),
      note: text(row.note, 500),
    });
  }
  const normalized: NormalizedTagDataset = {
    schema: TAG_DATASET_SCHEMA,
    purpose: text(raw.purpose, 400) ?? 'Private seed dataset built from Studio tags.',
    exported_at: text(raw.exported_at, 40),
    match: {
      title: text(match.title, 200) ?? 'Untitled match',
      home,
      away,
      video_kind: text(match.video_kind, 20),
      video_ref: text(match.video_ref, 500),
      competition: text(match.competition, 120),
      country: text(match.country, 80),
    },
    events,
  };
  if (JSON.stringify(normalized).length > 1_500_000) {
    throw new BadRequestException('Dataset payload is too large');
  }
  return normalized;
}
