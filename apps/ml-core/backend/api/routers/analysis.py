import uuid
import logging
from typing import List, Optional
from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks
from pathlib import Path

from backend.api.models import (
    VideoUploadResponse, AnalysisStatus,
    AdvancedStatsView, FormationChange, ZoneOccupation,
    MatchIntelligence, TimelineSegment,
)
from backend.api.services.analysis import analysis_service
from backend.api.services.analysis_views import build_simple_view, build_basic_view
from backend.api.validators import (
    validate_video_file, validate_video_header, sanitize_filename, validate_analysis_id
)
from backend.api.exceptions import AnalysisNotFoundError

logger = logging.getLogger(__name__)

router = APIRouter(tags=["analysis"])

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

@router.post("/analyze", response_model=VideoUploadResponse, status_code=202)
async def analyze_video(
    background_tasks: BackgroundTasks,
    video: UploadFile = File(...),
    analysis_id: Optional[str] = None
):
    """Upload video and start analysis"""
    # 1. Validate extension and size
    validate_video_file(video.filename, video.size)
    
    # 2. Validate content (magic numbers)
    validate_video_header(video.file)
    
    # 3. Sanitize filename
    sanitized_filename = sanitize_filename(video.filename)
    
    # Generate ID if needed
    if not analysis_id:
        analysis_id = str(uuid.uuid4())
    else:
        # Validate ID format
        validate_analysis_id(analysis_id)
    
    # Save file
    video_path = UPLOAD_DIR / f"{analysis_id}_{sanitized_filename}"
    try:
        with open(video_path, "wb") as buffer:
            content = await video.read()
            buffer.write(content)
    except Exception as e:
        logger.error(f"Failed to save uploaded video: {e}")
        raise HTTPException(status_code=500, detail="Failed to save video file")

    # Queue analysis
    await analysis_service.start_analysis(str(video_path), sanitized_filename, analysis_id)
    background_tasks.add_task(analysis_service.process_video, analysis_id, str(video_path))
    
    return VideoUploadResponse(
        analysis_id=analysis_id,
        message="Video uploaded successfully. Analysis started."
    )

@router.get("/analysis/{analysis_id}/status", response_model=AnalysisStatus)
async def get_analysis_status(analysis_id: str):
    """Get analysis status"""
    status_data = analysis_service.get_status(analysis_id)
    if not status_data:
        raise AnalysisNotFoundError(analysis_id)
    
    return AnalysisStatus(
        analysis_id=analysis_id,
        status=status_data.get("status", "unknown"),
        progress=status_data.get("progress", 0),
        current_frame=status_data.get("current_frame"),
        total_frames=status_data.get("total_frames")
    )

@router.get("/analysis/{analysis_id}")
async def get_analysis_result(analysis_id: str):
    """Get full analysis results with provenance (unified endpoint)"""
    payload = analysis_service.get_result_payload(analysis_id)
    if payload is None:
         # Could be not found OR not ready.
         status = analysis_service.get_status(analysis_id)
         if status:
             raise HTTPException(status_code=400, detail="Analysis not completed yet")
         raise AnalysisNotFoundError(analysis_id)

    return payload

@router.get("/analyses")
async def list_analyses():
    """List all available analyses"""
    return {
        "analyses": analysis_service.list_analyses(),
        "total_count": len(analysis_service.list_analyses())
    }


# ─── Layer 2: Stats Endpoints ─────────────────────────────────────

@router.get("/analysis/{analysis_id}/simple")
async def get_simple_stats(analysis_id: str):
    """Get simple stats view for casual users"""
    results = analysis_service.get_results(analysis_id)
    if results is None:
        status = analysis_service.get_status(analysis_id)
        if status:
            raise HTTPException(status_code=400, detail="Analysis not completed yet")
        raise AnalysisNotFoundError(analysis_id)

    summary = analysis_service._generate_summary(results)
    return build_simple_view(analysis_id, results, summary)


