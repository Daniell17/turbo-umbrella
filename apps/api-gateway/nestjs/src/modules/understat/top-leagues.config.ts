/**
 * Top 5 European leagues — Understat slugs + Football-Data codes for cross-reference.
 */
export type TopLeagueDefinition = {
  key: string;
  name: string;
  country: string;
  footballDataCode: string;
  legacyLeagueId: number;
  understatSlug: string;
};

export const TOP_5_LEAGUES: TopLeagueDefinition[] = [
  {
    key: 'EPL',
    name: 'Premier League',
    country: 'England',
    footballDataCode: 'PL',
    legacyLeagueId: 39,
    understatSlug: 'EPL',
  },
  {
    key: 'LA_LIGA',
    name: 'La Liga',
    country: 'Spain',
    footballDataCode: 'PD',
    legacyLeagueId: 140,
    understatSlug: 'La_liga',
  },
  {
    key: 'BUNDESLIGA',
    name: 'Bundesliga',
    country: 'Germany',
    footballDataCode: 'BL1',
    legacyLeagueId: 78,
    understatSlug: 'Bundesliga',
  },
  {
    key: 'SERIE_A',
    name: 'Serie A',
    country: 'Italy',
    footballDataCode: 'SA',
    legacyLeagueId: 135,
    understatSlug: 'Serie_A',
  },
  {
    key: 'LIGUE_1',
    name: 'Ligue 1',
    country: 'France',
    footballDataCode: 'FL1',
    legacyLeagueId: 61,
    understatSlug: 'Ligue_1',
  },
];

export function findLeagueBySlug(slug: string): TopLeagueDefinition | undefined {
  const normalized = slug.trim();
  return TOP_5_LEAGUES.find(
    (l) =>
      l.understatSlug === normalized ||
      l.key.toLowerCase() === normalized.toLowerCase() ||
      l.footballDataCode.toLowerCase() === normalized.toLowerCase(),
  );
}

export function currentFootballSeasonStartYear(date = new Date()): number {
  const y = date.getFullYear();
  return date.getMonth() < 6 ? y - 1 : y;
}
