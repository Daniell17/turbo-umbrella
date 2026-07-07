from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
import logging
import json
import csv
import io
from datetime import datetime

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/export", tags=["export"])


@router.post("/analysis/{analysis_id}")
async def export_analysis(analysis_id: str, data: dict = {}):
    from backend.api.services.analysis import analysis_service

    fmt = data.get("format", "csv")
    results = analysis_service.get_results(analysis_id)
    if results is None:
        raise HTTPException(status_code=404, detail="Analysis not found or not completed")

    summary = analysis_service._generate_summary(results)

    if fmt == "csv":
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["timestamp", "formation_team1", "formation_team2", "compactness", "width", "depth", "event_types"])
        for r in results:
            f = r.formations
            t1 = getattr(f, "team1", "unknown") if f and not isinstance(f, dict) else (f.get("team1", "unknown") if isinstance(f, dict) else "unknown")
            t2 = getattr(f, "team2", "unknown") if f and not isinstance(f, dict) else (f.get("team2", "unknown") if isinstance(f, dict) else "unknown")
            p = r.positioning
            c = getattr(p, "compactness", 0) if p else 0
            w = getattr(p, "width", 0) if p else 0
            d = getattr(p, "depth", 0) if p else 0
            evts = ";".join(getattr(e, "type", e.get("type", "")) if isinstance(e, dict) else getattr(e, "type", "") for e in (r.events or []))
            writer.writerow([getattr(r, "timestamp", 0), t1, t2, c, w, d, evts])

        output.seek(0)
        return StreamingResponse(
            output,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=analysis_{analysis_id}.csv"},
        )

    elif fmt == "json":
        report = {
            "analysis_id": analysis_id,
            "generated_at": datetime.utcnow().isoformat(),
            "summary": summary,
            "frames": len(results),
        }
        return report

    else:
        report = {
            "analysis_id": analysis_id,
            "generated_at": datetime.utcnow().isoformat(),
            "format": "pdf_placeholder",
            "summary": summary,
            "message": "PDF generation requires reportlab/weasyprint. This is the report data.",
        }
        return report


@router.get("/analysis/{analysis_id}/clips")
async def get_clip_timestamps(analysis_id: str):
    from backend.api.services.analysis import analysis_service

    results = analysis_service.get_results(analysis_id)
    if results is None:
        raise HTTPException(status_code=404, detail="Analysis not found")

    clips = []
    for r in results:
        for ev in (r.events or []):
            ev_type = getattr(ev, "type", "") if not isinstance(ev, dict) else ev.get("type", "")
            if ev_type in ("high_regain", "line_break", "overload", "switch_of_play", "counter_attack", "pressing"):
                ts = getattr(ev, "timestamp", 0) if not isinstance(ev, dict) else ev.get("timestamp", 0)
                clips.append({"timestamp": ts, "label": ev_type.replace("_", " ").title(), "type": ev_type})

    return {"analysis_id": analysis_id, "clips": clips}
