/**
 * Fallback figures copied from the public JSON the frontend already ships:
 * public/data/models/index.json, backtest-statsbomb.json, backtest-multiseason.json,
 * and public/data/statsbomb/competitions.json (80 competitions, 3 aggregate).
 * The service prefers those files when PITCHSIDE_PUBLIC_DATA or the sibling repo is present.
 */
export const GROUNDING_SNAPSHOT = {
  backtest_source: 'football-data.co.uk results and average market odds',
  backtest_generated: '2026-11-04',
  leagues: [
    {
      code: 'E0',
      name: 'Premier League',
      data_through: '2026-11-02',
      model: { n: 372, log_loss: 1.0342, brier: 0.6211, rps: 0.2102, accuracy: 0.4892 },
      base: { n: 372, log_loss: 1.0874, brier: 0.6586, rps: 0.2287, accuracy: 0.4167 },
      market: { n: 372, log_loss: 1.0198, brier: 0.6133, rps: 0.206, accuracy: 0.4919 },
    },
    {
      code: 'SP1',
      name: 'La Liga',
      data_through: '2026-11-02',
      model: { n: 372, log_loss: 0.9831, brier: 0.5838, rps: 0.2023, accuracy: 0.5323 },
      base: { n: 372, log_loss: 1.0509, brier: 0.6332, rps: 0.2242, accuracy: 0.4892 },
      market: { n: 372, log_loss: 0.966, brier: 0.5725, rps: 0.1965, accuracy: 0.543 },
    },
    {
      code: 'D1',
      name: 'Bundesliga',
      data_through: '2026-11-01',
      model: { n: 300, log_loss: 0.9878, brier: 0.5842, rps: 0.2007, accuracy: 0.5233 },
      base: { n: 300, log_loss: 1.0761, brier: 0.6521, rps: 0.2339, accuracy: 0.44 },
      market: { n: 300, log_loss: 0.9508, brier: 0.561, rps: 0.1901, accuracy: 0.5533 },
    },
    {
      code: 'I1',
      name: 'Serie A',
      data_through: '2026-11-02',
      model: { n: 372, log_loss: 0.9912, brier: 0.5911, rps: 0.2, accuracy: 0.5188 },
      base: { n: 372, log_loss: 1.0871, brier: 0.6591, rps: 0.2329, accuracy: 0.3925 },
      market: { n: 372, log_loss: 0.9758, brier: 0.5808, rps: 0.195, accuracy: 0.543 },
    },
    {
      code: 'F1',
      name: 'Ligue 1',
      data_through: '2026-11-02',
      model: { n: 298, log_loss: 1.016, brier: 0.6098, rps: 0.2109, accuracy: 0.5034 },
      base: { n: 298, log_loss: 1.0738, brier: 0.648, rps: 0.2287, accuracy: 0.453 },
      market: { n: 298, log_loss: 0.9788, brier: 0.5844, rps: 0.2, accuracy: 0.5336 },
    },
  ],
  statsbomb_backtest: {
    test_set: 'StatsBomb Open Data · Premier League 2015/16',
    matches: 380,
    refit_days: 7,
    metrics: {
      current: { n: 380, log_loss: 1.0561, brier: 0.6334, rps: 0.2135, accuracy: 0.4605 },
    },
  },
  multiseason: {
    test_set: 'StatsBomb Open Data league seasons with at least 300 matches',
    matches: 1517,
    refit_days: 7,
    min_matches: 300,
    adopted: 'blend',
    wins_both: { decay_tuned: 0, elo: 3, blend: 4, blend_50: 4 },
  },
  catalogue: {
    source: 'StatsBomb Open Data',
    total: 80,
    aggregate: [
      { key: 'wc-2022', label: 'FIFA World Cup 2022' },
      { key: 'pl-2015-16', label: 'Premier League 2015/16' },
      { key: 'euro-2024', label: 'UEFA Euro 2024' },
    ],
  },
};
