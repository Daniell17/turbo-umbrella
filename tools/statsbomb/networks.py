"""Passing networks and pressing maps from StatsBomb Open Data events.

Per match and team: average positions of the starting XI (mean location of each player's
passes and ball receipts) and edge weights (completed passes between two players), both
counted until the team's first substitution, red card or half-time-reset so the shape is one
consistent XI. Pressing: every Pressure event binned on a 12x8 grid (10x10 StatsBomb units),
plus counts by pitch third, average pressure height and counterpresses.
StatsBomb coordinates are already oriented so the acting team attacks left to right (120x80).

Per team and season: player positions and edges averaged over the matches the player started,
keeping the eleven players with the most network minutes; the pressing grid is per match.

Usage: python networks.py <events cache dir> <frontend public/data/statsbomb dir>
"""
import json, os, re, sys
from collections import defaultdict

EV, OUT = sys.argv[1], sys.argv[2]
GX, GY = 12, 8


def slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
NICK = {}


def load_nicknames(mid):
    f = os.path.join(EV, f"lineups_{mid}.json")
    if os.path.exists(f):
        for t in json.load(open(f)):
            for p in t["lineup"]:
                if p.get("player_nickname"): NICK[p["player_id"]] = p["player_nickname"]


def short(pid, name):
    n = NICK.get(pid)
    if n: return n.split()[-1] if len(n) > 14 else n
    p = name.split(); return p[-1] if len(p) > 1 else name


