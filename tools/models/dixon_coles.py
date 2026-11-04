"""Dixon-Coles (1997) match model with time decay, plus a walk-forward public backtest.

Usage: python3 dixon_coles.py OUT_DIR [CACHE_DIR]
Data: football-data.co.uk results CSVs (free, no key). Writes static JSON per league:
team ratings, home advantage, rho, upcoming fixture probabilities, current table,
remaining fixtures (for the in-browser season simulator) and backtest metrics vs
the bookmaker market and a base-rate baseline.
"""
import csv, io, json, math, os, sys, urllib.request
from datetime import date, datetime, timedelta
import numpy as np
from scipy.optimize import minimize
from scipy.stats import poisson

LEAGUES = {"E0": "Premier League", "SP1": "La Liga", "D1": "Bundesliga", "I1": "Serie A", "F1": "Ligue 1"}
SEASONS = ["2425", "2526", "2627"]
CURRENT, BACKTEST = "2627", "2526"
XI = 0.0019  # per-day time decay (Dixon & Coles used ~0.0065/half-week)
MAXG = 10
BASE = "https://www.football-data.co.uk/"


def fetch(path, cache):
    fp = os.path.join(cache, path.replace("/", "_"))
    if not os.path.exists(fp):
        req = urllib.request.Request(BASE + path, headers={"User-Agent": "football-analysis-model/1.0"})
        with urllib.request.urlopen(req, timeout=60) as r:
            open(fp, "wb").write(r.read())
    return open(fp, encoding="utf-8-sig", errors="replace").read()


