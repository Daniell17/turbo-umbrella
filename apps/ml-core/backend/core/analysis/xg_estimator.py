"""Heuristic xG estimation from shot-like tactical events."""
from __future__ import annotations

import math
from collections import defaultdict
from typing import Any, Dict, List, Tuple


GOAL_X = 105.0
GOAL_Y = 34.0


def _event_type(ev: Any) -> str:
    if isinstance(ev, dict):
        return str(ev.get("type", ""))
    return str(getattr(ev, "type", ""))


def _event_pos(ev: Any) -> Tuple[float, float]:
    pos = ev.get("position") if isinstance(ev, dict) else getattr(ev, "position", None)
    if isinstance(pos, dict):
        return float(pos.get("x", 80)), float(pos.get("y", 34))
    if pos is not None:
        return float(getattr(pos, "x", 80)), float(getattr(pos, "y", 34))
    return 80.0, 34.0


def _shot_xg(x: float, y: float) -> float:
    dist = math.hypot(GOAL_X - x, GOAL_Y - y)
    angle = abs(math.atan2(abs(y - GOAL_Y), max(GOAL_X - x, 0.1)))
    base = 1.0 / (1.0 + math.exp(0.08 * (dist - 20)))
    angle_factor = min(1.0, angle / 0.8)
    return round(min(0.95, base * (0.5 + angle_factor * 0.5)), 3)


def estimate_xg_from_events(results: List[Any]) -> Dict[str, Any]:
    team1_xg = team2_xg = 0.0
    shots: List[Dict[str, Any]] = []
    by_minute: Dict[int, Dict[str, float]] = defaultdict(lambda: {"team1_xg": 0.0, "team2_xg": 0.0})

    for r in results:
        minute = int(getattr(r, "timestamp", 0) / 60) if hasattr(r, "timestamp") else 0
        for ev in r.events or []:
            et = _event_type(ev)
            if et not in ("potential_penalty", "line_break", "counter_attack"):
                continue
            x, y = _event_pos(ev)
            if x < 60:
                continue
            xg = _shot_xg(x, y)
            team = "team1"
            if team == "team1":
                team1_xg += xg
                by_minute[minute]["team1_xg"] += xg
            else:
                team2_xg += xg
                by_minute[minute]["team2_xg"] += xg
            shots.append({"x": x, "y": y, "xg": xg, "team": team, "minute": minute})

    xg_by_minute = [
        {"minute": m, **vals}
        for m, vals in sorted(by_minute.items())
    ]

    return {
        "team1_xg": round(team1_xg, 2),
        "team2_xg": round(team2_xg, 2),
        "xg_by_minute": xg_by_minute,
        "xg_quality": {"team1": round(team1_xg / max(len(shots), 1), 3), "team2": round(team2_xg / max(len(shots), 1), 3)},
        "xg_vs_actual": {
            "team1": {"expected": round(team1_xg, 2), "actual": 0},
            "team2": {"expected": round(team2_xg, 2), "actual": 0},
        },
        "shots": shots,
    }
