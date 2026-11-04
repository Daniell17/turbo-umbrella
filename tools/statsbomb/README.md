# StatsBomb Open Data builder (Phase 2)

`python3 build.py OUT_DIR [CACHE_DIR]` downloads StatsBomb Open Data events
(PL 2015/16, World Cup 2022, Euro 2024) and writes precomputed static JSON:
team style metrics + percentiles + similar teams, player per-90 stats +
position-group percentiles, and per-match stats + shot maps.

Output is committed to the frontend at `public/data/statsbomb/` and served
statically, so it needs no database or serverless compute (free tier).
Data licence: StatsBomb Open Data — credit "Data: StatsBomb Open Data".
