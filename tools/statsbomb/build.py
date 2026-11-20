#!/usr/bin/env python3
"""Build compact JSON aggregates from StatsBomb Open Data.

Reads tools/statsbomb/competitions.json (the StatsBomb open-data catalogue).
By default only rows with aggregate:true are downloaded — the seasons whose
JSON is already served by the frontend. Pass --all to build every competition
in the catalogue (large download).

Computes team style profiles, player per-90 stats with position-group
percentiles, and per-match shot maps. Penalty shoot-out kicks are stored
separately and are not counted in open-play xG.

Output is static JSON served by the frontend. Data: StatsBomb Open Data.
Credit "Data: StatsBomb Open Data" and link the licence in competitions.json.

Usage: python3 build.py OUT_DIR [CACHE_DIR] [--all]
"""
import json, math, os, sys, urllib.request, concurrent.futures as cf
from collections import defaultdict, Counter

RAW = "https://raw.githubusercontent.com/statsbomb/open-data/master/data"
_ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
if not _ARGS:
    raise SystemExit("Usage: python3 build.py OUT_DIR [CACHE_DIR] [--all]")
OUT = _ARGS[0]
CACHE = _ARGS[1] if len(_ARGS) > 1 else "/tmp/sb-cache"
os.makedirs(CACHE, exist_ok=True)

def get(path):
    f = os.path.join(CACHE, path.replace("/", "_"))
    if not os.path.exists(f):
        with urllib.request.urlopen(f"{RAW}/{path}", timeout=120) as r, open(f + ".tmp", "wb") as o:
            o.write(r.read())
        os.replace(f + ".tmp", f)
    with open(f) as fh:
        return json.load(fh)

def group_of(pos):
    if not pos: return None
    if pos == "Goalkeeper": return "GK"
    if "Back" in pos: return "DF"
    if "Forward" in pos or "Striker" in pos or "Wing" in pos and "Back" not in pos: return "FW"
    return "MF"

def pctile(values, v):
    if not values: return None
    below = sum(1 for x in values if x < v); eq = sum(1 for x in values if x == v)
    return round(100 * (below + 0.5 * eq) / len(values))

STYLE_KEYS = ["possession", "ppda", "field_tilt", "directness", "width", "press_height", "set_piece_share", "xg_for", "xg_against"]
# For similarity, lower PPDA = more intense press; invert so "higher = more" everywhere.
def cosine(a, b):
    num = sum(x*y for x, y in zip(a, b)); da = math.sqrt(sum(x*x for x in a)); db = math.sqrt(sum(y*y for y in b))
    return num / (da * db) if da and db else 0

def catalog_sets():
    """Competitions to build. aggregate:true unless --all is passed."""
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "competitions.json"), encoding="utf-8") as fh:
        catalog = json.load(fh)
    rows = catalog["competitions"]
    chosen = rows if "--all" in sys.argv else [c for c in rows if c.get("aggregate")]
    if not chosen:
        raise SystemExit("No competitions selected. Mark aggregate:true in competitions.json or pass --all.")
    return chosen

def shootout_kicks(raw):
    kicks = []
    for e in raw:
        if e.get("period", 1) < 5 or e.get("type", {}).get("name") != "Shot":
            continue
        sh = e.get("shot") or {}
        p = e.get("player")
        kicks.append({
            "team": (e.get("team") or {}).get("name"),
            "player": p.get("name") if p else None,
            "outcome": (sh.get("outcome") or {}).get("name"),
        })
    return kicks

