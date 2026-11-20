/** Subset of the Football-Data.org v4 payloads this gateway reads. Every field is optional upstream. */

export interface FdTeam {
  id?: number;
  name?: string;
  shortName?: string;
  tla?: string;
  crest?: string;
  emblem?: string;
  logo?: string;
  address?: string;
  area?: { name?: string };
  country?: string;
  formation?: string;
  lineup?: FdLineupPlayer[];
  bench?: FdLineupPlayer[];
  coach?: { id?: number; name?: string };
}

export interface FdLineupPlayer {
  id?: number;
  name?: string;
  position?: string;
  shirtNumber?: number;
  grid?: string;
}

export interface FdPerson {
  id?: number;
  name?: string;
  firstName?: string;
  lastName?: string;
  position?: string;
  nationality?: string;
  shirtNumber?: number;
  photo?: string;
}

export interface FdScorePair {
  home?: number | null;
  away?: number | null;
}

export interface FdScore {
  winner?: string | null;
  fullTime?: FdScorePair;
  halfTime?: FdScorePair;
  extraTime?: FdScorePair;
  penalties?: FdScorePair;
}

export interface FdGoal {
  minute?: number | null;
  injuryTime?: number | null;
  type?: string;
  team?: FdTeam;
  scorer?: FdPerson;
  assist?: FdPerson | null;
}

export interface FdBooking {
  minute?: number | null;
  team?: FdTeam;
  player?: FdPerson;
  card?: string;
}

export interface FdSubstitution {
  minute?: number | null;
  team?: FdTeam;
  playerIn?: FdPerson;
  playerOut?: FdPerson;
}

export interface FdCompetition {
  id?: number;
  name?: string;
  code?: string;
  emblem?: string;
  logo?: string;
}

export interface FdMatch {
  id?: number;
  utcDate?: string;
  lastUpdated?: string;
  date?: string;
  status?: string;
  minute?: number | string | null;
  injuryTime?: number | null;
  matchday?: number | null;
  stage?: string;
  venue?: string | { name?: string; city?: string } | null;
  competition?: FdCompetition;
  homeTeam?: FdTeam;
  awayTeam?: FdTeam;
  score?: FdScore;
  goals?: FdGoal[];
  bookings?: FdBooking[];
  substitutions?: FdSubstitution[];
  referees?: { id?: number; name?: string; type?: string }[];
}

export interface FdMatchList {
  matches?: FdMatch[];
}

export interface FdTeamList {
  teams?: FdTeam[];
  competition?: FdCompetition;
}

export interface FdScorer {
  player?: FdPerson;
  person?: FdPerson;
  team?: FdTeam;
  goals?: number | null;
  numberOfGoals?: number | null;
  assists?: number | null;
  playedMatches?: number | null;
}

export interface FdScorerList {
  scorers?: FdScorer[];
}

export interface StandingVenueSplit {
  played: number;
  win: number;
  draw: number;
  lose: number;
  goals: { for: number; against: number };
}

export interface FdStandingRow {
  position?: number;
  rank?: number;
  team?: FdTeam;
  playedGames?: number;
  played?: number;
  won?: number;
  draw?: number;
  lost?: number;
  goalsFor?: number;
  goalsAgainst?: number;
  points?: number;
  goalDifference?: number;
  /** League HOME table for this club, when Football-Data sent one. */
  home?: StandingVenueSplit;
  /** League AWAY table for this club, when Football-Data sent one. */
  away?: StandingVenueSplit;
}

export interface FdStandingGroup {
  stage?: string;
  type?: string;
  group?: string | null;
  table?: FdStandingRow[];
  standings?: FdStandingGroup[];
}

export interface FdStandings {
  standings?: FdStandingGroup[];
}

export interface FdCompetitionList {
  competitions?: FdCompetition[];
}

/* ---- Gateway (API-Football-compatible) output shapes ---- */

export interface TeamLite {
  id?: number;
  name?: string;
  logo?: string;
}

export interface MatchStatus {
  short: string;
  long: string;
  elapsed?: number;
}

export interface MatchEvent {
  time: { elapsed: number; extra?: number };
  team: TeamLite;
  player: { id: number; name: string };
  assist?: { id: number; name: string };
  type: 'Goal' | 'Card' | 'subst';
  detail: string;
}

export interface LineupPlayer {
  player: { id?: number; name?: string; number?: number; pos?: string; grid: string | null };
}

export interface Lineup {
  team?: TeamLite;
  formation?: string;
  startXI: LineupPlayer[];
  substitutes: LineupPlayer[];
  coach?: { id?: number; name?: string };
}

export interface TeamStatistics {
  team?: TeamLite;
  statistics: { type: string; value: number }[];
  synthetic: true;
}

export interface GoalsPair {
  home: number | null;
  away: number | null;
}

export interface NormalizedMatch {
  fixture: {
    id?: number;
    date?: string;
    timestamp?: number;
    status: MatchStatus;
    venue?: { name?: string; city?: string };
    referee?: string;
  };
  league?: { id?: number; name?: string; logo?: string; round?: string };
  teams: { home?: TeamLite; away?: TeamLite };
  goals?: GoalsPair;
  score?: {
    fulltime: GoalsPair;
    halftime?: GoalsPair;
    extratime?: GoalsPair;
    penalty?: GoalsPair;
  };
  events?: MatchEvent[];
  lineups?: Lineup[];
  statistics?: TeamStatistics[];
}

export interface StandingSummaryRow {
  position?: number;
  team_id?: number;
  team_name?: string;
  played?: number;
  points: number;
  goal_difference: number;
}

export interface ScorerEntry {
  player: { id?: number; name?: string; photo: null };
  statistics: { team: TeamLite; goals: { total: number; assists: number } }[];
}
