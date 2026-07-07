import { Injectable, Logger } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import {
  currentFootballSeasonStartYear,
  findLeagueBySlug,
  TOP_5_LEAGUES,
  type TopLeagueDefinition,
} from './top-leagues.config';
import { sleep, launchStealthBrowser } from '../../common/scraper/scraper-http';

export type UnderstatMatchDto = {
  id: string;
  datetime: string;
  isResult: boolean;
  homeTeam: { id: string; name: string; shortName?: string };
  awayTeam: { id: string; name: string; shortName?: string };
  goals: { home: number | null; away: number | null };
  xG: { home: number | null; away: number | null };
  forecast: { homeWin: number | null; draw: number | null; awayWin: number | null } | null;
};

export type UnderstatTeamDto = {
  id: string;
  name: string;
  xG: number | null;
  xGA: number | null;
  npxG: number | null;
  npxGA: number | null;
  scored: number | null;
  missed: number | null;
  wins: number | null;
  draws: number | null;
  loses: number | null;
  pts: number | null;
  npp: number | null;
};

export type UnderstatPlayerDto = {
  id: string;
  playerName: string;
  teamName: string;
  position: string;
  games: number | null;
  minutes: number | null;
  goals: number | null;
  assists: number | null;
  xG: number | null;
  xA: number | null;
  npg: number | null;
  npxG: number | null;
  shots: number | null;
  keyPasses: number | null;
  xGChain: number | null;
  xGBuildup: number | null;
};

export type UnderstatLeaguePayload = {
  league: TopLeagueDefinition;
  season: number;
  scrapedAt: string;
  source: 'understat';
  url: string;
  matches: UnderstatMatchDto[];
  teams: UnderstatTeamDto[];
  players: UnderstatPlayerDto[];
};

type RawSide = { id: string; title: string; short_title?: string };
type RawMatch = {
  id: string;
  isResult: boolean;
  datetime: string;
  h: RawSide;
  a: RawSide;
  goals?: { h: string | number; a: string | number };
  xG?: { h: string | number; a: string | number };
  forecast?: { w?: number; d?: number; l?: number };
};
type RawTeam = {
  id: string;
  title: string;
  xG?: string | number;
  xGA?: string | number;
  npxG?: string | number;
  npxGA?: string | number;
  scored?: string | number;
  missed?: string | number;
  wins?: string | number;
  draws?: string | number;
  loses?: string | number;
  pts?: string | number;
  npp?: string | number;
};
type RawPlayer = {
  id: string;
  player_name: string;
  team_title?: string;
  position?: string;
  games?: string | number;
  time?: string | number;
  goals?: string | number;
  assists?: string | number;
  xG?: string | number;
  xA?: string | number;
  npg?: string | number;
  npxG?: string | number;
  shots?: string | number;
  key_passes?: string | number;
  xGChain?: string | number;
  xGBuildup?: string | number;
};

const UNDERSTAT_RETRY_SLUGS = new Set(['La_liga', 'Serie_A', 'Ligue_1']);
const UNDERSTAT_MAX_ATTEMPTS = 3;

@Injectable()
export class UnderstatScraperService {
  private readonly logger = new Logger(UnderstatScraperService.name);
  private readonly baseUrl = 'https://understat.com';

  constructor(private readonly configService: ConfigService) {}

  isEnabled(): boolean {
    return this.configService.get<boolean>('understat.enabled') !== false;
  }

  listLeagues() {
    return TOP_5_LEAGUES;
  }

  resolveLeague(slug: string): TopLeagueDefinition {
    const league = findLeagueBySlug(slug);
    if (!league) {
      throw new Error(
        `Unknown league "${slug}". Use slugs: ${TOP_5_LEAGUES.map((l) => l.understatSlug).join(', ')}`,
      );
    }
    return league;
  }

  getSeasonYear(override?: number): number {
    if (override != null && Number.isFinite(override)) return override;
    const configured = this.configService.get<number>('understat.season');
    if (configured) return configured;
    return currentFootballSeasonStartYear();
  }

