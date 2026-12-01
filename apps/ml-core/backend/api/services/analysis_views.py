"""View builders for analysis API responses."""
from typing import Any, Dict, List

from backend.api.models import SimpleStatsView
from backend.core.analysis.basic_analysis import build_basic_analysis
from backend.core.analysis.teams import canonical_team


def build_simple_view(analysis_id: str, results: List[Any], summary: Dict[str, Any]) -> SimpleStatsView:
    """Build the casual-user simple stats view from raw analysis results."""
    formation_freq = summary.get("formation_frequency", {})
    primary_formation = max(formation_freq, key=formation_freq.get) if formation_freq else "Unknown"

    avg_pos = summary.get("average_positioning", {})

    pressure = avg_pos.get("compactness", 0.5)
    pressing_label = "High" if pressure > 0.7 else ("Medium" if pressure > 0.4 else "Low")

    compactness = avg_pos.get("compactness", 0.5)
    compactness_label = "Compact" if compactness > 0.65 else ("Normal" if compactness > 0.35 else "Stretched")

    heatmap_grid: dict = {}
    for r in results:
        if r.positioning:
            p = r.positioning
            zone = f"{int(getattr(p, 'width', 0.5) * 10)}-{int(getattr(p, 'depth', 0.5) * 10)}"
            heatmap_grid[zone] = heatmap_grid.get(zone, 0) + 1

    possession_pct = {"team1": 50.0, "team2": 50.0}
    team1_poss = team2_poss = 0
    for r in results:
        for ev in (r.events or []):
            et = getattr(ev, "type", None) or (ev.get("type") if isinstance(ev, dict) else "")
            if et == "possession_change":
                team = getattr(ev, "team", None) or (ev.get("team") if isinstance(ev, dict) else None)
                canon = canonical_team(team)
                if canon == "team1":
                    team1_poss += 1
                elif canon == "team2":
                    team2_poss += 1
    total_poss = team1_poss + team2_poss
    if total_poss > 0:
        possession_pct = {
            "team1": round(team1_poss / total_poss * 100, 1),
            "team2": round(team2_poss / total_poss * 100, 1),
        }

    total_events = summary.get("events_detected", {})
    event_str = ", ".join(f"{k}: {v}" for k, v in list(total_events.items())[:3]) if total_events else "No major events"
    tactical_summary = f"Primary formation: {primary_formation}. Pressing: {pressing_label}. Key events: {event_str}."

    return SimpleStatsView(
        analysis_id=analysis_id,
        formation=primary_formation,
        possession_pct=possession_pct,
        heatmap=heatmap_grid,
        pressing_intensity=pressing_label,
        compactness_label=compactness_label,
        tactical_summary=tactical_summary,
    )


def build_basic_view(analysis_id: str, results: List[Any], summary: Dict[str, Any]) -> Dict[str, Any]:
    """Build the aggregated basic-analysis payload for analysts."""
    return build_basic_analysis(analysis_id, results, summary)
