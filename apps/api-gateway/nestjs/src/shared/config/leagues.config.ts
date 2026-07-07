/**
 * League registry — source capability matrix for all ingestion adapters.
 */
export type LeagueDefinition = {
  key: string;
  name: string;
  country: string;
  footballDataCode: string;
  legacyLeagueId: number;
  understatSlug: string;
  fbrefCompId: number;
  fbrefSlug: string;
  sofascoreTournamentId?: number;
  transfermarktLeagueId?: string;
};

export const TOP_5_LEAGUES: LeagueDefinition[] = [
  {
    key: 'EPL',
    name: 'Premier League',
    country: 'England',
    footballDataCode: 'PL',
    legacyLeagueId: 39,
    understatSlug: 'EPL',
    fbrefCompId: 9,
    fbrefSlug: 'Premier-League',
    sofascoreTournamentId: 17,
    transfermarktLeagueId: 'GB1',
  },
  {
    key: 'LA_LIGA',
    name: 'La Liga',
    country: 'Spain',
    footballDataCode: 'PD',
    legacyLeagueId: 140,
    understatSlug: 'La_liga',
    fbrefCompId: 12,
    fbrefSlug: 'La-Liga',
    sofascoreTournamentId: 8,
    transfermarktLeagueId: 'ES1',
  },
  {
    key: 'BUNDESLIGA',
    name: 'Bundesliga',
    country: 'Germany',
    footballDataCode: 'BL1',
    legacyLeagueId: 78,
    understatSlug: 'Bundesliga',
    fbrefCompId: 20,
    fbrefSlug: 'Bundesliga',
    sofascoreTournamentId: 35,
    transfermarktLeagueId: 'L1',
  },
  {
    key: 'SERIE_A',
    name: 'Serie A',
    country: 'Italy',
    footballDataCode: 'SA',
    legacyLeagueId: 135,
    understatSlug: 'Serie_A',
    fbrefCompId: 11,
    fbrefSlug: 'Serie-A',
    sofascoreTournamentId: 23,
    transfermarktLeagueId: 'IT1',
  },
  {
    key: 'LIGUE_1',
    name: 'Ligue 1',
    country: 'France',
    footballDataCode: 'FL1',
    legacyLeagueId: 61,
    understatSlug: 'Ligue_1',
    fbrefCompId: 13,
    fbrefSlug: 'Ligue-1',
    sofascoreTournamentId: 34,
    transfermarktLeagueId: 'FR1',
  },
];