  async scrapeLeague(slug: string, season?: number): Promise<UnderstatLeaguePayload> {
    if (!this.isEnabled()) {
      throw new Error('Understat scraper is disabled (UNDERSTAT_ENABLED=false)');
    }

    const league = this.resolveLeague(slug);
    const seasonYear = this.getSeasonYear(season);
    const url = `${this.baseUrl}/league/${league.understatSlug}/${seasonYear}`;
    const maxAttempts = UNDERSTAT_RETRY_SLUGS.has(league.understatSlug) ? UNDERSTAT_MAX_ATTEMPTS : 1;

    let lastError: Error | null = null;
    for (let attempt = 1; attempt <= maxAttempts; attempt++) {
      try {
        this.logger.log(
          `Scraping Understat: ${url}${attempt > 1 ? ` (attempt ${attempt}/${maxAttempts})` : ''}`,
        );
        const raw = await this.fetchLeagueAndPlayers(league.understatSlug, seasonYear);
        return {
          league,
          season: seasonYear,
          scrapedAt: new Date().toISOString(),
          source: 'understat',
          url,
          matches: raw.datesData.map((row) => this.normalizeMatch(row)),
          teams: raw.teamsData.map((row) => this.normalizeTeam(row)),
          players: raw.players.map((row) => this.normalizePlayer(row)),
        };
      } catch (error) {
        lastError = error instanceof Error ? error : new Error(String(error));
        if (attempt < maxAttempts) {
          const delayMs = 2000 * attempt;
          this.logger.warn(
            `Understat ${league.understatSlug}/${seasonYear} failed (attempt ${attempt}): ${lastError.message}; retrying in ${delayMs}ms`,
          );
          await sleep(delayMs);
        }
      }
    }

    throw lastError ?? new Error(`Understat scrape failed for ${slug}`);
  }

  async scrapeAllLeagues(season?: number): Promise<{
    season: number;
    scrapedAt: string;
    leagues: UnderstatLeaguePayload[];
    errors: { slug: string; message: string }[];
  }> {
    const seasonYear = this.getSeasonYear(season);
    const leagues: UnderstatLeaguePayload[] = [];
    const errors: { slug: string; message: string }[] = [];

    for (const league of TOP_5_LEAGUES) {
      try {
        leagues.push(await this.scrapeLeague(league.understatSlug, seasonYear));
      } catch (error) {
        const message = error instanceof Error ? error.message : String(error);
        this.logger.error(`Understat scrape failed for ${league.understatSlug}: ${message}`);
        errors.push({ slug: league.understatSlug, message });
      }
      await sleep(2000);
    }

    return {
      season: seasonYear,
      scrapedAt: new Date().toISOString(),
      leagues,
      errors,
    };
  }

  private normalizeMatch(row: RawMatch): UnderstatMatchDto {
    return {
      id: String(row.id),
      datetime: row.datetime,
      isResult: Boolean(row.isResult),
      homeTeam: {
        id: String(row.h?.id ?? ''),
        name: row.h?.title ?? 'Home',
        shortName: row.h?.short_title,
      },
      awayTeam: {
        id: String(row.a?.id ?? ''),
        name: row.a?.title ?? 'Away',
        shortName: row.a?.short_title,
      },
      goals: { home: num(row.goals?.h), away: num(row.goals?.a) },
      xG: { home: num(row.xG?.h), away: num(row.xG?.a) },
      forecast: row.forecast
        ? {
            homeWin: num(row.forecast.w),
            draw: num(row.forecast.d),
            awayWin: num(row.forecast.l),
          }
        : null,
    };
  }

  private normalizeTeam(row: RawTeam): UnderstatTeamDto {
    return {
      id: String(row.id),
      name: row.title,
      xG: num(row.xG),
      xGA: num(row.xGA),
      npxG: num(row.npxG),
      npxGA: num(row.npxGA),
      scored: num(row.scored),
      missed: num(row.missed),
      wins: num(row.wins),
      draws: num(row.draws),
      loses: num(row.loses),
      pts: num(row.pts),
      npp: num(row.npp),
    };
  }

  private normalizePlayer(row: RawPlayer): UnderstatPlayerDto {
    return {
      id: String(row.id),
      playerName: row.player_name,
      teamName: row.team_title ?? 'Unknown',
      position: (row.position ?? 'Unknown').split(' ')[0],
      games: num(row.games),
      minutes: num(row.time),
      goals: num(row.goals),
      assists: num(row.assists),
      xG: num(row.xG),
      xA: num(row.xA),
      npg: num(row.npg),
      npxG: num(row.npxG),
      shots: num(row.shots),
      keyPasses: num(row.key_passes),
      xGChain: num(row.xGChain),
      xGBuildup: num(row.xGBuildup),
    };
  }