def team_match(ev, team):
    xi = next(e for e in ev if e["type"]["name"] == "Starting XI" and e["team"]["name"] == team)
    players = {p["player"]["id"]: {"id": p["player"]["id"], "name": p["player"]["name"], "pos": p["position"]["name"], "jersey": p["jersey_number"]} for p in xi["tactics"]["lineup"]}
    # Minute sentinel meaning "no substitution yet", not a player cap. The first sub, red card
    # or this ceiling (extra time) ends the stable starting XI used for the network.
    cut = 200
    for e in ev:
        if e["team"]["name"] == team and (e["type"]["name"] == "Substitution" or "Red Card" in json.dumps(e.get("foul_committed", {}) | e.get("bad_behaviour", {}))):
            cut = min(cut, e["minute"] + e["second"] / 60)
    loc = defaultdict(list); edges = defaultdict(int); passes = 0
    grid = [[0] * GY for _ in range(GX)]; thirds = [0, 0, 0]; px = []; counter = 0
    for e in ev:
        if e["team"]["name"] != team: continue
        t = e["type"]["name"]; tm = e["minute"] + e["second"] / 60
        if t == "Pressure" and "location" in e:
            x, y = e["location"]; grid[min(int(x // 10), GX - 1)][min(int(y // 10), GY - 1)] += 1
            thirds[min(int(x // 40), 2)] += 1; px.append(x); counter += bool(e.get("counterpress"))
        if tm >= cut or e.get("period", 1) > 2: continue
        if t == "Pass" and "location" in e:
            pid = e["player"]["id"]
            if pid in players: loc[pid].append(e["location"])
            rec = e["pass"].get("recipient", {}).get("id")
            if "outcome" not in e["pass"] and rec in players and pid in players:
                passes += 1; edges[(pid, rec)] += 1; loc[rec].append(e["pass"]["end_location"][:2])
    nodes = []
    for pid, p in players.items():
        L = loc.get(pid) or []
        if not L: continue
        nodes.append({**p, "short": short(pid, p["name"]), "x": round(sum(a[0] for a in L) / len(L), 1), "y": round(sum(a[1] for a in L) / len(L), 1), "touches": len(L)})
    E = [{"from": a, "to": b, "n": n} for (a, b), n in sorted(edges.items(), key=lambda kv: -kv[1])]
    return {
        "network": {"minutes": round(min(cut, 90), 1), "passes": passes, "nodes": nodes, "edges": E},
        "pressing": {"total": len(px), "grid": grid, "thirds": thirds, "avg_height": round(sum(px) / len(px), 1) if px else None, "counterpress": counter},
    }


def main():
    idx = json.load(open(os.path.join(OUT, "index.json")))
    os.makedirs(os.path.join(OUT, "networks"), exist_ok=True)
    team_index = []
    for s in idx["sets"]:
        acc = defaultdict(lambda: {"matches": 0, "players": defaultdict(lambda: {"n": 0, "x": 0, "y": 0, "min": 0, "touches": 0}), "edges": defaultdict(int), "grid": [[0] * GY for _ in range(GX)], "thirds": [0, 0, 0], "press": 0, "height": 0.0, "counter": 0, "net_matches": 0})
        for m in s["matches"]:
            ev = json.load(open(os.path.join(EV, f"events_{m['id']}.json"))); load_nicknames(m["id"])
            md = json.load(open(os.path.join(OUT, "matches", f"{m['id']}.json")))
            out = {"id": m["id"], "home": md["home"], "away": md["away"], "teams": {}}
            for team in (md["home"], md["away"]):
                r = team_match(ev, team); out["teams"][team] = r
                a = acc[team]; a["matches"] += 1; a["net_matches"] += 1
                for n in r["network"]["nodes"]:
                    p = a["players"][n["id"]]; p.update(name=n["name"], short=n["short"], pos=n["pos"])
                    p["n"] += 1; p["x"] += n["x"]; p["y"] += n["y"]; p["min"] += r["network"]["minutes"]; p["touches"] += n["touches"]
                for e in r["network"]["edges"]: a["edges"][(e["from"], e["to"])] += e["n"]
                for i in range(GX):
                    for j in range(GY): a["grid"][i][j] += r["pressing"]["grid"][i][j]
                for k in range(3): a["thirds"][k] += r["pressing"]["thirds"][k]
                a["press"] += r["pressing"]["total"]; a["counter"] += r["pressing"]["counterpress"]
                a["height"] += (r["pressing"]["avg_height"] or 0) * r["pressing"]["total"]
            json.dump(out, open(os.path.join(OUT, "networks", f"{m['id']}.json"), "w"), separators=(",", ":"))
        for team, a in acc.items():
            top = sorted(a["players"].items(), key=lambda kv: -kv[1]["min"])[:11]
            keep = {pid for pid, _ in top}
            nodes = [{"id": pid, "name": p["name"], "short": p["short"], "pos": p["pos"], "starts": p["n"], "x": round(p["x"] / p["n"], 1), "y": round(p["y"] / p["n"], 1), "touches": round(p["touches"] / p["n"], 1)} for pid, p in top]
            mins = {pid: a["players"][pid]["n"] for pid in keep}
            edges = [{"from": x, "to": y, "n": round(n / min(mins[x], mins[y]), 2)} for (x, y), n in a["edges"].items() if x in keep and y in keep]
            edges.sort(key=lambda e: -e["n"])
            M = a["matches"]
            doc = {"set": s["key"], "label": s["label"], "team": team, "matches": M,
                   "network": {"nodes": nodes, "edges": edges, "note": "Per-match average over matches both players started, until the first substitution."},
                   "pressing": {"per_match": round(a["press"] / M, 1), "grid": [[round(v / M, 2) for v in col] for col in a["grid"]], "thirds": [round(v / M, 1) for v in a["thirds"]],
                                "avg_height": round(a["height"] / a["press"], 1) if a["press"] else None, "counterpress_per_match": round(a["counter"] / M, 1)}}
            fn = f"team-{s['key']}-{slug(team)}.json"
            json.dump(doc, open(os.path.join(OUT, "networks", fn), "w"), separators=(",", ":"))
            team_index.append({"set": s["key"], "label": s["label"], "team": team, "slug": slug(team), "matches": M, "press_per_match": doc["pressing"]["per_match"], "avg_height": doc["pressing"]["avg_height"]})
        print(s["key"], len(acc), "teams", flush=True)
    json.dump({"grid": [GX, GY], "teams": team_index}, open(os.path.join(OUT, "networks", "teams.json"), "w"), separators=(",", ":"))


if __name__ == "__main__":
    main()
