from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional

@dataclass
class TacticalMetrics:
    """Comprehensive tactical metrics for a frame"""
    compactness: float
    width: float
    depth: float
    ball_attraction: float
    vertical_balance: float
    horizontal_balance: float
    pressure_intensity: float
    space_control: float
    transition_readiness: float
    defensive_line_height: float
    attacking_line_depth: float
    midfield_density: float
    wing_utilization: float
    center_control: float
    tempo: float
    confidence: float = 0.0

@dataclass
class TacticalInsight:
    """Structured tactical insight"""
    type: str
    priority: str  # 'high', 'medium', 'low'
    description: str
    confidence: float
    supporting_data: Dict[str, Any]
    timestamp: float