  private async fetchLeagueAndPlayers(
    slug: string,
    season: number,
  ): Promise<{ datesData: RawMatch[]; teamsData: RawTeam[]; players: RawPlayer[] }> {
    const headless = this.configService.get<boolean>('understat.headless') !== false;
    const timeoutMs = this.configService.get<number>('understat.timeoutMs') ?? 45000;
    const pageUrl = `${this.baseUrl}/league/${slug}/${season}`;
    const leagueDataNeedle = `/getLeagueData/${slug}/${season}`;

    const browser = await launchStealthBrowser(headless);

    try {
      const page = await browser.newPage();
      let apiPayload: {
        teams?: Record<string, ApiTeam>;
        dates?: Record<string, RawMatch>;
        players?: Record<string, RawPlayer>;
      } | null = null;

      page.on('response', async (response) => {
        const responseUrl = response.url();
        if (response.status() !== 200 || !responseUrl.includes(leagueDataNeedle)) return;
        try {
          apiPayload = (await response.json()) as typeof apiPayload;
        } catch {
          /* ignore parse errors on unrelated responses */
        }
      });

      await page.setUserAgent(
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36',
      );
      await page.goto(pageUrl, { waitUntil: 'domcontentloaded', timeout: timeoutMs });

      const deadline = Date.now() + Math.min(timeoutMs, 30000);
      while ((!apiPayload?.dates && !apiPayload?.teams) && Date.now() < deadline) {
        await sleep(250);
      }

      if (!apiPayload?.dates && !apiPayload?.teams) {
        await page.reload({ waitUntil: 'networkidle2', timeout: timeoutMs });
        const retryDeadline = Date.now() + 15000;
        while ((!apiPayload?.dates && !apiPayload?.teams) && Date.now() < retryDeadline) {
          await sleep(250);
        }
      }

      if (!apiPayload?.dates && !apiPayload?.teams) {
        throw new Error(
          `Understat getLeagueData not captured for ${slug}/${season} — site layout or anti-bot may have changed`,
        );
      }

      const datesData = Object.values(apiPayload.dates ?? {});
      const teamsData = Object.values(apiPayload.teams ?? {}).map((team) =>
        aggregateTeamFromHistory(team),
      );
      const players = Object.values(apiPayload.players ?? {});

      if (datesData.length === 0 && teamsData.length === 0) {
        throw new Error(`Empty Understat payload for ${slug}/${season}`);
      }

      if (!players.length) {
        this.logger.warn(`Understat getPlayersList empty for ${slug}/${season}`);
      }

      this.logger.log(
        `Understat ${slug}/${season}: ${datesData.length} matches, ${teamsData.length} teams, ${players.length} players`,
      );

      return { datesData, teamsData, players };
    } finally {
      await browser.close();
    }
  }
}

type ApiTeam = {
  id: string;
  title: string;
  history?: Array<{
    xG?: number;
    xGA?: number;
    npxG?: number;
    npxGA?: number;
    scored?: number;
    missed?: number;
    result?: string;
  }>;
};

function aggregateTeamFromHistory(team: ApiTeam): RawTeam {
  const history = team.history ?? [];
  let xG = 0;
  let xGA = 0;
  let npxG = 0;
  let npxGA = 0;
  let scored = 0;
  let missed = 0;
  let wins = 0;
  let draws = 0;
  let loses = 0;

  for (const row of history) {
    xG += Number(row.xG) || 0;
    xGA += Number(row.xGA) || 0;
    npxG += Number(row.npxG) || 0;
    npxGA += Number(row.npxGA) || 0;
    scored += Number(row.scored) || 0;
    missed += Number(row.missed) || 0;
    const result = String(row.result ?? '').toLowerCase();
    if (result === 'w') wins += 1;
    else if (result === 'd') draws += 1;
    else if (result === 'l') loses += 1;
  }

  return {
    id: team.id,
    title: team.title,
    xG,
    xGA,
    npxG,
    npxGA,
    scored,
    missed,
    wins,
    draws,
    loses,
    pts: wins * 3 + draws,
    npp: history.length ? xG / history.length : undefined,
  };
}

function num(v: string | number | null | undefined): number | null {
  if (v == null || v === '') return null;
  const n = typeof v === 'number' ? v : Number(v);
  return Number.isFinite(n) ? n : null;
}
