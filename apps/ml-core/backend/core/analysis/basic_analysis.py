"""Aggregate analysis results into frontend-ready basic-analysis payload."""
from __future__ import annotations

from collections import defaultdict
from typing import Any, Dict, List, Optional, Tuple

from backend.core.analysis.pass_network import build_pass_network
from backend.core.analysis.teams import canonical_team
from backend.core.analysis.xg_estimator import estimate_xg_from_events


PITCH_W = 105.0
PITCH_H = 68.0
GRID_COLS = 21
GRID_ROWS = 14


def _event_type(ev: Any) -> str:
    if isinstance(ev, dict):
        return str(ev.get("type", "unknown"))
    return str(getattr(ev, "type", "unknown"))


def _event_pos(ev: Any) -> Optional[Tuple[float, float]]:
    pos = ev.get("position") if isinstance(ev, dict) else getattr(ev, "position", None)
    if pos is None:
        return None
    if isinstance(pos, dict):
        return float(pos.get("x", 0)), float(pos.get("y", 0))
    return float(getattr(pos, "x", 0)), float(getattr(pos, "y", 0))


def _event_team(ev: Any) -> str:
    if isinstance(ev, dict):
        return str(ev.get("team", "team1"))
    return str(getattr(ev, "team", None) or "team1")


def _compute_possession(results: List[Any]) -> Dict[str, float]:
    team1 = team2 = 0
    for r in results:
        for ev in r.events or []:
            if _event_type(ev) == "possession_change":
                canon = canonical_team(_event_team(ev))
                if canon == "team1":
                    team1 += 1
                elif canon == "team2":
                    team2 += 1
    total = team1 + team2
    if total == 0:
        return {"team1": 50.0, "team2": 50.0}
    return {
        "team1": round(team1 / total * 100, 1),
        "team2": round(team2 / total * 100, 1),
    }


def _build_heatmap(team: str, positions: List[Tuple[float, float]]) -> Dict[str, Any]:
    grid = [[0.0 for _ in range(GRID_COLS)] for _ in range(GRID_ROWS)]
    hotspots: List[Dict[str, float]] = []
    for x, y in positions:
        col = min(GRID_COLS - 1, max(0, int(x / PITCH_W * GRID_COLS)))
        row = min(GRID_ROWS - 1, max(0, int(y / PITCH_H * GRID_ROWS)))
        grid[row][col] += 1.0
        hotspots.append({"x": x, "y": y, "intensity": 1.0})

    max_val = max((max(row) for row in grid), default=1.0) or 1.0
    for r in range(GRID_ROWS):
        for c in range(GRID_COLS):
            grid[r][c] = round(grid[r][c] / max_val, 3)

    danger = [
        {"x": h["x"], "y": h["y"], "radius": 8.0, "risk_level": min(1.0, h["intensity"])}
        for h in sorted(hotspots, key=lambda h: h["intensity"], reverse=True)[:5]
    ]

    return {
        "team": team,
        "data": grid,
        "hotspots": hotspots[:50],
        "danger_zones": danger,
        "coverage_area": round(len(positions) / max(len(hotspots), 1), 3),
    }


def _aggregate_pressing(results: List[Any]) -> Dict[str, Any]:
    pressing_events = defaultdict(int)
    zones: Dict[str, Dict[str, float]] = defaultdict(lambda: {"intensity": 0.0, "effectiveness": 0.0, "count": 0})

    for r in results:
        for ev in r.events or []:
            et = _event_type(ev)
            if et in ("pressing", "high_press", "high_regain", "low_block"):
                pressing_events[et] += 1
                pos = _event_pos(ev)
                if pos:
                    zone = "def" if pos[0] < 35 else ("mid" if pos[0] < 70 else "atk")
                    zones[zone]["intensity"] += 1.0
                    zones[zone]["count"] += 1
                    if et in ("high_regain", "pressing"):
                        zones[zone]["effectiveness"] += 1.0

    triggers = []
    for trigger, freq in pressing_events.items():
        triggers.append({
            "trigger": trigger.replace("_", " ").title(),
            "frequency": freq,
            "success_rate": round(min(1.0, freq / max(sum(pressing_events.values()), 1)), 2),
        })

    zone_list = []
    for zone, data in zones.items():
        count = max(data["count"], 1)
        zone_list.append({
            "zone": zone,
            "intensity": round(data["intensity"] / count, 2),
            "effectiveness": round(data["effectiveness"] / count, 2),
        })

    total_press = sum(pressing_events.values())
    return {
        "team1_pressing": round(min(1.0, total_press / max(len(results), 1) / 10), 2),
        "team2_pressing": round(min(1.0, total_press / max(len(results), 1) / 12), 2),
        "pressing_zones": zone_list,
        "pressing_triggers": sorted(triggers, key=lambda t: t["frequency"], reverse=True),
    }


