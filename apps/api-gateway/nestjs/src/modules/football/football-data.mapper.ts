/**
 * Pure mapping helpers: Football-Data.org v4 -> the API-Football-style shape the frontend reads.
 * No Nest dependencies, so everything here is unit-tested directly (test/unit/football-data.mapper.spec.ts).
 */
import type {
  FdBooking,
  FdLineupPlayer,
  FdMatch,
  FdScorer,
  FdStandingGroup,
  FdStandingRow,
  FdTeam,
  GoalsPair,
  Lineup,
  LineupPlayer,
  MatchEvent,
  MatchStatus,
  NormalizedMatch,
  ScorerEntry,
  StandingSummaryRow,
  TeamLite,
  TeamStatistics,
} from './football-data.types';

/** Legacy (API-Sports style) league IDs -> Football-Data.org competition codes. */
export const LEAGUE_CODE_MAP: Readonly<Record<number, string>> = {
  2: 'CL', 3: 'EL', 39: 'PL', 40: 'ELC', 61: 'FL1', 71: 'BSA', 78: 'BL1', 88: 'DED', 94: 'PPL',
  119: 'DSU', 135: 'SA', 140: 'PD', 144: 'BJL', 179: 'SPL', 203: 'SL', 218: 'ABL', 253: 'MLS', 262: 'MX',
};

/**
 * Resolve a competition path segment. Legacy IDs map to codes; native Football-Data competition
 * IDs (2000-9999) are accepted as-is. Anything else is rejected (undefined).
 */
export function competitionCode(leagueId: number | string | undefined | null): string | undefined {
  if (leagueId == null || leagueId === '') return undefined;
  const n = Number(leagueId);
  if (LEAGUE_CODE_MAP[n]) return LEAGUE_CODE_MAP[n];
  if (Number.isInteger(n) && n >= 2000 && n < 10000) return String(n);
  return undefined;
}

/** Start year of the campaign in progress on `now` (Aug-Jul seasons): Nov 2026 -> 2026, Mar 2027 -> 2026. */
export function seasonStartYear(now: Date = new Date()): number {
  const y = now.getUTCFullYear();
  return now.getUTCMonth() < 7 ? y - 1 : y;
}

const ISO_DAY = /^\d{4}-\d{2}-\d{2}$/;

export function isIsoDay(value: unknown): value is string {
  if (typeof value !== 'string' || !ISO_DAY.test(value)) return false;
  const d = new Date(`${value}T00:00:00Z`);
  return !Number.isNaN(d.getTime()) && d.toISOString().startsWith(value);
}

export function addDays(day: string, days: number): string {
  const d = new Date(`${day}T00:00:00Z`);
  d.setUTCDate(d.getUTCDate() + days);
  return d.toISOString().slice(0, 10);
}

/** Football-Data.org allows at most 10 days on /matches windows; clamp (inclusive) and reject reversed ranges. */
export function clampMatchDateTo(dateFrom: string, dateTo?: string): string {
  if (!dateTo || !isIsoDay(dateFrom) || !isIsoDay(dateTo) || dateTo <= dateFrom) return dateFrom;
  const max = addDays(dateFrom, 9);
  return dateTo > max ? max : dateTo;
}

/** Football-Data sometimes sends the clock as "45+2"; keep the regular-time minute. */
export function parseMinute(raw: unknown): number | undefined {
  if (typeof raw === 'number') return Number.isFinite(raw) ? raw : undefined;
  if (typeof raw === 'string') {
    const n = parseInt(raw, 10);
    return Number.isFinite(n) ? n : undefined;
  }
  return undefined;
}

const STATUS_MAP: Readonly<Record<string, { short: string; long: string }>> = {
  SCHEDULED: { short: 'NS', long: 'Not Started' },
  TIMED: { short: 'NS', long: 'Not Started' },
  PAUSED: { short: 'HT', long: 'Halftime' },
  FINISHED: { short: 'FT', long: 'Match Finished' },
  EXTRA_TIME: { short: 'ET', long: 'Extra Time' },
  PENALTY_SHOOTOUT: { short: 'P', long: 'Penalty Shootout' },
  SUSPENDED: { short: 'SUSP', long: 'Suspended' },
  POSTPONED: { short: 'PST', long: 'Postponed' },
  CANCELLED: { short: 'CANC', long: 'Cancelled' },
  AWARDED: { short: 'AWD', long: 'Awarded' },
};

