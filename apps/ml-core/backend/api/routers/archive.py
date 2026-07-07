from fastapi import APIRouter, HTTPException, Query
from typing import Optional

from backend.api.services.analysis import analysis_service
from backend.api.exceptions import AnalysisNotFoundError

router = APIRouter(prefix="/archive", tags=["archive"])


def _analysis_to_archive_match(entry: dict) -> dict:
    aid = entry.get("analysis_id", "unknown")
    return {
        "match_id": aid,
        "analysis_id": aid,
        "home_team": "Team 1",
        "away_team": "Team 2",
        "competition": "Uploaded Match",
        "date": entry.get("filename", ""),
        "style_archetype": "balanced",
        "pressing": "mid",
        "formation": "4-3-3",
        "status": entry.get("status", "completed"),
    }


@router.get("/matches")
async def list_matches(
    style: Optional[str] = None,
    pressing: Optional[str] = None,
    formation: Optional[str] = None,
    competition: Optional[str] = None,
):
    matches = [_analysis_to_archive_match(a) for a in analysis_service.list_analyses()]
    if not matches:
        matches = [
            {
                "match_id": "sample_liverpool_city",
                "analysis_id": None,
                "home_team": "Liverpool",
                "away_team": "Man City",
                "competition": "Premier League",
                "style_archetype": "possession",
                "pressing": "high",
                "formation": "4-3-3",
            }
        ]
    if style:
        matches = [m for m in matches if m.get("style_archetype") == style]
    if pressing:
        matches = [m for m in matches if m.get("pressing") == pressing]
    if formation:
        matches = [m for m in matches if m.get("formation") == formation]
    if competition:
        matches = [m for m in matches if competition.lower() in m.get("competition", "").lower()]
    return {"matches": matches, "total": len(matches)}


@router.get("/matches/{match_id}")
async def get_match(match_id: str):
    for entry in analysis_service.list_analyses():
        if entry.get("analysis_id") == match_id:
            return _analysis_to_archive_match(entry)
    raise AnalysisNotFoundError(match_id)
