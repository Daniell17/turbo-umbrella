"""Infer pass networks from possession-change and ball-movement events."""
from __future__ import annotations

from collections import defaultdict
from typing import Any, Dict, List, Tuple


def _event_type(ev: Any) -> str:
    if isinstance(ev, dict):
        return str(ev.get("type", ""))
    return str(getattr(ev, "type", ""))


def _event_pos(ev: Any) -> Tuple[float, float]:
    pos = ev.get("position") if isinstance(ev, dict) else getattr(ev, "position", None)
    if isinstance(pos, dict):
        return float(pos.get("x", 52.5)), float(pos.get("y", 34.0))
    if pos is not None:
        return float(getattr(pos, "x", 52.5)), float(getattr(pos, "y", 34.0))
    return 52.5, 34.0


def build_pass_network(results: List[Any], team: str) -> Dict[str, Any]:
    """Build a simplified pass network from sequential possession events."""
    nodes: Dict[str, Dict[str, Any]] = {}
    edges: Dict[Tuple[str, str], Dict[str, Any]] = defaultdict(lambda: {"passes": 0, "accuracy": 0.0})

    prev_zone: str | None = None
    zone_idx = 0

    for r in results:
        for ev in r.events or []:
            et = _event_type(ev)
            if et not in ("possession_change", "build_up_play", "switch_of_play", "line_break"):
                continue
            x, y = _event_pos(ev)
            zone_id = f"p{zone_idx}"
            zone_idx += 1
            if zone_id not in nodes:
                nodes[zone_id] = {
                    "id": zone_id,
                    "name": f"Zone {zone_idx}",
                    "position": {"x": x, "y": y},
                    "passes_made": 0,
                    "passes_received": 0,
                    "pass_accuracy": 0.85,
                    "key_passes": 0,
                    "is_key_player": False,
                }
            nodes[zone_id]["passes_made"] += 1
            if prev_zone and prev_zone in nodes:
                key = (prev_zone, zone_id)
                edges[key]["passes"] += 1
                edges[key]["accuracy"] = 0.8
                nodes[prev_zone]["passes_made"] += 1
                nodes[zone_id]["passes_received"] += 1
            prev_zone = zone_id

    edge_list = [
        {
            "source": s,
            "target": t,
            "passes": d["passes"],
            "accuracy": d["accuracy"],
            "weight": d["passes"],
        }
        for (s, t), d in edges.items()
    ]

    key_players = sorted(nodes.keys(), key=lambda k: nodes[k]["passes_made"], reverse=True)[:3]
    for kp in key_players:
        nodes[kp]["is_key_player"] = True

    total_passes = sum(e["passes"] for e in edge_list) or 1
    return {
        "team": team,
        "nodes": list(nodes.values())[:22],
        "edges": edge_list[:40],
        "network_density": round(len(edge_list) / max(len(nodes), 1), 3),
        "average_pass_length": 15.0,
        "key_players": key_players,
    }