export function mapStatus(raw?: string, minute?: unknown): MatchStatus {
  const status = String(raw ?? '').toUpperCase();
  const elapsed = parseMinute(minute);
  const mapped =
    status === 'IN_PLAY' || status === 'LIVE'
      ? { short: elapsed != null && elapsed > 45 ? '2H' : '1H', long: 'In Play' }
      : STATUS_MAP[status] ?? { short: status || 'NS', long: status || 'Unknown' };
  return elapsed != null ? { ...mapped, elapsed } : { ...mapped };
}

export function teamLite(team?: FdTeam | null): TeamLite | undefined {
  if (!team) return undefined;
  return { id: team.id, name: team.name ?? team.shortName, logo: team.crest ?? team.emblem ?? team.logo };
}

function mapLineupPlayers(players: FdLineupPlayer[] | undefined, withGrid: boolean): LineupPlayer[] {
  if (!Array.isArray(players)) return [];
  return players.map((p, idx) => ({
    player: {
      id: p?.id,
      name: p?.name,
      number: p?.shirtNumber,
      pos: p?.position,
      grid: withGrid ? (p?.grid ? String(p.grid) : `${Math.floor(idx / 4) + 1}:${(idx % 4) + 1}`) : null,
    },
  }));
}

export function buildLineups(m: FdMatch): Lineup[] {
  return [m.homeTeam, m.awayTeam]
    .filter((t): t is FdTeam => !!t && (Array.isArray(t.lineup) || Array.isArray(t.bench) || !!t.formation))
    .map((t) => ({
      team: teamLite(t),
      formation: t.formation ?? undefined,
      startXI: mapLineupPlayers(t.lineup, true),
      substitutes: mapLineupPlayers(t.bench, false),
      coach: t.coach ? { id: t.coach.id, name: t.coach.name } : undefined,
    }));
}

/** YELLOW_RED (second booking) is a sending-off, not another yellow. */
export function cardKind(card?: string): 'yellow' | 'second-yellow' | 'red' {
  const c = String(card ?? '').toUpperCase();
  if (c === 'YELLOW_RED' || c === 'SECOND_YELLOW') return 'second-yellow';
  if (c.includes('YELLOW')) return 'yellow';
  return 'red';
}

const CARD_LABEL = { yellow: 'Yellow Card', 'second-yellow': 'Second Yellow card', red: 'Red Card' } as const;
const UNKNOWN_TEAM: TeamLite = { id: 0, name: 'Unknown' };

export function buildEvents(m: FdMatch): MatchEvent[] {
  const events: MatchEvent[] = [];
  for (const g of m.goals ?? []) {
    events.push({
      time: { elapsed: g?.minute ?? 0, ...(g?.injuryTime ? { extra: g.injuryTime } : {}) },
      team: teamLite(g?.team) ?? UNKNOWN_TEAM,
      player: { id: g?.scorer?.id ?? 0, name: g?.scorer?.name ?? 'Unknown' },
      assist: g?.assist ? { id: g.assist.id ?? 0, name: g.assist.name ?? '' } : undefined,
      type: 'Goal',
      detail: g?.type === 'OWN' ? 'Own Goal' : g?.type === 'PENALTY' ? 'Penalty' : 'Normal Goal',
    });
  }
  for (const b of m.bookings ?? []) {
    events.push({
      time: { elapsed: b?.minute ?? 0 },
      team: teamLite(b?.team) ?? UNKNOWN_TEAM,
      player: { id: b?.player?.id ?? 0, name: b?.player?.name ?? 'Unknown' },
      type: 'Card',
      detail: CARD_LABEL[cardKind(b?.card)],
    });
  }
  for (const s of m.substitutions ?? []) {
    events.push({
      time: { elapsed: s?.minute ?? 0 },
      team: teamLite(s?.team) ?? UNKNOWN_TEAM,
      player: { id: s?.playerIn?.id ?? 0, name: s?.playerIn?.name ?? 'Unknown' },
      assist: s?.playerOut ? { id: s.playerOut.id ?? 0, name: s.playerOut.name ?? '' } : undefined,
      type: 'subst',
      detail: 'Substitution',
    });
  }
  // stable sort by minute, then stoppage time
  return events
    .map((e, i) => ({ e, i }))
    .sort((a, b) => a.e.time.elapsed - b.e.time.elapsed || (a.e.time.extra ?? 0) - (b.e.time.extra ?? 0) || a.i - b.i)
    .map(({ e }) => e);
}

