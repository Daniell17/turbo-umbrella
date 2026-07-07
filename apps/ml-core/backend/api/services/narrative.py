"""
Tactical Narrative Engine - LLM-based tactical analysis narrative generator
"""
import os
import logging
import json
from typing import Dict, Any, Optional, List
from datetime import datetime

logger = logging.getLogger(__name__)

TACTICAL_REASONING_ENABLED = os.getenv("TACTICAL_REASONING_ENABLED", "true").lower() == "true"
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")

_narrative_cache: Dict[str, Dict] = {}


def _build_prompt(summary: Dict[str, Any]) -> str:
    return f"""You are an elite football tactical analyst. Analyze the following match data and produce a structured tactical narrative. Be concise, metric-backed, and avoid fluff.

Match Data:
- Total frames analyzed: {summary.get('total_frames_analyzed', 0)}
- Events detected: {json.dumps(summary.get('events_detected', {}))}
- Average positioning: {json.dumps(summary.get('average_positioning', {}))}
- Formation frequency: {json.dumps(summary.get('formation_frequency', {}))}
- Tactical phases: {json.dumps(summary.get('tactical_phases', {}))}

Produce a JSON response with this exact structure:
{{
  "sections": [
    {{"title": "Defensive Organization", "content": "...", "metrics": {{}}}},
    {{"title": "Build-up Structure", "content": "...", "metrics": {{}}}},
    {{"title": "Pressing Patterns", "content": "...", "metrics": {{}}}},
    {{"title": "Transition Behavior", "content": "...", "metrics": {{}}}},
    {{"title": "Structural Weaknesses", "content": "...", "metrics": {{}}}}
  ]
}}"""


async def generate_narrative(analysis_id: str, summary: Dict[str, Any]) -> Dict[str, Any]:
    if analysis_id in _narrative_cache:
        return _narrative_cache[analysis_id]

    sections = _generate_template_narrative(summary)

    if TACTICAL_REASONING_ENABLED and OPENAI_API_KEY:
        try:
            import httpx
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{OPENAI_BASE_URL}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {OPENAI_API_KEY}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                        "messages": [
                            {"role": "system", "content": "You are an elite football tactical analyst. Respond only with valid JSON."},
                            {"role": "user", "content": _build_prompt(summary)},
                        ],
                        "temperature": 0.3,
                        "max_tokens": 2000,
                    },
                )
                if response.status_code == 200:
                    data = response.json()
                    content = data["choices"][0]["message"]["content"]
                    content = content.strip()
                    if content.startswith("```"):
                        content = content.split("\n", 1)[1].rsplit("```", 1)[0]
                    parsed = json.loads(content)
                    sections = parsed.get("sections", sections)
        except Exception as e:
            logger.warning(f"LLM narrative generation failed, using template: {e}")

    result = {
        "analysis_id": analysis_id,
        "sections": sections,
        "generated_at": datetime.utcnow().isoformat(),
        "model_used": "gpt-4o-mini" if OPENAI_API_KEY else "template",
    }
    _narrative_cache[analysis_id] = result
    return result


def _generate_template_narrative(summary: Dict[str, Any]) -> List[Dict[str, Any]]:
    avg = summary.get("average_positioning", {})
    events = summary.get("events_detected", {})
    formations = summary.get("formation_frequency", {})

    primary_formation = max(formations, key=formations.get) if formations else "Unknown"
    compactness = avg.get("compactness", 0.5)
    width = avg.get("width", 0.5)
    depth = avg.get("depth", 0.5)

    compact_desc = "highly compact" if compactness > 0.7 else ("moderately compact" if compactness > 0.4 else "stretched")
    width_desc = "wide" if width > 0.6 else ("moderate" if width > 0.3 else "narrow")

    return [
        {
            "title": "Defensive Organization",
            "content": f"The team maintained a {compact_desc} defensive shape with a compactness index of {compactness:.2f}. "
                       f"Defensive depth averaged {depth:.2f}, indicating {'deep sitting' if depth < 0.4 else 'a mid-block approach' if depth < 0.6 else 'a high defensive line'}.",
            "metrics": {"compactness": compactness, "depth": depth},
        },
        {
            "title": "Build-up Structure",
            "content": f"Build-up play primarily used a {primary_formation} formation with {width_desc} positioning (width index: {width:.2f}). "
                       f"Ball attraction index of {avg.get('ball_attraction', 0.5):.2f} suggests {'ball-oriented' if avg.get('ball_attraction', 0.5) > 0.6 else 'positional'} build-up patterns.",
            "metrics": {"formation": primary_formation, "width": width, "ball_attraction": avg.get("ball_attraction", 0.5)},
        },
        {
            "title": "Pressing Patterns",
            "content": f"Pressing intensity was {'high' if compactness > 0.65 else 'moderate' if compactness > 0.4 else 'low'}. "
                       f"{events.get('high_regain', 0)} high regains were detected, indicating {'aggressive' if events.get('high_regain', 0) > 3 else 'measured'} counter-pressing.",
            "metrics": {"high_regains": events.get("high_regain", 0), "pressing_events": events.get("pressing", 0)},
        },
        {
            "title": "Transition Behavior",
            "content": f"The team recorded {events.get('switch_of_play', 0)} switches of play and {events.get('line_break', 0)} line-breaking actions. "
                       f"This suggests a {'direct' if events.get('line_break', 0) > 5 else 'patient'} transition approach.",
            "metrics": {"switches": events.get("switch_of_play", 0), "line_breaks": events.get("line_break", 0)},
        },
        {
            "title": "Structural Weaknesses",
            "content": f"{'Wide positioning may create half-space vulnerabilities.' if width > 0.6 else ''} "
                       f"{'Low compactness exposes gaps between lines.' if compactness < 0.4 else ''} "
                       f"{'High line leaves space behind for counter-attacks.' if depth > 0.6 else ''}"
                       f"{'No major structural weaknesses identified.' if compactness >= 0.4 and width <= 0.6 and depth <= 0.6 else ''}",
            "metrics": {"overloads_detected": events.get("overload", 0)},
        },
    ]
