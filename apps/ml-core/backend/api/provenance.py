"""
Analysis provenance helpers — mock gating and result metadata.
"""
import os
from typing import Any, Dict, Optional


MODEL_VERSION = os.environ.get("ML_MODEL_VERSION", "ml-core-dev")


def mock_analysis_allowed() -> bool:
    """
    Fail hard when NODE_ENV=production, or when ALLOW_MOCK_ANALYSIS is not true.

    In non-production, default ALLOW_MOCK_ANALYSIS to true so local/dev still works,
    but every mock result must carry provenance (degraded/mock flags).
    """
    if os.environ.get("NODE_ENV") == "production":
        return False
    allow = os.environ.get("ALLOW_MOCK_ANALYSIS", "true")
    return allow.lower() == "true"


def require_mock_allowed(context: str = "mock analysis") -> None:
    """Raise RuntimeError if mock analysis is not permitted."""
    if not mock_analysis_allowed():
        raise RuntimeError(
            f"{context} is disabled: set ALLOW_MOCK_ANALYSIS=true for non-production "
            "fallback, or ensure YOLO/analysis modules are available. "
            "Mock results are never allowed when NODE_ENV=production."
        )


def modules_available_map(analysis_modules: bool) -> Dict[str, bool]:
    return {
        "analysis": analysis_modules,
        "detector": analysis_modules,
        "tracker": analysis_modules,
        "field_analyzer": analysis_modules,
        "formation_analyzer": analysis_modules,
        "event_detector": analysis_modules,
        "tactical_analyzer": analysis_modules,
    }


def build_provenance(
    *,
    modules_available: bool,
    mock: bool = False,
    confidence: Optional[float] = None,
    model_version: Optional[str] = None,
) -> Dict[str, Any]:
    """Standard provenance fields attached to analysis result payloads."""
    degraded = mock or not modules_available
    if confidence is None:
        confidence = 0.15 if mock else (0.75 if modules_available else 0.35)
    return {
        "degraded": degraded,
        "mock": mock,
        "modelVersion": model_version or MODEL_VERSION,
        "confidence": confidence,
        "modules_available": modules_available_map(modules_available and not mock),
    }
