try:
    from pydantic import BaseModel
except ImportError:
    # Fallback for when pydantic is not installed
    class BaseModel:
        def __init__(self, **kwargs):
            for key, value in kwargs.items():
                setattr(self, key, value)
        
        def dict(self):
            return {k: v for k, v in self.__dict__.items() if not k.startswith('_')}

from typing import List, Dict, Optional, Any

class PlayerPosition(BaseModel):
    x: float
    y: float

class Formation(BaseModel):
    team1: str
    team2: str

class TacticalEvent(BaseModel):
    type: str
    timestamp: int
    position: Optional[PlayerPosition] = None
    team: Optional[str] = None
    intensity: Optional[int] = None
    phase: Optional[str] = None
    movement: Optional[float] = None
    player_position: Optional[PlayerPosition] = None
    offside_line: Optional[float] = None

class Positioning(BaseModel):
    compactness: float
    width: float
    depth: float
    ball_attraction: float

class AnalysisResult(BaseModel):
    timestamp: int
    formations: Optional[Formation] = None
    events: List[TacticalEvent]
    positioning: Optional[Positioning] = None
    tactical_insights: List[str]

class MatchSummary(BaseModel):
    total_frames_analyzed: int
    events_detected: Dict[str, int]
    average_positioning: Dict[str, float]
    formation_frequency: Dict[str, int]
    tactical_phases: Dict[str, float]

class VideoUploadResponse(BaseModel):
    analysis_id: str
    message: str

class AnalysisStatus(BaseModel):
    analysis_id: str
    status: str  # "processing", "completed", "failed"
    progress: int  # 0-100
    current_frame: Optional[int] = None
    total_frames: Optional[int] = None

# New advanced analysis models
class HeatmapData(BaseModel):
    team: str
    data: Dict[str, int]  # Grid coordinates to intensity
    danger_zones: List[Dict[str, Any]]

class PassNetwork(BaseModel):
    team: str
    pass_accuracy: float
    key_passers: List[Dict[str, Any]]
    pass_distribution: Dict[str, int]

class AttackAnalysis(BaseModel):
    team: str
    total_attacks: int
    scoring_chances: int
    chance_conversion_rate: float
    avg_danger_level: float
    most_common_pattern: str
    recent_chances: List[Dict[str, Any]]

class DefenseAnalysis(BaseModel):
    team: str
    defensive_line_position: float
    defensive_width: float
    pressure_intensity: float
    pressing_frequency: float
    defensive_shape: str

class TacticalInsights(BaseModel):
    tactical_styles: Dict[str, Dict[str, Any]]
    momentum_analysis: Dict[str, Dict[str, Any]]
    key_battles: List[Dict[str, Any]]
    tactical_adjustments: Dict[str, List[Dict[str, Any]]]
    match_narrative: str
    predictions: List[Dict[str, Any]]

class ComprehensiveAnalysis(BaseModel):
    analysis_id: str
    basic_analysis: List[AnalysisResult]
    heatmaps: Dict[str, HeatmapData]
    pass_networks: Dict[str, PassNetwork]
    attack_analysis: Dict[str, AttackAnalysis]
    defense_analysis: Dict[str, DefenseAnalysis]
    tactical_insights: TacticalInsights
    performance_metrics: Dict[str, Dict[str, float]]

class PlayerTracking(BaseModel):
    player_id: int
    team: str
    positions: List[PlayerPosition]
    distance_covered: float
    average_speed: float
    heat_zones: List[Dict[str, Any]]

class LiveAnalysis(BaseModel):
    timestamp: int
    current_phase: str  # "attacking", "defending", "transitional"
    possession_team: str
    formation_snapshot: Dict[str, str]
    immediate_threats: List[str]
    tactical_suggestions: List[str]