export const EXTRA_LEAGUES: LeagueDefinition[] = [
  {
    key: 'EREDIVISIE',
    name: 'Eredivisie',
    country: 'Netherlands',
    footballDataCode: 'DED',
    legacyLeagueId: 88,
    understatSlug: '',
    fbrefCompId: 23,
    fbrefSlug: 'Eredivisie',
    sofascoreTournamentId: 37,
    transfermarktLeagueId: 'NL1',
  },
  {
    key: 'PRIMEIRA_LIGA',
    name: 'Primeira Liga',
    country: 'Portugal',
    footballDataCode: 'PPL',
    legacyLeagueId: 94,
    understatSlug: '',
    fbrefCompId: 32,
    fbrefSlug: 'Primeira-Liga',
    sofascoreTournamentId: 238,
    transfermarktLeagueId: 'PO1',
  },
  {
    key: 'CHAMPIONS_LEAGUE',
    name: 'Champions League',
    country: 'Europe',
    footballDataCode: 'CL',
    legacyLeagueId: 2,
    understatSlug: '',
    fbrefCompId: 8,
    fbrefSlug: 'Champions-League',
    sofascoreTournamentId: 7,
    transfermarktLeagueId: '',
  },
  {
    key: 'CHAMPIONSHIP',
    name: 'Championship',
    country: 'England',
    footballDataCode: 'ELC',
    legacyLeagueId: 40,
    understatSlug: '',
    fbrefCompId: 10,
    fbrefSlug: 'Championship',
    sofascoreTournamentId: 18,
    transfermarktLeagueId: 'GB2',
  },
  {
    key: 'EUROPA_LEAGUE',
    name: 'Europa League',
    country: 'Europe',
    footballDataCode: 'EL',
    legacyLeagueId: 3,
    understatSlug: '',
    fbrefCompId: 19,
    fbrefSlug: 'Europa-League',
    sofascoreTournamentId: 679,
    transfermarktLeagueId: '',
  },
  {
    key: 'MLS',
    name: 'MLS',
    country: 'USA',
    footballDataCode: 'MLS',
    legacyLeagueId: 253,
    understatSlug: '',
    fbrefCompId: 22,
    fbrefSlug: 'Major-League-Soccer',
    sofascoreTournamentId: 242,
    transfermarktLeagueId: 'MLS1',
  },
  {
    key: 'SUPER_LIG',
    name: 'Süper Lig',
    country: 'Turkey',
    footballDataCode: 'SL',
    legacyLeagueId: 203,
    understatSlug: '',
    fbrefCompId: 26,
    fbrefSlug: 'Super-Lig',
    sofascoreTournamentId: 52,
    transfermarktLeagueId: 'TR1',
  },
  {
    key: 'BRASILEIRAO',
    name: 'Brasileirão Série A',
    country: 'Brazil',
    footballDataCode: 'BSA',
    legacyLeagueId: 71,
    understatSlug: '',
    fbrefCompId: 24,
    fbrefSlug: 'Serie-A',
    sofascoreTournamentId: 325,
    transfermarktLeagueId: 'BRA1',
  },
  {
    key: 'BELGIAN_PRO',
    name: 'Belgian Pro League',
    country: 'Belgium',
    footballDataCode: 'BJL',
    legacyLeagueId: 144,
    understatSlug: '',
    fbrefCompId: 37,
    fbrefSlug: 'Belgian-Pro-League',
    sofascoreTournamentId: 38,
    transfermarktLeagueId: 'BE1',
  },
  {
    key: 'SCOTTISH_PREM',
    name: 'Scottish Premiership',
    country: 'Scotland',
    footballDataCode: 'SPL',
    legacyLeagueId: 179,
    understatSlug: '',
    fbrefCompId: 40,
    fbrefSlug: 'Scottish-Premiership',
    sofascoreTournamentId: 36,
    transfermarktLeagueId: 'SC1',
  },
  {
    key: 'LIGA_MX',
    name: 'Liga MX',
    country: 'Mexico',
    footballDataCode: 'MX',
    legacyLeagueId: 262,
    understatSlug: '',
    fbrefCompId: 31,
    fbrefSlug: 'Liga-MX',
    sofascoreTournamentId: 11621,
    transfermarktLeagueId: 'MEX1',
  },
  {
    key: 'AUSTRIAN_BUNDESLIGA',
    name: 'Austrian Bundesliga',
    country: 'Austria',
    footballDataCode: 'ABL',
    legacyLeagueId: 218,
    understatSlug: '',
    fbrefCompId: 56,
    fbrefSlug: 'Austrian-Bundesliga',
    transfermarktLeagueId: 'A1',
  },
  {
    key: 'DANISH_SUPERLIGA',
    name: 'Danish Superliga',
    country: 'Denmark',
    footballDataCode: 'DSU',
    legacyLeagueId: 119,
    understatSlug: '',
    fbrefCompId: 50,
    fbrefSlug: 'Danish-Superliga',
    transfermarktLeagueId: 'DK1',
  },
];

export const ALL_INGESTION_LEAGUES: LeagueDefinition[] = [...TOP_5_LEAGUES, ...EXTRA_LEAGUES];

export const FBREF_LEAGUES = ALL_INGESTION_LEAGUES.filter((l) => l.fbrefCompId > 0);
export const UNDERSTAT_LEAGUES = ALL_INGESTION_LEAGUES.filter((l) => l.understatSlug);
export const SOFASCORE_LEAGUES = ALL_INGESTION_LEAGUES.filter((l) => l.sofascoreTournamentId);
export const TRANSFERMARKT_LEAGUES = ALL_INGESTION_LEAGUES.filter((l) => l.transfermarktLeagueId);

export type TopLeagueDefinition = LeagueDefinition;

export function fbrefSeasonLabel(seasonStartYear: number): string {
  return `${seasonStartYear}-${seasonStartYear + 1}`;
}

export function findLeagueBySlug(slug: string): LeagueDefinition | undefined {
  const normalized = slug.trim();
  return ALL_INGESTION_LEAGUES.find(
    (l) =>
      l.understatSlug === normalized ||
      l.fbrefSlug === normalized ||
      l.key.toLowerCase() === normalized.toLowerCase() ||
      l.footballDataCode.toLowerCase() === normalized.toLowerCase(),
  );
}

export function currentFootballSeasonStartYear(date = new Date()): number {
  const y = date.getFullYear();
  // European season starts in August; before August use the previous season's start year.
  return date.getMonth() < 7 ? y - 1 : y;
}