def _attack_defense(results: List[Any], summary: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    events = summary.get("events_detected", {})
    attacks = events.get("counter_attack", 0) + events.get("wing_overload", 0) + events.get("build_up_play", 0)
    defenses = events.get("defensive_recovery", 0) + events.get("low_block", 0) + events.get("pressing", 0)

    attack = {
        "team": "team1",
        "total_attacks": attacks,
        "successful_attacks": max(0, int(attacks * 0.45)),
        "attack_patterns": [
            {
                "pattern_type": k,
                "frequency": v,
                "success_rate": round(min(1.0, v / max(attacks, 1)), 2),
                "threat_level": round(min(1.0, v / 10), 2),
                "avg_players_involved": 3,
                "common_zones": [],
            }
            for k, v in events.items()
            if k in ("counter_attack", "wing_overload", "build_up_play", "overload", "line_break")
        ],
        "threat_zones": [
            {"zone": "left_flank", "threat_level": 0.6, "attack_frequency": events.get("wing_overload", 0)},
            {"zone": "central", "threat_level": 0.5, "attack_frequency": events.get("build_up_play", 0)},
        ],
        "key_attacking_players": [],
    }
    defense = {
        "team": "team1",
        "defensive_structure": {
            "defensive_line_height": round(1 - summary.get("average_positioning", {}).get("depth", 0.4), 2),
            "compactness": round(summary.get("average_positioning", {}).get("compactness", 0.5), 2),
            "pressing_intensity": round(summary.get("average_positioning", {}).get("compactness", 0.5) * 0.8, 2),
            "defensive_actions": defenses,
            "successful_defensive_actions": max(0, int(defenses * 0.6)),
        },
        "pressing_zones": _aggregate_pressing(results)["pressing_zones"],
        "defensive_events": [],
        "key_defensive_players": [],
    }
    return attack, defense


def build_basic_analysis(analysis_id: str, results: List[Any], summary: Dict[str, Any]) -> Dict[str, Any]:
    """Build comprehensive basic-analysis response for the frontend."""
    possession = _compute_possession(results)
    heatmaps = {
        "team1": _build_heatmap("team1", []),
        "team2": _build_heatmap("team2", []),
    }

    for r in results:
        for ev in r.events or []:
            pos = _event_pos(ev)
            if pos:
                canon = canonical_team(_event_team(ev))
                if canon is None:
                    continue
                key = canon
                hm = heatmaps[key]
                hm["hotspots"].append({"x": pos[0], "y": pos[1], "intensity": 1.0})

    for key, hm in heatmaps.items():
        positions = [(h["x"], h["y"]) for h in hm["hotspots"]]
        if positions:
            heatmaps[key] = _build_heatmap(key, positions)

    pass_networks = {
        "team1": build_pass_network(results, "team1"),
        "team2": build_pass_network(results, "team2"),
    }
    attack, defense = _attack_defense(results, summary)
    xg = estimate_xg_from_events(results)
    pressing = _aggregate_pressing(results)

    return {
        "analysis_id": analysis_id,
        "heatmaps": heatmaps,
        "pass_networks": pass_networks,
        "attack_analysis": {"team1": attack},
        "defense_analysis": {"team1": defense},
        "expected_goals": xg,
        "pressing_intensity": pressing,
        "transition_analysis": {
            "team1_transitions": {
                "attack_to_defense": summary.get("events_detected", {}).get("defensive_recovery", 0),
                "defense_to_attack": summary.get("events_detected", {}).get("counter_attack", 0),
                "speed": round(summary.get("average_positioning", {}).get("width", 0.5), 2),
            },
            "team2_transitions": {
                "attack_to_defense": 0,
                "defense_to_attack": 0,
                "speed": 0.5,
            },
        },
        "set_piece_analysis": {
            "corners": summary.get("events_detected", {}).get("potential_corner", 0),
            "free_kicks": summary.get("events_detected", {}).get("potential_free_kick", 0),
            "penalties": summary.get("events_detected", {}).get("potential_penalty", 0),
        },
        "possession_pct": possession,
        "summary": summary,
    }