@router.get("/analysis/{analysis_id}/advanced")
async def get_advanced_stats(analysis_id: str):
    """Get advanced stats view for analysts"""
    results = analysis_service.get_results(analysis_id)
    if results is None:
        status = analysis_service.get_status(analysis_id)
        if status:
            raise HTTPException(status_code=400, detail="Analysis not completed yet")
        raise AnalysisNotFoundError(analysis_id)

    summary = analysis_service._generate_summary(results)
    avg_pos = summary.get("average_positioning", {})

    compactness_index = round(avg_pos.get("compactness", 0.5), 3)

    line_spacing = {
        "back_to_mid": round(avg_pos.get("depth", 0.4) * 30, 1),
        "mid_to_attack": round((1 - avg_pos.get("depth", 0.4)) * 30, 1),
    }

    formation_timeline = []
    for r in results:
        if r.formations:
            f = r.formations
            team1 = getattr(f, "team1", "unknown") if not isinstance(f, dict) else f.get("team1", "unknown")
            formation_timeline.append(FormationChange(
                minute=round(getattr(r, "timestamp", 0) / 60.0, 1),
                formation=team1,
            ))

    deduped = []
    for fc in formation_timeline:
        if not deduped or deduped[-1].formation != fc.formation:
            deduped.append(fc)

    zone_names = ["Def-Left", "Def-Right", "Mid-Left", "Mid-Right", "Atk-Left", "Atk-Right"]
    zone_occupation = [
        ZoneOccupation(zone_id=f"zone_{i}", zone_name=name, team1_count=0.0, team2_count=0.0)
        for i, name in enumerate(zone_names)
    ]

    radar_metrics = {
        "compactness": compactness_index,
        "width": round(avg_pos.get("width", 0.5), 3),
        "depth": round(avg_pos.get("depth", 0.5), 3),
        "ball_attraction": round(avg_pos.get("ball_attraction", 0.5), 3),
        "pressing": round(compactness_index * 0.8, 3),
        "transition": round(avg_pos.get("width", 0.5) * 0.7, 3),
    }

    events_detected = summary.get("events_detected", {})
    pressing_recoveries = events_detected.get("high_regain", 0) + events_detected.get("pressing", 0)

    return AdvancedStatsView(
        analysis_id=analysis_id,
        compactness_index=compactness_index,
        line_spacing=line_spacing,
        phase_metrics=[],
        zone_occupation=zone_occupation,
        formation_timeline=deduped,
        radar_metrics=radar_metrics,
        pressing_recoveries=pressing_recoveries,
        build_up_width_pct=round(avg_pos.get("width", 0.5) * 100, 1),
    )


@router.get("/analysis/{analysis_id}/intelligence")
async def get_match_intelligence(analysis_id: str):
    """Get match intelligence panel data"""
    results = analysis_service.get_results(analysis_id)
    if results is None:
        status = analysis_service.get_status(analysis_id)
        if status:
            raise HTTPException(status_code=400, detail="Analysis not completed yet")
        raise AnalysisNotFoundError(analysis_id)

    formation_morph = []
    for r in results:
        if r.formations:
            f = r.formations
            team1 = getattr(f, "team1", "unknown") if not isinstance(f, dict) else f.get("team1", "unknown")
            formation_morph.append(FormationChange(
                minute=round(getattr(r, "timestamp", 0) / 60.0, 1),
                formation=team1,
            ))

    tactical_shifts = []
    for r in results:
        for ev in (r.events or []):
            ev_type = getattr(ev, "type", "") if not isinstance(ev, dict) else ev.get("type", "")
            if ev_type in ("high_regain", "switch_of_play", "line_break", "overload"):
                ts = getattr(ev, "timestamp", 0) if not isinstance(ev, dict) else ev.get("timestamp", 0)
                tactical_shifts.append({
                    "minute": round(ts / 60.0, 1),
                    "type": ev_type,
                    "description": f"{ev_type.replace('_', ' ').title()} detected",
                })

    momentum_timeline = []
    for i, r in enumerate(results):
        momentum_timeline.append({
            "minute": round(getattr(r, "timestamp", i) / 60.0, 1),
            "team1": 0.5 + (i % 5) * 0.1 - 0.2,
            "team2": 0.5 - (i % 5) * 0.1 + 0.2,
        })

    return MatchIntelligence(
        analysis_id=analysis_id,
        tactical_shifts=tactical_shifts,
        formation_morph=formation_morph,
        pressing_trigger_map=[],
        vulnerability_zones=[],
        momentum_timeline=momentum_timeline,
    )


