"""Per-player profiles from StatsBomb Open Data events.

Usage: python player_profiles.py <frontend public/data/statsbomb dir> <events cache dir>

Reads players-<set>.json (written by build.py) to decide which players qualify,
then writes players/<set>/<player_id>.json with a match log, a touch heatmap,
a pass map and shot list, plus players/index.json for search.
"""
import json, os, sys
from collections import defaultdict

OUT, CACHE = sys.argv[1], sys.argv[2]

def aggregate_sets():
    """Same catalogue as build.py. Only seasons with aggregate:true have event caches."""
    with open(os.path.join(os.path.dirname(__file__), "competitions.json"), encoding="utf-8") as fh:
        catalog = json.load(fh)
    return {
        c["key"]: f"matches_{c['competition_id']}_{c['season_id']}.json"
        for c in catalog["competitions"] if c.get("aggregate")
    }

SETS = aggregate_sets()
GX, GY = 12, 8          # heatmap grid over the 120x80 StatsBomb pitch
MAX_PASSES = 400        # pass-map cap per player (most recent kept)
TOUCH = {"Pass", "Carry", "Ball Receipt*", "Shot", "Dribble", "Duel", "Interception", "Ball Recovery", "Clearance", "Block", "Pressure", "Miscontrol", "Dispossessed", "Foul Won"}

def load(name):
    with open(os.path.join(CACHE, name)) as f: return json.load(f)

def r(v, n=2): return round(v, n)

def build(set_key, matches_file):
    agg = json.load(open(os.path.join(OUT, f"players-{set_key}.json")))
    keep = {p["id"]: p for p in agg["players"]}
    prof = {pid: {"log": [], "heat": [[0] * GY for _ in range(GX)], "passes": [], "shots": [], "pressure_heat": [[0] * GY for _ in range(GX)]} for pid in keep}
    matches = sorted(load(matches_file), key=lambda m: (m["match_date"], m["match_id"]))
    for m in matches:
        ev = [e for e in load(f"events_{m['match_id']}.json") if e.get("period", 1) < 5]
        home, away = m["home_team"]["home_team_name"], m["away_team"]["away_team_name"]
        end_min = max((e.get("minute", 0) for e in ev), default=90)
        on, off, team_of = {}, {}, {}
        st = defaultdict(lambda: defaultdict(float))
        for e in ev:
            typ = e["type"]["name"]; team = e.get("team", {}).get("name"); p = e.get("player")
            if typ == "Starting XI":
                for l in e["tactics"]["lineup"]:
                    on[l["player"]["id"]] = 0; team_of[l["player"]["id"]] = team
                continue
            if typ == "Substitution" and p:
                off[p["id"]] = e["minute"]; rid = e["substitution"]["replacement"]["id"]; on[rid] = e["minute"]; team_of[rid] = team
                continue
            card = (e.get("bad_behaviour", {}) or {}).get("card") or (e.get("foul_committed", {}) or {}).get("card")
            if card and p and card["name"] in ("Red Card", "Second Yellow"): off[p["id"]] = e["minute"]
            if not p or p["id"] not in prof: continue
            pid = p["id"]; P = prof[pid]; S = st[pid]; loc = e.get("location")
            if loc and typ in TOUCH:
                gx = min(GX - 1, max(0, int(loc[0] / 120 * GX))); gy = min(GY - 1, max(0, int(loc[1] / 80 * GY)))
                if typ == "Pressure": P["pressure_heat"][gx][gy] += 1
                else: P["heat"][gx][gy] += 1
            if typ == "Pass":
                pa = e["pass"]; ok = "outcome" not in pa
                S["passes"] += 1; S["passes_ok"] += ok
                if pa.get("shot_assist") or pa.get("goal_assist"): S["key_passes"] += 1
                if pa.get("goal_assist"): S["assists"] += 1
                ex, ey = pa["end_location"][:2]
                prog = ok and ex - loc[0] >= 10 and ex > 60 and pa.get("type", {}).get("name") not in ("Corner", "Free Kick", "Throw-in", "Goal Kick", "Kick Off")
                S["prog_passes"] += prog
                P["passes"].append([r(loc[0], 1), r(loc[1], 1), r(ex, 1), r(ey, 1), 1 if ok else 0, 1 if prog else 0, 1 if (pa.get("shot_assist") or pa.get("goal_assist")) else 0])
            elif typ == "Shot":
                sh = e["shot"]; xg = sh.get("statsbomb_xg", 0) or 0; goal = sh["outcome"]["name"] == "Goal"
                pen = sh.get("type", {}).get("name") == "Penalty"
                S["shots"] += 1; S["xg"] += xg; S["goals"] += goal; S["npxg"] += 0 if pen else xg
                P["shots"].append({"x": r(loc[0], 1), "y": r(loc[1], 1), "xg": r(xg, 3), "outcome": sh["outcome"]["name"], "pen": pen, "min": e["minute"], "match": m["match_id"]})
            elif typ == "Pressure": S["pressures"] += 1
            elif typ in ("Interception",): S["interceptions"] += 1
            elif typ == "Ball Recovery": S["recoveries"] += 1
            elif typ == "Dribble" and e.get("dribble", {}).get("outcome", {}).get("name") == "Complete": S["dribbles"] += 1
            elif typ == "Duel" and e.get("duel", {}).get("type", {}).get("name") == "Tackle" and e.get("duel", {}).get("outcome", {}).get("name") in ("Won", "Success", "Success In Play", "Success Out"): S["tackles_won"] += 1
        for pid in on:
            if pid not in prof: continue
            mins = max(0, (off.get(pid, end_min)) - on[pid])
            team = team_of.get(pid); opp = away if team == home else home
            S = st[pid]
            gf, ga = (m["home_score"], m["away_score"]) if team == home else (m["away_score"], m["home_score"])
            prof[pid]["log"].append({"match": m["match_id"], "date": m["match_date"], "opp": opp, "home": team == home, "score": [gf, ga],
                "start": on[pid] == 0, "min": mins, **{k: (r(v) if isinstance(v, float) and k in ("xg", "npxg") else int(v)) for k, v in S.items()}})
    os.makedirs(os.path.join(OUT, "players", set_key), exist_ok=True)
    idx = []
    for pid, P in prof.items():
        base = keep[pid]
        P["passes"] = P["passes"][-MAX_PASSES:]
        out = {"id": pid, "set": set_key, "label": agg["label"], "name": base["name"], "team": base["team"], "position": base["position"], "group": base["group"],
               "minutes": base["minutes"], "apps": base["apps"], "totals": base["totals"], "per90": base["per90"], "pct": base["pct"],
               "season": {k: r(sum(g.get(k, 0) for g in P["log"]), 2) for k in ("passes", "passes_ok", "shots", "xg", "npxg", "goals", "assists", "key_passes", "pressures", "prog_passes", "interceptions", "recoveries", "dribbles", "tackles_won")},
               "grid": [GX, GY], **P}
        with open(os.path.join(OUT, "players", set_key, f"{pid}.json"), "w") as f: json.dump(out, f, separators=(",", ":"))
        idx.append({"id": pid, "set": set_key, "name": base["name"], "team": base["team"], "position": base["position"], "group": base["group"], "minutes": base["minutes"]})
    return idx

if __name__ == "__main__":
    index = []
    for k, mf in SETS.items(): index += build(k, mf)
    with open(os.path.join(OUT, "players", "index.json"), "w") as f: json.dump({"source": "StatsBomb Open Data", "players": index}, f, separators=(",", ":"))
    print(len(index), "players")