def process_match(m):
    # Drop penalty shoot-outs (period 5) from open-play totals. They are kept on match["shootout"].
    raw = get(f"events/{m['match_id']}.json")
    ev = [e for e in raw if e.get("period", 1) < 5]
    shootout = shootout_kicks(raw)
    home, away = m["home_team"]["home_team_name"], m["away_team"]["away_team_name"]
    teams = [home, away]
    T = {t: defaultdict(float) for t in teams}
    shots, players = [], {}
    end_min = max((e.get("minute", 0) for e in ev), default=90)
    passes_by_id = {}
    on, off = {}, {}
    for e in ev:
        typ = e["type"]["name"]; team = e.get("team", {}).get("name")
        if team not in T: continue
        opp = away if team == home else home
        p = e.get("player"); loc = e.get("location")
        if typ == "Starting XI":
            for l in e["tactics"]["lineup"]:
                pid = l["player"]["id"]; on[pid] = 0
                players[pid] = {"id": pid, "name": l["player"]["name"], "team": team, "pos": l["position"]["name"], "s": Counter()}
            continue
        if typ == "Substitution" and p:
            off[p["id"]] = e["minute"]
            r = e["substitution"]["replacement"]; on[r["id"]] = e["minute"]
            players.setdefault(r["id"], {"id": r["id"], "name": r["name"], "team": team, "pos": e.get("position", {}).get("name"), "s": Counter()})
            continue
        if typ in ("Bad Behaviour", "Foul Committed") and (e.get("bad_behaviour", {}).get("card") or e.get("foul_committed", {}).get("card")) and p:
            card = (e.get("bad_behaviour", {}).get("card") or e.get("foul_committed", {}).get("card"))["name"]
            if card in ("Red Card", "Second Yellow"): off[p["id"]] = e["minute"]
        P = players.get(p["id"]) if p else None
        S = P["s"] if P else Counter()
        if P and e.get("position") and not P.get("pos"): P["pos"] = e["position"]["name"]
        t = T[team]
        if typ == "Pass":
            pa = e["pass"]; ok = "outcome" not in pa
            set_piece = pa.get("type", {}).get("name") in ("Corner", "Free Kick", "Throw-in", "Goal Kick", "Kick Off")
            t["passes"] += 1; t["passes_ok"] += ok
            x, y = loc; ex, ey = pa["end_location"]
            if x < 72: t["passes_own60"] += 1
            if x >= 80: t["passes_final_third"] += 1
            if not set_piece:
                t["open_passes"] += 1
                dx, dy = ex - x, ey - y
                if dx >= 10 and dx > abs(dy): t["vertical"] += 1
                if x >= 60: t["width_sum"] += abs(y - 40); t["width_n"] += 1
            S["passes"] += 1; S["passes_ok"] += ok
            if ok and ex - x >= 10 and ex > 60 and not set_piece: S["prog_passes"] += 1
            if pa.get("shot_assist") or pa.get("goal_assist"): S["key_passes"] += 1
            if pa.get("goal_assist"): S["assists"] += 1
            passes_by_id[e["id"]] = p["id"] if p else None
        elif typ == "Carry" and loc:
            ex = e["carry"]["end_location"][0]
            if ex - loc[0] >= 10 and ex > 60: S["prog_carries"] += 1
        elif typ == "Shot":
            sh = e["shot"]; xg = sh.get("statsbomb_xg", 0) or 0
            pen = sh.get("type", {}).get("name") == "Penalty"
            goal = sh["outcome"]["name"] == "Goal"
            t["shots"] += 1; t["xg"] += xg; t["goals"] += goal
            if e.get("play_pattern", {}).get("name") in ("From Corner", "From Free Kick") or sh.get("type", {}).get("name") in ("Free Kick", "Corner"):
                t["set_piece_shots"] += 1
            S["shots"] += 1; S["goals"] += goal; S["npxg"] += 0 if pen else xg; S["xg"] += xg
            if pen: S["pen_goals"] += goal
            kp = sh.get("key_pass_id")
            if kp: shots.append(("xa", kp, xg))
            shots.append(("shot", {"team": team, "player": p["name"] if p else None, "min": e["minute"], "x": round(loc[0], 1), "y": round(loc[1], 1), "xg": round(xg, 3), "outcome": sh["outcome"]["name"], "body": sh.get("body_part", {}).get("name"), "pen": pen}))
        elif typ == "Pressure":
            t["pressures"] += 1; t["press_x_sum"] += loc[0] if loc else 0; S["pressures"] += 1
        elif typ == "Duel" and e.get("duel", {}).get("type", {}).get("name") == "Tackle":
            if loc and loc[0] > 48: t["def_actions_high"] += 1
            if e["duel"].get("outcome", {}).get("name") in ("Won", "Success", "Success In Play", "Success Out"): S["tackles_won"] += 1
        elif typ == "Interception":
            if loc and loc[0] > 48: t["def_actions_high"] += 1
            S["interceptions"] += 1
        elif typ == "Foul Committed":
            if loc and loc[0] > 48: t["def_actions_high"] += 1
        elif typ == "Dribble" and e["dribble"].get("outcome", {}).get("name") == "Complete":
            S["dribbles"] += 1
        elif typ == "Ball Recovery":
            S["recoveries"] += 1
    xa_by_player = Counter()
    out_shots = []
    for kind, a, *rest in shots:
        if kind == "xa":
            pid = passes_by_id.get(a)
            if pid: xa_by_player[pid] += rest[0]
        else: out_shots.append(a)
    for pid, v in xa_by_player.items():
        if pid in players: players[pid]["s"]["xa"] += v
    for pid, P in players.items():
        if pid in on:
            P["minutes"] = max(0, off.get(pid, end_min) - on[pid])
    # team-level match summary
    summary = {}
    for t in teams:
        o = away if t == home else home
        a, b = T[t], T[o]
        tot = a["passes"] + b["passes"]
        summary[t] = {
            "possession": a["passes"] / tot if tot else 0.5,
            "ppda": b["passes_own60"] / a["def_actions_high"] if a["def_actions_high"] else b["passes_own60"],
            "field_tilt": a["passes_final_third"] / (a["passes_final_third"] + b["passes_final_third"]) if (a["passes_final_third"] + b["passes_final_third"]) else 0.5,
            "directness": a["vertical"] / a["open_passes"] if a["open_passes"] else 0,
            "width": a["width_sum"] / a["width_n"] if a["width_n"] else 0,
            "press_height": a["press_x_sum"] / a["pressures"] if a["pressures"] else 0,
            "set_piece_share": a["set_piece_shots"] / a["shots"] if a["shots"] else 0,
            "xg_for": a["xg"], "xg_against": b["xg"],
            "shots": a["shots"], "goals": a["goals"], "passes": a["passes"],
            "pass_pct": a["passes_ok"] / a["passes"] if a["passes"] else 0, "pressures": a["pressures"],
        }
    match = {
        "id": m["match_id"], "date": m["match_date"], "home": home, "away": away,
        "score": [m["home_score"], m["away_score"]], "stage": m.get("competition_stage", {}).get("name"),
        "stats": {t: {k: round(v, 3) for k, v in summary[t].items()} for t in teams}, "shots": out_shots,
        "shootout": shootout,
    }
    return match, summary, players