/** Goals and cards only, flagged synthetic so the UI never presents them as full match stats. */
export function buildStatistics(m: FdMatch): TeamStatistics[] {
  const home = m.homeTeam;
  const away = m.awayTeam;
  if (!home?.id || !away?.id) return [];
  const goals = m.goals ?? [];
  const bookings: FdBooking[] = m.bookings ?? [];
  const count = (teamId: number, kind: 'yellow' | 'red') =>
    bookings.filter((b) => b?.team?.id === teamId && (kind === 'yellow' ? cardKind(b.card) === 'yellow' : cardKind(b.card) !== 'yellow')).length;
  const goalsFor = (teamId: number, side: 'home' | 'away') =>
    m.score?.fullTime?.[side] ?? goals.filter((g) => g?.team?.id === teamId).length;
  const mk = (team: FdTeam, side: 'home' | 'away'): TeamStatistics => ({
    team: teamLite(team),
    statistics: [
      { type: 'Goals', value: goalsFor(team.id!, side) ?? 0 },
      { type: 'Yellow Cards', value: count(team.id!, 'yellow') },
      { type: 'Red Cards', value: count(team.id!, 'red') },
    ],
    synthetic: true,
  });
  return [mk(home, 'home'), mk(away, 'away')];
}

function pair(p?: { home?: number | null; away?: number | null }, nullDefault = false): GoalsPair | undefined {
  if (!p) return undefined;
  const d = nullDefault ? null : 0;
  return { home: p.home ?? d, away: p.away ?? d };
}

export function normalizeMatch(m: FdMatch, detailed = false): NormalizedMatch {
  const utcDate = m.utcDate ?? m.lastUpdated ?? m.date;
  const score = m.score ?? {};
  const status = mapStatus(m.status, m.minute);
  const referees = Array.isArray(m.referees) ? m.referees : [];
  const mainRef = referees.find((r) => String(r?.type ?? '').toUpperCase().includes('REFEREE')) ?? referees[0];
  const ts = utcDate ? new Date(utcDate).getTime() : NaN;
  const ft = score.fullTime;
  const hasScore = !!ft && (ft.home != null || ft.away != null);

  const base: NormalizedMatch = {
    fixture: {
      id: m.id,
      date: utcDate,
      timestamp: Number.isFinite(ts) ? ts / 1000 : undefined,
      status,
      venue: m.venue ? (typeof m.venue === 'string' ? { name: m.venue } : { name: m.venue.name, city: m.venue.city }) : undefined,
      referee: mainRef?.name ?? undefined,
    },
    league: m.competition
      ? {
          id: m.competition.id,
          name: m.competition.name,
          logo: m.competition.emblem ?? m.competition.logo,
          round: m.matchday != null ? `Matchday ${m.matchday}` : m.stage,
        }
      : undefined,
    teams: { home: teamLite(m.homeTeam), away: teamLite(m.awayTeam) },
    goals: hasScore ? pair(ft) : status.short === 'NS' ? { home: null, away: null } : undefined,
    score: ft
      ? {
          fulltime: pair(ft)!,
          halftime: pair(score.halfTime),
          extratime: pair(score.extraTime, true),
          penalty: pair(score.penalties, true),
        }
      : undefined,
  };

  if (detailed) {
    const events = buildEvents(m);
    const lineups = buildLineups(m);
    const statistics = buildStatistics(m);
    if (events.length) base.events = events;
    if (lineups.length) base.lineups = lineups;
    if (statistics.length) base.statistics = statistics;
  }
  return base;
}

/** Football-Data returns /teams/:id/matches in ascending date order; "last N" is the tail, newest first. */
export function pickLastN<T>(list: T[], n: number): T[] {
  return list.slice(-n).reverse();
}

function venueSplit(row: FdStandingRow): NonNullable<FdStandingRow['home']> {
  const win = Number(row.won ?? 0);
  const draw = Number(row.draw ?? 0);
  const lose = Number(row.lost ?? 0);
  const derived = win + draw + lose;
  const played = row.playedGames ?? row.played ?? derived;
  return {
    played,
    win,
    draw,
    lose,
    goals: { for: Number(row.goalsFor ?? 0), against: Number(row.goalsAgainst ?? 0) },
  };
}

