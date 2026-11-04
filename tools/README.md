
## Match model (Dixon–Coles)

`python3 tools/models/dixon_coles.py OUT_DIR [CACHE]` fits a time-weighted Dixon–Coles model (xi=0.0019, 3 seasons) on free football-data.co.uk CSVs for EPL, La Liga, Bundesliga, Serie A and Ligue 1, runs a walk-forward backtest on 2025/26 against market odds and base rates, and writes `dc-{code}.json` + `index.json` for the frontend `public/data/models/`. Refresh is manual (no Actions cron: token lacks workflow scope).