PLAYER_KEYS = ["goals", "npxg", "shots", "xa", "assists", "key_passes", "passes_ok", "prog_passes", "prog_carries", "dribbles", "tackles_won", "interceptions", "pressures", "recoveries"]

def build_set(cfg):
    matches = get(f"matches/{cfg['competition_id']}/{cfg['season_id']}.json")
    with cf.ThreadPoolExecutor(16) as ex:
        list(ex.map(lambda m: get(f"events/{m['match_id']}.json"), matches))
    team_rows = defaultdict(list); pl = {}; match_out = []
    for m in matches:
        mo, summ, players = process_match(m)
        match_out.append(mo)
        for t, s in summ.items(): team_rows[t].append(s)
        for pid, P in players.items():
            if "minutes" not in P: continue
            agg = pl.setdefault(pid, {"id": pid, "name": P["name"], "team": P["team"], "minutes": 0, "pos": Counter(), "s": Counter(), "apps": 0})
            agg["minutes"] += P["minutes"]; agg["apps"] += 1; agg["s"].update(P["s"]); agg["team"] = P["team"]
            if P.get("pos"): agg["pos"][P["pos"]] += P["minutes"] or 1
    # teams
    teams = []
    for t, rows in team_rows.items():
        avg = {k: sum(r[k] for r in rows) / len(rows) for k in rows[0]}
        teams.append({"team": t, "matches": len(rows), **{k: round(v, 3) for k, v in avg.items()}})
    for k in STYLE_KEYS:
        vals = [x[k] for x in teams]
        for x in teams:
            p = pctile(vals, x[k])
            x.setdefault("pct", {})[k] = 100 - p if k in ("ppda", "xg_against") else p
    for x in teams:
        x["vec"] = [x["pct"][k] - 50 for k in STYLE_KEYS[:7]]
    for x in teams:
        sims = sorted(((cosine(x["vec"], y["vec"]), y["team"]) for y in teams if y is not x), reverse=True)[:5]
        x["similar"] = [{"team": n, "score": round(s, 3)} for s, n in sims]
    for x in teams:
        del x["vec"]
    teams.sort(key=lambda x: x["team"])
    # players
    players = []
    for P in pl.values():
        if P["minutes"] < cfg["min_minutes"]: continue
        pos = P["pos"].most_common(1)[0][0] if P["pos"] else None
        per90 = {k: round(P["s"][k] * 90 / P["minutes"], 3) for k in PLAYER_KEYS}
        per90["pass_pct"] = round(P["s"]["passes_ok"] / P["s"]["passes"], 3) if P["s"]["passes"] else 0
        players.append({"id": P["id"], "name": P["name"], "team": P["team"], "position": pos, "group": group_of(pos),
                        "minutes": P["minutes"], "apps": P["apps"],
                        "totals": {k: round(P["s"][k], 2) for k in ("goals", "assists", "npxg", "xa", "shots")}, "per90": per90})
    for g in ("GK", "DF", "MF", "FW"):
        grp = [p for p in players if p["group"] == g]
        for k in PLAYER_KEYS + ["pass_pct"]:
            vals = [p["per90"][k] for p in grp]
            for p in grp: p.setdefault("pct", {})[k] = pctile(vals, p["per90"][k])
    players.sort(key=lambda p: -p["minutes"])
    match_out.sort(key=lambda m: m["date"])
    return teams, players, match_out

