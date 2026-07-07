import { Injectable, Logger } from '@nestjs/common';
import { FootballService } from '../football/football.service';
import {
  ALL_INGESTION_LEAGUES,
  currentFootballSeasonStartYear,
  type LeagueDefinition,
} from '../../shared/config/leagues.config';
import {
  MatchSeasonStatsRepository,
  PlayerStatsRepository,
  TeamSeasonStatsRepository,
  type MatchStatRow,
  type PlayerStatRow,
  type TeamStatRow,
} from '../../domains/stats-warehouse/repositories/warehouse.repositories';
import { sleep } from '../../common/scraper/scraper-http';

type FootballDataScorer = {
  player?: { id?: number; name?: string };
  team?: { name?: string };
  goals?: number;
  assists?: number | null;
  penalties?: number | null;
};

@Injectable()
export class FootballDataIngestionService {
  private readonly logger = new Logger(FootballDataIngestionService.name);

  constructor(
    private readonly football: FootballService,
    private readonly playerStats: PlayerStatsRepository,
    private readonly teamStats: TeamSeasonStatsRepository,
    private readonly matchStats: MatchSeasonStatsRepository,
  ) {}

  getSeasonYear(override?: number): number {
    if (override != null && Number.isFinite(override)) return override;
    return currentFootballSeasonStartYear();
  }

  async syncLeagueScorers(league: LeagueDefinition, season?: number) {
    const seasonYear = this.getSeasonYear(season);
    const data = await this.football.getTopScorers(league.legacyLeagueId, seasonYear);
    const scorers = (data?.response ?? []) as FootballDataScorer[];

    const rows: PlayerStatRow[] = scorers
      .filter((s) => s.player?.name)
      .map((s) => ({
        externalId: `fd_${s.player!.id ?? s.player!.name}`,
        playerName: s.player!.name!,
        teamName: s.team?.name,
        league: league.name,
        season: String(seasonYear),
        position: 'FWD',
        minutes: 0,
        metrics: {
          goals: Number(s.goals ?? 0),
          assists: Number(s.assists ?? 0),
          penalties: Number(s.penalties ?? 0),
        },
        source: 'football-data',
      }));

    const { synced } = await this.playerStats.upsertBatch(rows);
    this.logger.log(`Football-Data ${league.key}: synced ${synced} scorers`);
    return { league: league.key, season: seasonYear, scorers: rows.length, synced };
  }

  async syncLeagueStandings(league: LeagueDefinition, season?: number) {
    const seasonYear = this.getSeasonYear(season);
    const data = await this.football.getStandings(league.legacyLeagueId, seasonYear);
    const standings = (data?.response ?? []) as Array<{
      table?: Array<{
        team?: { id?: number; name?: string };
        points?: number;
        goalDifference?: number;
        playedGames?: number;
        won?: number;
        draw?: number;
        lost?: number;
      }>;
    }>;

    const table = standings[0]?.table ?? [];
    const rows: TeamStatRow[] = table
      .filter((r) => r.team?.name)
      .map((r) => ({
        externalId: `fd_team_${r.team!.id ?? r.team!.name}`,
        teamName: r.team!.name!,
        league: league.name,
        season: String(seasonYear),
        metrics: {
          points: Number(r.points ?? 0),
          goal_difference: Number(r.goalDifference ?? 0),
          played: Number(r.playedGames ?? 0),
          wins: Number(r.won ?? 0),
          draws: Number(r.draw ?? 0),
          losses: Number(r.lost ?? 0),
        },
        source: 'football-data',
      }));

    const { synced } = await this.teamStats.upsertBatch(rows);
    return { league: league.key, season: seasonYear, teams: rows.length, synced };
  }

  async syncLeagueMatches(league: LeagueDefinition, season?: number) {
    const seasonYear = this.getSeasonYear(season);
    const data = await this.football.getClubsSearch(league.name);
    const teams = (data?.data ?? []) as Array<{ id?: number; name?: string }>;

    const matchRows: MatchStatRow[] = [];
    for (const team of teams.slice(0, 5)) {
      if (!team.id) continue;
      try {
        const matches = await this.football.getTeamMatches(team.id, { season: String(seasonYear) });
        const list = (matches?.response ?? []) as Array<{
          id?: number;
          utcDate?: string;
          homeTeam?: { name?: string };
          awayTeam?: { name?: string };
          score?: { fullTime?: { home?: number; away?: number } };
        }>;
        for (const m of list) {
          if (!m.id) continue;
          matchRows.push({
            externalId: `fd_match_${m.id}`,
            competition: league.name,
            season: String(seasonYear),
            homeTeam: m.homeTeam?.name ?? 'Home',
            awayTeam: m.awayTeam?.name ?? 'Away',
            homeGoals: m.score?.fullTime?.home,
            awayGoals: m.score?.fullTime?.away,
            playedAt: m.utcDate ? new Date(m.utcDate) : undefined,
            metrics: {},
            source: 'football-data',
          });
        }
      } catch {
        /* skip team on error */
      }
      await sleep(500);
    }

    const { synced } = await this.matchStats.upsertBatch(matchRows);
    return { league: league.key, season: seasonYear, matches: matchRows.length, synced };
  }

  async syncLeague(league: LeagueDefinition, season?: number) {
    const scorers = await this.syncLeagueScorers(league, season);
    const standings = await this.syncLeagueStandings(league, season);
    const matches = await this.syncLeagueMatches(league, season);
    return { scorers, standings, matches };
  }

  async syncAllScorers(season?: number) {
    const seasonYear = this.getSeasonYear(season);
    const results = [];
    const errors: { league: string; message: string }[] = [];

    for (const league of ALL_INGESTION_LEAGUES) {
      if (!league.legacyLeagueId || !league.footballDataCode) continue;
      try {
        results.push(await this.syncLeague(league, seasonYear));
      } catch (error) {
        const message = error instanceof Error ? error.message : String(error);
        this.logger.error(`Football-Data ingest failed for ${league.key}: ${message}`);
        errors.push({ league: league.key, message });
      }
      await sleep(1500);
    }

    return { season: seasonYear, results, errors };
  }
}
