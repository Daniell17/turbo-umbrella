from fastapi import APIRouter, HTTPException
import logging
import uuid
from typing import Dict, Any

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/simulator", tags=["simulator"])

from backend.api import sim_store


def _run_simulation(params: Dict[str, Any]) -> Dict[str, Any]:
    dl = params.get("defensive_line_height", 0.5)
    pi = params.get("press_intensity", 0.5)
    formation = params.get("formation", "4-4-2")

    parts = formation.replace("-", " ").split()
    num_lines = len(parts)

    compactness = round(0.3 + pi * 0.4 + (1 - dl) * 0.2, 3)
    vulnerability = round(dl * 0.5 + (1 - pi) * 0.3, 3)
    transition_exposure = round(dl * 0.6 - pi * 0.2 + 0.1, 3)
    transition_exposure = max(0, min(1, transition_exposure))

    recommendations = []
    if vulnerability > 0.6:
        recommendations.append("High defensive line creates counter-attack vulnerability; consider dropping 5m.")
    if compactness < 0.4:
        recommendations.append("Low compactness between lines; increase pressing or tighten formation.")
    if transition_exposure > 0.5:
        recommendations.append("Transition exposure is high; assign a holding midfielder to cover behind.")
    if pi > 0.7 and dl > 0.6:
        recommendations.append("Aggressive setup. Ensure goalkeeper sweeps behind high line.")
    if not recommendations:
        recommendations.append("Configuration appears balanced. No major adjustments needed.")

    return {
        "compactness": compactness,
        "vulnerability": vulnerability,
        "transition_exposure": transition_exposure,
        "outcome": {
            "defensive_stability": round(1 - vulnerability, 3),
            "pressing_effectiveness": round(pi * compactness, 3),
            "space_behind_line": round(dl * 0.8, 3),
            "formation_balance": round(1 / max(num_lines, 1), 3),
        },
        "recommendations": recommendations,
    }


@router.get("/")
async def get_simulator_status():
    return {
        "status": "ready",
        "description": "Tactical What-If Simulation Engine",
        "version": "2.0.0",
        "capabilities": ["what_if", "scenario_comparison", "formation_analysis"],
        "store_backend": sim_store.backend_label(),
        "persistence": True,
        "engines": ["tactical_evolution", "heuristic"],
        "default_fallback": "heuristic",
    }


@router.post("/scenarios")
async def create_scenario(data: dict):
    scenario_id = str(uuid.uuid4())
    sim_store.set_item(scenario_id, {
        "id": scenario_id,
        "kind": "scenario",
        "params": data,
        "status": "created",
    })
    return {"scenario_id": scenario_id, "message": "Scenario created", "params": data, "persisted": True}


@router.get("/scenarios")
async def list_scenarios():
    scenarios = sim_store.list_by_kind("scenario")
    return {"scenarios": scenarios, "store_backend": sim_store.backend_label()}


@router.get("/scenarios/{scenario_id}")
async def get_scenario(scenario_id: str):
    item = sim_store.get_item(scenario_id)
    if not item or item.get("kind") != "scenario":
        raise HTTPException(status_code=404, detail="Scenario not found")
    return item


@router.put("/scenarios/{scenario_id}")
async def update_scenario(scenario_id: str, updates: dict):
    item = sim_store.get_item(scenario_id)
    if not item or item.get("kind") != "scenario":
        raise HTTPException(status_code=404, detail="Scenario not found")
    params = {**(item.get("params") or {}), **(updates.get("params") or updates)}
    item = {**item, "params": params, "status": "updated"}
    sim_store.set_item(scenario_id, item)
    return item


@router.delete("/scenarios/{scenario_id}")
async def delete_scenario(scenario_id: str):
    item = sim_store.get_item(scenario_id)
    if not item or item.get("kind") != "scenario":
        raise HTTPException(status_code=404, detail="Scenario not found")
    sim_store.delete_item(scenario_id)
    return {"message": "Scenario deleted", "scenario_id": scenario_id}


@router.post("/simulate")
async def simulate_match(data: dict):
    sim_id = str(uuid.uuid4())
    try:
        from backend.core.simulation.tactical_evolution_simulator import TacticalEvolutionSimulator
        engine = TacticalEvolutionSimulator()
        result = engine.simulate_tactical_scenario(
            scenario_name=data.get("scenario_name", "default"),
            home_formation=data.get("formation", "4-3-3"),
            away_formation=data.get("opponent_formation", "4-4-2"),
            tactical_params=data,
        )
        sim_store.set_item(sim_id, {
            "id": sim_id,
            "kind": "simulation",
            "params": data,
            "result": result,
            "status": "completed",
            "engine": "tactical_evolution",
        })
        return {"simulation_id": sim_id, "status": "completed", "engine": "tactical_evolution", **result}
    except Exception:
        result = _run_simulation(data)
        sim_store.set_item(sim_id, {
            "id": sim_id,
            "kind": "simulation",
            "params": data,
            "result": result,
            "status": "completed",
            "engine": "heuristic",
        })
        return {
            "simulation_id": sim_id,
            "status": "completed",
            "engine": "heuristic",
            **result,
        }


