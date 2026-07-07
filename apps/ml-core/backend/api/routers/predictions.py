"""Match and analysis prediction endpoints."""
import logging
from typing import Any, Dict

from fastapi import APIRouter, HTTPException

from backend.api.services.analysis import analysis_service
from backend.api.services.analysis_views import build_basic_view

logger = logging.getLogger(__name__)

router = APIRouter(tags=["predictions"])


def _xg_to_outcome(home_xg: float, away_xg: float) -> Dict[str, Any]:
    total = max(home_xg + away_xg, 0.01)
    home_win = min(0.85, max(0.1, home_xg / total + 0.1))
    away_win = min(0.85, max(0.1, away_xg / total + 0.1))
    draw = max(0.05, 1.0 - home_win - away_win)
    norm = home_win + away_win + draw
    return {
        "home_win_probability": round(home_win / norm, 3),
        "draw_probability": round(draw / norm, 3),
        "away_win_probability": round(away_win / norm, 3),
        "predicted_score": {
            "home": round(home_xg, 2),
            "away": round(away_xg, 2),
        },
    }


@router.post("/predict")
async def predict_from_analysis(data: dict):
    """Generate prediction from completed video analysis."""
    analysis_id = data.get("analysis_id")
    prediction_type = data.get("prediction_type", "match_outcome")

    if not analysis_id:
        raise HTTPException(status_code=400, detail="analysis_id is required")

    results = analysis_service.get_results(analysis_id)
    if results is None:
        raise HTTPException(status_code=404, detail="Analysis not found or not completed")

    summary = analysis_service._generate_summary(results)
    basic = build_basic_view(analysis_id, results, summary)
    xg = basic.get("expected_goals", {})
    home_xg = float(xg.get("team1", xg.get("home", 1.2)))
    away_xg = float(xg.get("team2", xg.get("away", 1.0)))
    outcome = _xg_to_outcome(home_xg, away_xg)

    if prediction_type == "player_performance":
        predicted_value = {
            "team1_performance": round(home_xg * 4.5, 2),
            "team2_performance": round(away_xg * 4.5, 2),
            "source": "analysis_xg",
        }
        confidence = 0.62
    elif prediction_type == "tactical_effectiveness":
        pressing = basic.get("pressing_intensity", {})
        predicted_value = {
            "team1_pressing": pressing.get("team1_pressing", 0.5),
            "team2_pressing": pressing.get("team2_pressing", 0.5),
            "recommendation": "Maintain compactness when pressing high.",
            "source": "analysis_pressing",
        }
        confidence = 0.58
    else:
        predicted_value = {
            **outcome,
            "prediction_type": "match_outcome",
            "source": "analysis_xg",
        }
        confidence = round(0.55 + min(home_xg, away_xg) * 0.08, 2)

    return {
        "predicted_value": predicted_value,
        "confidence_score": confidence,
        "prediction_type": prediction_type,
        "analysis_id": analysis_id,
    }