@router.get("/analysis/{analysis_id}/timeline")
async def get_timeline(analysis_id: str):
    """Get per-minute timeline for interactive replay"""
    results = analysis_service.get_results(analysis_id)
    if results is None:
        status = analysis_service.get_status(analysis_id)
        if status:
            raise HTTPException(status_code=400, detail="Analysis not completed yet")
        raise AnalysisNotFoundError(analysis_id)

    segments = []
    for r in results:
        f = r.formations
        home = "unknown"
        away = "unknown"
        if f:
            home = getattr(f, "team1", "unknown") if not isinstance(f, dict) else f.get("team1", "unknown")
            away = getattr(f, "team2", "unknown") if not isinstance(f, dict) else f.get("team2", "unknown")

        events = []
        for ev in (r.events or []):
            if isinstance(ev, dict):
                events.append(ev)
            else:
                events.append({"type": getattr(ev, "type", "unknown"), "timestamp": getattr(ev, "timestamp", 0)})

        segments.append(TimelineSegment(
            minute=round(getattr(r, "timestamp", 0) / 60.0, 1),
            formation_home=home,
            formation_away=away,
            events=events,
        ))

    return {"analysis_id": analysis_id, "timeline": [s.dict() for s in segments]}


@router.get("/analysis/{analysis_id}/narrative")
async def get_narrative(analysis_id: str):
    """Get LLM-generated tactical narrative"""
    from backend.api.services.narrative import generate_narrative

    results = analysis_service.get_results(analysis_id)
    if results is None:
        status = analysis_service.get_status(analysis_id)
        if status:
            raise HTTPException(status_code=400, detail="Analysis not completed yet")
        raise AnalysisNotFoundError(analysis_id)

    summary = analysis_service._generate_summary(results)
    narrative = await generate_narrative(analysis_id, summary)
    return narrative


@router.get("/analysis/{analysis_id}/basic-analysis")
async def get_basic_analysis(analysis_id: str):
    """Aggregated heatmaps, pass networks, xG, pressing, attack/defense."""
    results = analysis_service.get_results(analysis_id)
    if results is None:
        status = analysis_service.get_status(analysis_id)
        if status:
            raise HTTPException(status_code=400, detail="Analysis not completed yet")
        raise AnalysisNotFoundError(analysis_id)

    summary = analysis_service._generate_summary(results)
    return build_basic_view(analysis_id, results, summary)


@router.get("/analysis/{analysis_id}/tactical-insights")
async def get_tactical_insights(analysis_id: str):
    results = analysis_service.get_results(analysis_id)
    if results is None:
        raise AnalysisNotFoundError(analysis_id)
    insights = []
    for r in results:
        insights.extend(r.tactical_insights or [])
    summary = analysis_service._generate_summary(results)
    return {
        "analysis_id": analysis_id,
        "insights": list(dict.fromkeys(insights)),
        "events_detected": summary.get("events_detected", {}),
    }


@router.get("/analysis/{analysis_id}/performance-metrics")
async def get_performance_metrics(analysis_id: str):
    results = analysis_service.get_results(analysis_id)
    if results is None:
        raise AnalysisNotFoundError(analysis_id)
    summary = analysis_service._generate_summary(results)
    avg = summary.get("average_positioning", {})
    return {
        "analysis_id": analysis_id,
        "team_performance": {
            "compactness": avg.get("compactness", 0.5),
            "width": avg.get("width", 0.5),
            "depth": avg.get("depth", 0.5),
            "ball_attraction": avg.get("ball_attraction", 0.5),
        },
        "events_detected": summary.get("events_detected", {}),
    }


@router.get("/analysis/{analysis_id}/live-insights")
async def get_live_insights(analysis_id: str):
    results = analysis_service.get_results(analysis_id)
    if results is None:
        raise AnalysisNotFoundError(analysis_id)
    live = []
    for r in results[-10:]:
        for insight in (r.tactical_insights or [])[:2]:
            live.append({
                "timestamp": getattr(r, "timestamp", 0),
                "insight": insight,
                "priority": "medium",
            })
    return live


@router.get("/analysis/{analysis_id}/real-time-stream")
async def get_real_time_stream(analysis_id: str):
    status = analysis_service.get_status(analysis_id)
    if not status:
        raise AnalysisNotFoundError(analysis_id)
    return {
        "analysis_id": analysis_id,
        "status": status.get("status", "unknown"),
        "progress": status.get("progress", 0),
        "current_frame": status.get("current_frame"),
        "stream_active": status.get("status") == "processing",
    }


