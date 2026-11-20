import {
  addDays,
  buildEvents,
  buildStatistics,
  cardKind,
  clampMatchDateTo,
  competitionCode,
  attachVenueSplits,
  extractStandingsTable,
  isIsoDay,
  mapStatus,
  normalizeMatch,
  normalizeScorerEntry,
  parseMinute,
  pickLastN,
  scorerAssists,
  scorerGoals,
  seasonStartYear,
  summarizeStandings,
} from '../../src/modules/football/football-data.mapper';
import type { FdMatch } from '../../src/modules/football/football-data.types';

const ARS = { id: 57, name: 'Arsenal FC', crest: 'ars.png' };
const CHE = { id: 61, name: 'Chelsea FC', crest: 'che.png' };

describe('football-data.mapper', () => {
  describe('competitionCode', () => {
    it('maps legacy ids, passes native ids, rejects junk', () => {
      expect(competitionCode(39)).toBe('PL');
      expect(competitionCode('140')).toBe('PD');
      expect(competitionCode(2021)).toBe('2021');
      expect(competitionCode('PL/../x')).toBeUndefined();
      expect(competitionCode(999)).toBeUndefined();
      expect(competitionCode(undefined)).toBeUndefined();
    });
  });

  describe('seasonStartYear', () => {
    it('uses an August cut-over in UTC', () => {
      expect(seasonStartYear(new Date('2026-11-04T00:00:00Z'))).toBe(2026);
      expect(seasonStartYear(new Date('2027-03-01T00:00:00Z'))).toBe(2026);
      expect(seasonStartYear(new Date('2026-08-01T00:00:00Z'))).toBe(2026);
      expect(seasonStartYear(new Date('2026-07-31T23:59:59Z'))).toBe(2025);
    });
  });

  describe('dates', () => {
    it('validates real calendar days only', () => {
      expect(isIsoDay('2026-02-28')).toBe(true);
      expect(isIsoDay('2026-02-30')).toBe(false);
      expect(isIsoDay('2026-2-1')).toBe(false);
      expect(isIsoDay(20260101)).toBe(false);
    });
    it('adds days across month and year ends', () => {
      expect(addDays('2026-12-31', 1)).toBe('2027-01-01');
    });
    it('clamps windows to 10 inclusive days and ignores reversed ranges', () => {
      expect(clampMatchDateTo('2026-11-01', '2026-11-30')).toBe('2026-11-10');
      expect(clampMatchDateTo('2026-11-01', '2026-11-05')).toBe('2026-11-05');
      expect(clampMatchDateTo('2026-11-05', '2026-11-01')).toBe('2026-11-05');
      expect(clampMatchDateTo('2026-11-05', 'garbage')).toBe('2026-11-05');
      expect(clampMatchDateTo('2026-11-05')).toBe('2026-11-05');
    });
  });

  describe('status', () => {
    it('parses stoppage-time clocks', () => {
      expect(parseMinute('45+2')).toBe(45);
      expect(parseMinute(67)).toBe(67);
      expect(parseMinute('x')).toBeUndefined();
    });
    it('derives the half from the match minute, treating LIVE as in play', () => {
      expect(mapStatus('IN_PLAY', 30)).toEqual({ short: '1H', long: 'In Play', elapsed: 30 });
      expect(mapStatus('LIVE', '78')).toMatchObject({ short: '2H', elapsed: 78 });
      expect(mapStatus('FINISHED')).toEqual({ short: 'FT', long: 'Match Finished' });
      expect(mapStatus(undefined)).toMatchObject({ short: 'NS' });
    });
  });

  describe('cards and events', () => {
    it('treats YELLOW_RED as a sending-off', () => {
      expect(cardKind('YELLOW')).toBe('yellow');
      expect(cardKind('YELLOW_RED')).toBe('second-yellow');
      expect(cardKind('RED')).toBe('red');
    });

    const match: FdMatch = {
      id: 1,
      status: 'FINISHED',
      utcDate: '2026-10-01T19:00:00Z',
      homeTeam: ARS,
      awayTeam: CHE,
      score: { fullTime: { home: 2, away: 1 }, halfTime: { home: 1, away: 0 } },
      goals: [
        { minute: 90, injuryTime: 3, type: 'PENALTY', team: ARS, scorer: { id: 1, name: 'Saka' } },
        { minute: 12, type: 'OWN', team: CHE, scorer: { id: 2, name: 'Colwill' } },
        { minute: 90, team: ARS, scorer: { id: 3, name: 'Rice' } },
      ],
      bookings: [
        { minute: 40, card: 'YELLOW', team: CHE, player: { id: 4, name: 'Caicedo' } },
        { minute: 70, card: 'YELLOW_RED', team: CHE, player: { id: 4, name: 'Caicedo' } },
      ],
    };

    it('orders events by minute then stoppage time, keeping goal details', () => {
      const ev = buildEvents(match);
      expect(ev.map((e) => `${e.time.elapsed}${e.time.extra ? `+${e.time.extra}` : ''} ${e.player.name}`)).toEqual([
        '12 Colwill',
        '40 Caicedo',
        '70 Caicedo',
        '90 Rice',
        '90+3 Saka',
      ]);
      expect(ev[0].detail).toBe('Own Goal');
      expect(ev[2].detail).toBe('Second Yellow card');
      expect(ev[4].detail).toBe('Penalty');
    });

    it('counts a second yellow as a red in synthetic stats', () => {
      const [, away] = buildStatistics(match);
      expect(away.synthetic).toBe(true);
      expect(away.statistics).toEqual([
        { type: 'Goals', value: 1 },
        { type: 'Yellow Cards', value: 1 },
        { type: 'Red Cards', value: 1 },
      ]);
    });

    it('normalizes the match and only attaches details when asked', () => {
      const lite = normalizeMatch(match);
      expect(lite.goals).toEqual({ home: 2, away: 1 });
      expect(lite.events).toBeUndefined();
      expect(lite.fixture.timestamp).toBe(Date.parse('2026-10-01T19:00:00Z') / 1000);
      const full = normalizeMatch(match, true);
      expect(full.events).toHaveLength(5);
      expect(full.statistics).toHaveLength(2);
    });

    it('gives scheduled matches null goals instead of 0-0', () => {
      const m = normalizeMatch({ id: 2, status: 'TIMED', homeTeam: ARS, awayTeam: CHE, score: { fullTime: { home: null, away: null } } });
      expect(m.goals).toEqual({ home: null, away: null });
      expect(m.fixture.status.short).toBe('NS');
    });
  });

  it('pickLastN returns the newest N, newest first', () => {
    expect(pickLastN([1, 2, 3, 4, 5], 2)).toEqual([5, 4]);
    expect(pickLastN([1], 5)).toEqual([1]);
  });

  describe('standings', () => {
    const row = (position: number, name: string, points: number) => ({ position, team: { id: position, name }, points, playedGames: 10, goalDifference: 0 });
    it('prefers the TOTAL table over HOME/AWAY', () => {
      const groups = [
        { type: 'HOME', table: [row(1, 'Home leader', 15)] },
        { type: 'TOTAL', table: [row(1, 'Arsenal', 25)] },
      ];
      expect(extractStandingsTable(groups)[0].team?.name).toBe('Arsenal');
      expect(extractStandingsTable({ standings: groups })[0].team?.name).toBe('Arsenal');
      expect(extractStandingsTable(null)).toEqual([]);
    });
    it('copies HOME and AWAY tables onto TOTAL so the splits add up', () => {
      const groups = attachVenueSplits([
        { type: 'HOME', table: [{ team: { id: 57, name: 'Arsenal' }, playedGames: 6, won: 4, draw: 1, lost: 1, goalsFor: 10, goalsAgainst: 4 }] },
        { type: 'TOTAL', table: [{ team: { id: 57, name: 'Arsenal' }, playedGames: 10, won: 6, draw: 2, lost: 2, goalsFor: 16, goalsAgainst: 8 }] },
        { type: 'AWAY', table: [{ team: { id: 57, name: 'Arsenal' }, playedGames: 4, won: 2, draw: 1, lost: 1, goalsFor: 6, goalsAgainst: 4 }] },
      ]);
      expect(groups[0].type).toBe('TOTAL');
      const team = groups[0].table?.[0];
      expect(team?.home?.played).toBe(6);
      expect(team?.away?.played).toBe(4);
      expect((team?.home?.played ?? 0) + (team?.away?.played ?? 0)).toBe(team?.playedGames);
    });
    it('summarizes top and bottom slices', () => {
      const table = Array.from({ length: 20 }, (_, i) => row(20 - i, `T${20 - i}`, i));
      const s = summarizeStandings(table, 3);
      expect(s.count).toBe(20);
      expect(s.top.map((r) => r.position)).toEqual([1, 2, 3]);
      expect(s.bottom.map((r) => r.position)).toEqual([20, 19, 18]);
    });
  });

  it('normalizes scorers with null assists as 0', () => {
    const e = normalizeScorerEntry({ player: { id: 9, name: 'Haaland' }, team: { id: 65, name: 'Man City' }, goals: 14, assists: null, playedMatches: 10 });
    expect(scorerGoals(e)).toBe(14);
    expect(scorerAssists(e)).toBe(0);
  });
});