def pdate(s):
    for f in ("%d/%m/%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(s, f).date()
        except ValueError:
            pass
    return None


def load(league, cache):
    rows = []
    for s in SEASONS:
        for r in csv.DictReader(io.StringIO(fetch(f"mmz4281/{s}/{league}.csv", cache))):
            if not r.get("HomeTeam") or r.get("FTHG", "") == "":
                continue
            d = pdate(r["Date"])
            if not d:
                continue
            odds = None
            try:
                h, dr, a = (float(r[k]) for k in ("AvgH", "AvgD", "AvgA"))
                inv = [1 / h, 1 / dr, 1 / a]; t = sum(inv)
                odds = [x / t for x in inv]
            except (KeyError, ValueError, ZeroDivisionError):
                pass
            rows.append({"season": s, "date": d, "home": r["HomeTeam"], "away": r["AwayTeam"],
                         "hg": int(r["FTHG"]), "ag": int(r["FTAG"]), "market": odds})
    rows.sort(key=lambda r: r["date"])
    return rows


def tau(x, y, lh, la, rho):
    t = np.ones_like(lh)
    m00 = (x == 0) & (y == 0); m01 = (x == 0) & (y == 1); m10 = (x == 1) & (y == 0); m11 = (x == 1) & (y == 1)
    t[m00] = 1 - lh[m00] * la[m00] * rho
    t[m01] = 1 + lh[m01] * rho
    t[m10] = 1 + la[m10] * rho
    t[m11] = 1 - rho
    return t


def fit(matches, ref_date):
    teams = sorted({m["home"] for m in matches} | {m["away"] for m in matches})
    idx = {t: i for i, t in enumerate(teams)}; n = len(teams)
    hi = np.array([idx[m["home"]] for m in matches]); ai = np.array([idx[m["away"]] for m in matches])
    x = np.array([m["hg"] for m in matches]); y = np.array([m["ag"] for m in matches])
    w = np.exp(-XI * np.array([(ref_date - m["date"]).days for m in matches]))
    lgx = np.array([math.lgamma(v + 1) for v in x]); lgy = np.array([math.lgamma(v + 1) for v in y])

    def nll(p):
        att = p[:n] - p[:n].mean(); de = p[n:2 * n] - p[n:2 * n].mean(); home, rho = p[2 * n], p[2 * n + 1]
        lh = np.exp(att[hi] + de[ai] + home); la = np.exp(att[ai] + de[hi])
        t = np.clip(tau(x, y, lh, la, rho), 1e-10, None)
        ll = np.log(t) + x * np.log(lh) - lh - lgx + y * np.log(la) - la - lgy
        return -(w * ll).sum()

    p0 = np.concatenate([np.zeros(n), np.zeros(n), [0.25, -0.05]])
    bounds = [(None, None)] * (2 * n) + [(-1, 1), (-0.3, 0.3)]
    res = minimize(nll, p0, method="L-BFGS-B", bounds=bounds)
    p = res.x
    att = p[:n] - p[:n].mean(); de = p[n:2 * n] - p[n:2 * n].mean()
    return {"teams": teams, "attack": dict(zip(teams, att.round(4).tolist())), "defence": dict(zip(teams, de.round(4).tolist())),
            "home": round(float(p[2 * n]), 4), "rho": round(float(p[2 * n + 1]), 4)}


def score_matrix(model, home, away):
    lh = math.exp(model["attack"][home] + model["defence"][away] + model["home"])
    la = math.exp(model["attack"][away] + model["defence"][home])
    g = np.arange(MAXG + 1)
    M = np.outer(poisson.pmf(g, lh), poisson.pmf(g, la))
    r = model["rho"]
    M[0, 0] *= 1 - lh * la * r; M[0, 1] *= 1 + lh * r; M[1, 0] *= 1 + la * r; M[1, 1] *= 1 - r
    M /= M.sum()
    return M, lh, la


def probs(model, home, away):
    M, lh, la = score_matrix(model, home, away)
    ph = float(np.tril(M, -1).sum()); pd = float(np.trace(M)); pa = float(np.triu(M, 1).sum())
    i, j = np.unravel_index(M.argmax(), M.shape)
    return {"home": round(ph, 4), "draw": round(pd, 4), "away": round(pa, 4), "xg_home": round(lh, 2), "xg_away": round(la, 2),
            "likely_score": f"{i}-{j}", "over25": round(float(sum(M[a, b] for a in range(MAXG + 1) for b in range(MAXG + 1) if a + b > 2)), 4)}


def metrics(preds):
    out = {}
    for key in ("model", "market", "base"):
        ll = br = rps = acc = 0; k = 0
        for p in preds:
            q = p[key]
            if q is None:
                continue
            o = p["outcome"]; e = [1 if o == i else 0 for i in range(3)]
            ll += -math.log(max(q[o], 1e-12)); br += sum((q[i] - e[i]) ** 2 for i in range(3))
            c1, c2 = q[0] - e[0], q[0] + q[1] - e[0] - e[1]; rps += (c1 * c1 + c2 * c2) / 2
            acc += 1 if max(range(3), key=lambda i: q[i]) == o else 0; k += 1
        out[key] = {"n": k, "log_loss": round(ll / k, 4), "brier": round(br / k, 4), "rps": round(rps / k, 4), "accuracy": round(acc / k, 4)} if k else None
    bins = [{"lo": b / 10, "hi": (b + 1) / 10, "n": 0, "pred": 0.0, "obs": 0} for b in range(10)]
    for p in preds:
        for i in range(3):
            q = p["model"][i]; b = bins[min(int(q * 10), 9)]
            b["n"] += 1; b["pred"] += q; b["obs"] += 1 if p["outcome"] == i else 0
    calib = [{"bin": f"{b['lo']:.1f}-{b['hi']:.1f}", "n": b["n"], "predicted": round(b["pred"] / b["n"], 4), "observed": round(b["obs"] / b["n"], 4)} for b in bins if b["n"]]
    return out, calib


def backtest(rows):
    test = [r for r in rows if r["season"] == BACKTEST]
    if not test:
        return None
    start, end = test[0]["date"], test[-1]["date"]
    preds = []; d = start
    while d <= end:
        nxt = d + timedelta(days=28)
        train = [r for r in rows if r["date"] < d and r["season"] <= BACKTEST]
        window = [r for r in test if d <= r["date"] < nxt]
        if window and len(train) > 300:
            model = fit(train, d)
            prior = [r for r in train if r["season"] < BACKTEST]
            base = [sum(1 for r in prior if (r["hg"] > r["ag"]) == (o == 0) and (r["hg"] == r["ag"]) == (o == 1) and (r["hg"] < r["ag"]) == (o == 2)) / len(prior) for o in range(3)]
            for r in window:
                if r["home"] not in model["attack"] or r["away"] not in model["attack"]:
                    continue  # promoted team with no history yet
                p = probs(model, r["home"], r["away"])
                o = 0 if r["hg"] > r["ag"] else 1 if r["hg"] == r["ag"] else 2
                preds.append({"model": [p["home"], p["draw"], p["away"]], "market": r["market"], "base": base, "outcome": o})
        d = nxt
    m, calib = metrics(preds)
    return {"season": "2025/26", "refit_days": 28, "skipped_note": "Matches involving a team with no prior top-flight data in the window are skipped.", "metrics": m, "calibration": calib}


def main():
    out = sys.argv[1]; cache = sys.argv[2] if len(sys.argv) > 2 else "/tmp/fdcuk-cache"
    os.makedirs(out, exist_ok=True); os.makedirs(cache, exist_ok=True)
    fixtures = list(csv.DictReader(io.StringIO(fetch("fixtures.csv", cache))))
    index = {"generated": date.today().isoformat(), "source": "football-data.co.uk results and average market odds", "leagues": []}
    for code, name in LEAGUES.items():
        rows = load(code, cache)
        cur = [r for r in rows if r["season"] == CURRENT]
        today = max(r["date"] for r in rows) + timedelta(days=1)
        model = fit(rows, today)
        teams = sorted({r["home"] for r in cur} | {r["away"] for r in cur})
        table = {t: {"team": t, "p": 0, "w": 0, "d": 0, "l": 0, "gf": 0, "ga": 0, "pts": 0} for t in teams}
        played = set()
        for r in cur:
            played.add((r["home"], r["away"]))
            for t, gf, ga in ((r["home"], r["hg"], r["ag"]), (r["away"], r["ag"], r["hg"])):
                s = table[t]; s["p"] += 1; s["gf"] += gf; s["ga"] += ga
                if gf > ga: s["w"] += 1; s["pts"] += 3
                elif gf == ga: s["d"] += 1; s["pts"] += 1
                else: s["l"] += 1
        remaining = [[h, a] for h in teams for a in teams if h != a and (h, a) not in played]
        upcoming = []
        for f in fixtures:
            if f.get("Div") == code and f["HomeTeam"] in model["attack"] and f["AwayTeam"] in model["attack"]:
                upcoming.append({"date": str(pdate(f["Date"])), "time": f.get("Time", ""), "home": f["HomeTeam"], "away": f["AwayTeam"], **probs(model, f["HomeTeam"], f["AwayTeam"])})
        ratings = sorted(({"team": t, "attack": model["attack"][t], "defence": model["defence"][t]} for t in teams if t in model["attack"]), key=lambda x: x["defence"] - x["attack"])
        bt = backtest(rows)
        doc = {"code": code, "name": name, "season": "2026/27", "data_through": str(today - timedelta(days=1)), "matches_used": len(rows),
               "xi": XI, "model": {"home": model["home"], "rho": model["rho"], "attack": {t: model["attack"][t] for t in teams if t in model["attack"]}, "defence": {t: model["defence"][t] for t in teams if t in model["defence"]}},
               "ratings": ratings, "table": sorted(table.values(), key=lambda s: (-s["pts"], -(s["gf"] - s["ga"]), -s["gf"])),
               "remaining": remaining, "upcoming": upcoming, "backtest": bt}
        json.dump(doc, open(os.path.join(out, f"dc-{code}.json"), "w"), separators=(",", ":"))
        index["leagues"].append({"code": code, "name": name, "data_through": doc["data_through"], "upcoming": len(upcoming), "backtest": bt["metrics"] if bt else None})
        m = bt["metrics"] if bt else {}
        print(code, len(rows), "rows", len(upcoming), "upcoming", {k: (v or {}).get("rps") for k, v in m.items()}, "home", model["home"], "rho", model["rho"])
    json.dump(index, open(os.path.join(out, "index.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