@router.get("/results/{simulation_id}")
async def get_simulation_results(simulation_id: str):
    item = sim_store.get_item(simulation_id)
    if not item:
        raise HTTPException(status_code=404, detail="Simulation not found")
    return item


@router.post("/run")
async def run_simulation(data: dict):
    return await simulate_match(data)


@router.post("/what-if")
async def what_if_analysis(data: dict):
    """Compare baseline tactical setup against proposed changes."""
    baseline = data.get("baseline") or data.get("current") or {}
    changes = data.get("changes") or data.get("proposed") or {}
    merged = {**baseline, **changes}

    baseline_result = _run_simulation(baseline if baseline else merged)
    proposed_result = _run_simulation(merged)

    def _delta(key: str) -> float:
        return round(proposed_result.get(key, 0) - baseline_result.get(key, 0), 3)

    analysis_id = str(uuid.uuid4())
    payload = {
        "analysis_id": analysis_id,
        "kind": "what_if",
        "status": "completed",
        "baseline": baseline_result,
        "proposed": proposed_result,
        "delta": {
            "compactness": _delta("compactness"),
            "vulnerability": _delta("vulnerability"),
            "transition_exposure": _delta("transition_exposure"),
        },
        "recommendations": proposed_result.get("recommendations", []),
        "summary": (
            "Improved defensive stability"
            if proposed_result.get("outcome", {}).get("defensive_stability", 0)
            > baseline_result.get("outcome", {}).get("defensive_stability", 0)
            else "Higher risk profile — review proposed changes"
        ),
    }
    sim_store.set_item(analysis_id, payload)
    return {**payload, "engine": "heuristic"}


@router.get("/what-if/{analysis_id}")
async def get_what_if(analysis_id: str):
    item = sim_store.get_item(analysis_id)
    if not item or item.get("kind") != "what_if":
        raise HTTPException(status_code=404, detail="What-if analysis not found")
    return item


_TEMPLATES = [
    {
        "id": "high-press-433",
        "name": "High press 4-3-3",
        "description": "Aggressive press with a high defensive line.",
        "params": {
            "formation": "4-3-3",
            "defensive_line_height": 0.75,
            "press_intensity": 0.85,
        },
    },
    {
        "id": "low-block-541",
        "name": "Low block 5-4-1",
        "description": "Compact deep block, absorb and counter.",
        "params": {
            "formation": "5-4-1",
            "defensive_line_height": 0.25,
            "press_intensity": 0.35,
        },
    },
    {
        "id": "balanced-442",
        "name": "Balanced 4-4-2",
        "description": "Mid-block balance between press and cover.",
        "params": {
            "formation": "4-4-2",
            "defensive_line_height": 0.5,
            "press_intensity": 0.55,
        },
    },
]


@router.get("/templates")
async def list_templates():
    return {"templates": _TEMPLATES}


@router.get("/templates/{template_id}")
async def get_template(template_id: str):
    for tpl in _TEMPLATES:
        if tpl["id"] == template_id:
            return tpl
    raise HTTPException(status_code=404, detail="Template not found")


@router.post("/compare")
async def compare_scenarios(data: dict):
    scenario_ids = data.get("scenario_ids") or data.get("ids") or []
    scenarios = data.get("scenarios") or []
    results = []

    for sid in scenario_ids:
        item = sim_store.get_item(sid)
        params = (item or {}).get("params") or {}
        results.append({"scenario_id": sid, "params": params, "result": _run_simulation(params)})

    for idx, scenario in enumerate(scenarios):
        params = scenario.get("params") if isinstance(scenario, dict) else {}
        if not isinstance(params, dict):
            params = scenario if isinstance(scenario, dict) else {}
        results.append({"index": idx, "params": params, "result": _run_simulation(params)})

    comparison_id = str(uuid.uuid4())
    payload = {
        "comparison_id": comparison_id,
        "kind": "comparison",
        "status": "completed",
        "results": results,
        "summary": f"Compared {len(results)} scenario(s)",
    }
    sim_store.set_item(comparison_id, payload)
    return payload


@router.get("/compare/{comparison_id}")
async def get_comparison(comparison_id: str):
    item = sim_store.get_item(comparison_id)
    if not item or item.get("kind") != "comparison":
        raise HTTPException(status_code=404, detail="Comparison not found")
    return item
