import { HttpException } from '@nestjs/common';
import { of, throwError } from 'rxjs';
import { FootballService } from '../../src/modules/football/football.service';

class MemoryCache {
  store = new Map<string, unknown>();
  async get<T>(k: string): Promise<T | undefined> {
    return this.store.get(k) as T | undefined;
  }
  async set(k: string, v: unknown): Promise<void> {
    this.store.set(k, v);
  }
}

function build(get: jest.Mock) {
  const cache = new MemoryCache();
  const config = { get: (k: string) => ({ 'footballData.apiKey': 'k', 'footballData.timeout': 50 } as Record<string, unknown>)[k] };
  const stats = { getLeaders: jest.fn(), searchTeams: jest.fn() };
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const svc = new FootballService({ get } as any, config as any, stats as any, cache as any);
  return { svc, cache };
}

const fdMatch = (id: number, date: string) => ({ id, utcDate: date, status: 'FINISHED', homeTeam: { id: 1, name: 'A' }, awayTeam: { id: 2, name: 'B' }, score: { fullTime: { home: 1, away: 0 } } });

describe('FootballService', () => {
  it('coalesces concurrent identical requests and caches the result', async () => {
    const get = jest.fn(() => of({ data: { matches: [fdMatch(1, '2026-11-01T12:00:00Z')] } }));
    const { svc } = build(get);
    const [a, b] = await Promise.all([svc.getLiveMatches(), svc.getLiveMatches()]);
    await svc.getLiveMatches();
    expect(get).toHaveBeenCalledTimes(1);
    expect(a.results).toBe(1);
    expect(b).toEqual(a);
  });

  it('serves the stale copy when the fresh entry expired and upstream fails', async () => {
    const get = jest.fn().mockReturnValueOnce(of({ data: { matches: [fdMatch(1, '2026-11-01T12:00:00Z')] } }));
    const { svc, cache } = build(get);
    await svc.getLiveMatches();
    cache.store.delete('football_data:/matches?status=LIVE'); // fresh TTL elapsed
    get.mockReturnValue(throwError(() => ({ message: 'boom', response: { status: 500 } })));
    const res = await svc.getLiveMatches();
    expect(res.results).toBe(1);
  });

  it('maps a 404 to HTTP 404 without serving stale data', async () => {
    const get = jest.fn(() => throwError(() => ({ message: 'nf', response: { status: 404 } })));
    const { svc } = build(get);
    await expect(svc.getMatchById(5)).rejects.toMatchObject({ status: 404 });
  });

  it('returns the most recent N finished matches, newest first', async () => {
    const list = [1, 2, 3, 4].map((i) => fdMatch(i, `2026-0${i}-01T12:00:00Z`));
    const get = jest.fn((_url: string) => of({ data: { matches: list } }));
    const { svc } = build(get);
    const res = await svc.getTeamMatches(1, { last: 2 });
    expect(get.mock.calls[0][0]).not.toContain('limit=');
    expect((res.response as unknown as { fixture: { id: number } }[]).map((m) => m.fixture.id)).toEqual([4, 3]);
  });

  it('enforces the local upstream quota with 429', async () => {
    let n = 0;
    const get = jest.fn(() => of({ data: { id: ++n } }));
    const { svc } = build(get);
    for (let i = 1; i <= 10; i += 1) await svc.getTeamById(i);
    const err = await svc.getTeamById(11).catch((e: HttpException) => e);
    expect(err).toBeInstanceOf(HttpException);
    expect((err as HttpException).getStatus()).toBe(429);
    expect(svc.getUpstreamRateLimitStatus().remaining).toBe(0);
  });

  it('caches an upstream 429 and does not call Football-Data again', async () => {
    const get = jest.fn(() => throwError(() => ({ message: 'rl', response: { status: 429, headers: { 'retry-after': '30' } } })));
    const { svc } = build(get);
    await expect(svc.getLiveMatches()).rejects.toBeInstanceOf(HttpException);
    await expect(svc.getLiveMatches()).rejects.toBeInstanceOf(HttpException);
    expect(get).toHaveBeenCalledTimes(1);
  });

  it('rejects unsupported standings leagues with 400', async () => {
    const { svc } = build(jest.fn());
    await expect(svc.getStandings(12345, 2026)).rejects.toMatchObject({ status: 400 });
  });
});

describe('query DTO compatibility with the web app', () => {
  // eslint-disable-next-line @typescript-eslint/no-var-requires
  const { plainToInstance } = require('class-transformer');
  // eslint-disable-next-line @typescript-eslint/no-var-requires
  const { validateSync } = require('class-validator');
  // eslint-disable-next-line @typescript-eslint/no-var-requires
  const dto = require('../../src/modules/football/dto/football.dto');
  const errors = (cls: unknown, q: Record<string, string>) =>
    validateSync(plainToInstance(cls as never, q, { enableImplicitConversion: true }), { whitelist: true, forbidNonWhitelisted: true }).length;

  it('accepts every query shape the frontend sends', () => {
    expect(errors(dto.TeamsQueryDto, { limit: '100' })).toBe(0);
    expect(errors(dto.GetMatchesByDateQueryDto, { date: '2026-11-04', league: '39', season: '2026', timezone: 'Europe/Budapest' })).toBe(0);
    expect(errors(dto.GetMatchesByDateQueryDto, { date: '2026-11-04', dateTo: '2026-11-10', timezone: 'America/Argentina/Buenos_Aires' })).toBe(0);
    expect(errors(dto.GetTeamMatchesQueryDto, { last: '12' })).toBe(0);
    expect(errors(dto.GetTeamMatchesQueryDto, { season: '2026' })).toBe(0);
    expect(errors(dto.H2hQueryDto, { limit: '5' })).toBe(0);
    expect(errors(dto.MatchDayQueryDto, { league: '39', season: '2026' })).toBe(0);
    expect(errors(dto.StatsBundleQueryDto, { league: 'EPL', season: '2026' })).toBe(0);
    expect(errors(dto.ResolveTeamQueryDto, { name: 'Arsenal', league: 'EPL' })).toBe(0);
  });

  it('rejects malformed input', () => {
    expect(errors(dto.GetMatchesByDateQueryDto, { date: 'bad' })).toBeGreaterThan(0);
    expect(errors(dto.GetMatchesByDateQueryDto, { league: 'PL/../x' })).toBeGreaterThan(0);
    expect(errors(dto.GetTeamMatchesQueryDto, { last: '50' })).toBeGreaterThan(0);
  });
});