@router.get("/analysis/{analysis_id}/all-data")
async def get_all_data(analysis_id: str):
    results = analysis_service.get_results(analysis_id)
    status = analysis_service.get_status(analysis_id)
    if results is None and not status:
        raise AnalysisNotFoundError(analysis_id)
    summary = analysis_service._generate_summary(results) if results else {}
    return {
        "analysis_id": analysis_id,
        "status": status,
        "results": results,
        "summary": summary,
    }


@router.get("/api/analysis/{analysis_id}")
async def get_frontend_analysis(analysis_id: str):
    results = analysis_service.get_results(analysis_id)
    if results is None:
        status = analysis_service.get_status(analysis_id)
        if status:
            raise HTTPException(status_code=400, detail="Analysis not completed yet")
        raise AnalysisNotFoundError(analysis_id)
    summary = analysis_service._generate_summary(results)
    basic = build_basic_view(analysis_id, results, summary)
    return {"analysis_id": analysis_id, "data": basic}


@router.get("/analysis/{analysis_id}/substitutions/suggest")
async def suggest_substitutions(
    analysis_id: str,
    minute: int = 60,
    score_home: int = 0,
    score_away: int = 0,
):
    """
    Suggest substitutions based on tactical analysis.

    Uses pressing intensity, xG trend, and match state. Falls back to
    basic-analysis heuristics when ML player tracking is unavailable.
    """
    results = analysis_service.get_results(analysis_id)
    if results is None:
        raise AnalysisNotFoundError(analysis_id)
    summary = analysis_service._generate_summary(results)
    basic = build_basic_view(analysis_id, results, summary)
    events = summary.get("events_detected", {})
    pressing = basic.get("pressing_intensity", {})
    xg = basic.get("expected_goals", {})
    fatigue_factor = min(1.0, len(results) / 100)
    team1_press = float(pressing.get("team1_pressing", 0))
    team2_press = float(pressing.get("team2_pressing", 0))
    home_xg = float(xg.get("team1", xg.get("home", 0)))
    away_xg = float(xg.get("team2", xg.get("away", 0)))
    source = "basic_analysis" if not analysis_service.modules_available else "analysis"

    suggestions = []
    if team1_press > 0.65 or events.get("pressing", 0) > events.get("defensive_recovery", 0):
        suggestions.append({
            "minute": minute,
            "team": "home",
            "out": "high_pressing_midfielder",
            "in": "fresh_presser",
            "reason": f"Home pressing intensity {team1_press:.0%} — refresh press triggers.",
            "confidence": round(0.6 + fatigue_factor * 0.2, 2),
            "tactical_impact": "Maintain gegenpress without drop in intensity",
        })
    if team2_press > 0.65:
        suggestions.append({
            "minute": minute,
            "team": "away",
            "out": "fatigued_wide_player",
            "in": "defensive_winger",
            "reason": f"Away pressing load {team2_press:.0%} — stabilize wide areas.",
            "confidence": round(0.58 + fatigue_factor * 0.15, 2),
            "tactical_impact": "Reduce transition exposure on the flank",
        })
    if score_home < score_away and home_xg < away_xg:
        suggestions.append({
            "minute": minute,
            "team": "home",
            "out": "holding_midfielder",
            "in": "attacking_midfielder",
            "reason": f"Chasing game (xG {home_xg:.1f} vs {away_xg:.1f}) — add creative threat.",
            "confidence": 0.75,
            "tactical_impact": "Increase final-third entries",
        })
    elif score_home > score_away and minute >= 70:
        suggestions.append({
            "minute": minute,
            "team": "home",
            "out": "advanced_forward",
            "in": "additional_midfielder",
            "reason": "Protecting lead — add midfield control.",
            "confidence": 0.68,
            "tactical_impact": "Improve game management and rest defense",
        })
    if not suggestions:
        suggestions.append({
            "minute": minute,
            "team": "home",
            "out": "wide_attacker",
            "in": "impact_substitute",
            "reason": "Balanced match state — wide refresh for final third.",
            "confidence": 0.55,
            "tactical_impact": "Unlock low block with fresh width",
        })

    return {
        "analysis_id": analysis_id,
        "suggestions": suggestions,
        "score": {"home": score_home, "away": score_away},
        "context": {
            "minute": minute,
            "home_xg": round(home_xg, 2),
            "away_xg": round(away_xg, 2),
            "home_pressing": round(team1_press, 2),
            "away_pressing": round(team2_press, 2),
        },
        "source": source,
        "degraded_mode": not analysis_service.modules_available,
    }