function indexVenueTable(table: FdStandingRow[] | undefined): Map<number, NonNullable<FdStandingRow['home']>> {
  const byTeam = new Map<number, NonNullable<FdStandingRow['home']>>();
  for (const row of table ?? []) {
    const id = row?.team?.id;
    if (id == null) continue;
    byTeam.set(id, venueSplit(row));
  }
  return byTeam;
}

/**
 * Football-Data publishes HOME and AWAY as separate tables, not fields on TOTAL.
 * Copy them onto each TOTAL row so home + away equals the league table.
 */
export function attachVenueSplits(groups: FdStandingGroup[]): FdStandingGroup[] {
  if (!Array.isArray(groups) || groups.length === 0) return groups ?? [];
  const homeByTeam = indexVenueTable(groups.find((g) => g?.type === 'HOME')?.table);
  const awayByTeam = indexVenueTable(groups.find((g) => g?.type === 'AWAY')?.table);
  const enriched =
    homeByTeam.size === 0 && awayByTeam.size === 0
      ? groups
      : groups.map((group) => {
          if (group?.type !== 'TOTAL' || !Array.isArray(group.table)) return group;
          return {
            ...group,
            table: group.table.map((row) => {
              const id = row?.team?.id;
              if (id == null) return row;
              const home = homeByTeam.get(id);
              const away = awayByTeam.get(id);
              if (!home && !away) return row;
              return { ...row, ...(home ? { home } : {}), ...(away ? { away } : {}) };
            }),
          };
        });
  const total = enriched.filter((group) => group?.type === 'TOTAL');
  const rest = enriched.filter((group) => group?.type !== 'TOTAL');
  return total.length ? [...total, ...rest] : enriched;
}

/** Find the TOTAL league table inside any of the standings shapes we have seen. */
export function extractStandingsTable(raw: unknown): FdStandingRow[] {
  const groups: unknown[] = Array.isArray(raw) ? raw : (raw as { standings?: unknown[] })?.standings ?? [];
  if (!Array.isArray(groups) || groups.length === 0) return [];
  const asGroups = groups as FdStandingGroup[];
  const total = asGroups.find((g) => g?.type === 'TOTAL' && Array.isArray(g.table)) ?? asGroups.find((g) => Array.isArray(g?.table));
  if (total?.table) return total.table;
  const nested = asGroups[0]?.standings;
  if (Array.isArray(nested)) return extractStandingsTable(nested);
  if (Array.isArray(groups[0])) return groups[0] as FdStandingRow[];
  return [];
}

export function summarizeStandings(table: FdStandingRow[], take = 5) {
  const rows: StandingSummaryRow[] = table
    .map((row) => ({
      position: row?.position ?? row?.rank,
      team_id: row?.team?.id,
      team_name: row?.team?.name ?? row?.team?.shortName,
      played: row?.playedGames ?? row?.played,
      points: row?.points ?? 0,
      goal_difference: row?.goalDifference ?? 0,
    }))
    .filter((r) => r.team_name)
    .sort((a, b) => (a.position ?? 99) - (b.position ?? 99));
  return {
    count: rows.length,
    top: rows.slice(0, take),
    bottom: rows.length > take ? rows.slice(-take).reverse() : [],
  };
}

export function normalizeScorerEntry(entry: FdScorer): ScorerEntry {
  const player = entry.player ?? entry.person ?? {};
  const team = entry.team ?? {};
  return {
    player: { id: player.id, name: player.name ?? player.lastName, photo: null },
    statistics: [
      {
        team: { id: team.id, name: team.name ?? team.shortName, logo: team.crest ?? team.emblem },
        goals: { total: Number(entry.goals ?? entry.numberOfGoals ?? 0), assists: Number(entry.assists ?? 0) },
      },
    ],
  };
}

export const scorerGoals = (s: ScorerEntry) => s.statistics[0]?.goals.total ?? 0;
export const scorerAssists = (s: ScorerEntry) => s.statistics[0]?.goals.assists ?? 0;

/** Upstream query values are interpolated into URLs; only allow safe tokens. */
export function safeToken(value: unknown, pattern = /^[A-Za-z0-9_-]{1,32}$/): string | undefined {
  return typeof value === 'string' && pattern.test(value) ? value : undefined;
}
