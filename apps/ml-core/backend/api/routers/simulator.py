from fastapi import APIRouter, HTTPException
import logging
import uuid
from typing import Dict, Any

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/simulator", tags=["simulator"])

_simulation_store: Dict[str, Dict[str, Any]] = {}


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
    }


@router.post("/scenarios")
async def create_scenario(data: dict):
    scenario_id = str(uuid.uuid4())
    _simulation_store[scenario_id] = {"id": scenario_id, "params": data, "status": "created"}
    return {"scenario_id": scenario_id, "message": "Scenario created", "params": data}


@router.get("/scenarios")
async def list_scenarios():
    return {"scenarios": list(_simulation_store.values())}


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
        _simulation_store[sim_id] = {"id": sim_id, "params": data, "result": result, "status": "completed"}
        return {"simulation_id": sim_id, "status": "completed", **result}
    except Exception:
        result = _run_simulation(data)
        _simulation_store[sim_id] = {"id": sim_id, "params": data, "result": result, "status": "completed"}
        return {
            "simulation_id": sim_id,
            "status": "completed",
            **result,
        }


@router.get("/results/{simulation_id}")
async def get_simulation_results(simulation_id: str):
    if simulation_id not in _simulation_store:
        raise HTTPException(status_code=404, detail="Simulation not found")
    return _simulation_store[simulation_id]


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

    return {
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