def main():
    os.makedirs(os.path.join(OUT, "matches"), exist_ok=True)
    index = {"source": "StatsBomb Open Data", "license": "https://github.com/statsbomb/open-data/blob/master/LICENSE.pdf", "style_keys": STYLE_KEYS, "player_keys": PLAYER_KEYS + ["pass_pct"], "sets": []}
    for cfg in catalog_sets():
        teams, players, matches = build_set(cfg)
        json.dump({"set": cfg["key"], "label": cfg["label"], "teams": teams}, open(os.path.join(OUT, f"teams-{cfg['key']}.json"), "w"), separators=(",", ":"))
        json.dump({"set": cfg["key"], "label": cfg["label"], "min_minutes": cfg["min_minutes"], "players": players}, open(os.path.join(OUT, f"players-{cfg['key']}.json"), "w"), separators=(",", ":"))
        for m in matches:
            json.dump({**m, "set": cfg["key"], "label": cfg["label"]}, open(os.path.join(OUT, "matches", f"{m['id']}.json"), "w"), separators=(",", ":"))
        index["sets"].append({**{k: cfg[k] for k in ("key", "competition_id", "season_id", "label", "min_minutes")},
                              "teams": len(teams), "players": len(players),
                              "matches": [{"id": m["id"], "date": m["date"], "home": m["home"], "away": m["away"], "score": m["score"], "stage": m["stage"], "has_shootout": bool(m.get("shootout"))} for m in matches]})
        print(cfg["key"], len(matches), "matches", len(teams), "teams", len(players), "players", flush=True)
    json.dump(index, open(os.path.join(OUT, "index.json"), "w"), separators=(",", ":"))

if __name__ == "__main__":
    main()
