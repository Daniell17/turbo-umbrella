# StatsBomb Open Data builder (Phase 2)

`competitions.json` is the loader index: every competition-season in the
[StatsBomb Open Data](https://github.com/statsbomb/open-data) release, with
`competition_id`, `season_id`, a stable `key`, and `aggregate`. Rows with
`aggregate: true` are the seasons whose JSON is already on the frontend
(Premier League 2015/16, World Cup 2022, Euro 2024). The other rows are
listed so the app can show the full catalogue and so a later build can
fill them in without hard-coding ids.

`python3 build.py OUT_DIR [CACHE_DIR]` builds the `aggregate: true` seasons.
`python3 build.py OUT_DIR [CACHE_DIR] --all` builds every competition in the
catalogue (a large download). There is no player-count cap in the builder.
The passing-network script uses a 200-minute sentinel only as "no
substitution yet", then cuts the XI at the first sub or red card.

Output is committed to the frontend at `public/data/statsbomb/` and served
statically, so it needs no database or serverless compute (free tier).

Attribution: these figures are derived from StatsBomb Open Data. Credit
"Data: StatsBomb Open Data" and link the
[licence](https://github.com/statsbomb/open-data/blob/master/LICENSE.pdf)
when you republish them. Pitchside does not claim the event data as its own.
