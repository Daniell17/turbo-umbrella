from pydantic import BaseModel
from typing import List, Dict, Optional, Any

class PlayerPosition(BaseModel):
    x: float
    y: float

class Formation(BaseModel):
    team1: str
    team2: str

class TacticalEvent(BaseModel):
    type: str
    timestamp: float
    position: Optional[PlayerPosition] = None
    team: Optional[str] = None
    intensity: Optional[float] = None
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
    timestamp: float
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


# ─── Layer 2: Stats DTOs ───────────────────────────────────────────

class SimpleStatsView(BaseModel):
    """Simple Stats (Casual / Fans) - understand the game in 60 seconds"""
    analysis_id: str
    formation: Optional[str] = None
    possession_pct: Optional[Dict[str, float]] = None
    heatmap: Optional[Dict[str, Any]] = None
    pressing_intensity: str = "Medium"  # Low / Medium / High
    compactness_label: str = "Normal"  # Compact / Normal / Stretched
    tactical_summary: str = ""

class ZoneOccupation(BaseModel):
    zone_id: str
    zone_name: str
    team1_count: float
    team2_count: float

class FormationChange(BaseModel):
    minute: float
    formation: str
    confidence: float = 0.0

class PhaseMetric(BaseModel):
    phase: str
    duration_pct: float
    metrics: Dict[str, float]

class AdvancedStatsView(BaseModel):
    """Advanced Stats (Analyst-friendly)"""
    analysis_id: str
    compactness_index: float = 0.0
    line_spacing: Dict[str, float] = {}
    phase_metrics: List[PhaseMetric] = []
    zone_occupation: List[ZoneOccupation] = []
    formation_timeline: List[FormationChange] = []
    radar_metrics: Dict[str, float] = {}
    pressing_recoveries: int = 0
    build_up_width_pct: float = 0.0

class MatchIntelligence(BaseModel):
    """Match Intelligence Panel data"""
    analysis_id: str
    tactical_shifts: List[Dict[str, Any]] = []
    formation_morph: List[FormationChange] = []
    pressing_trigger_map: List[Dict[str, Any]] = []
    vulnerability_zones: List[Dict[str, Any]] = []
    momentum_timeline: List[Dict[str, float]] = []

class TimelineSegment(BaseModel):
    """Per-minute/segment state for interactive replay"""
    minute: float
    formation_home: str = "unknown"
    formation_away: str = "unknown"
    defensive_shape: Optional[List[Dict[str, float]]] = None
    offensive_shape: Optional[List[Dict[str, float]]] = None
    overload_zones: List[Dict[str, Any]] = []
    events: List[Dict[str, Any]] = []
    phase: str = "unknown"

class NarrativeSection(BaseModel):
    title: str
    content: str
    metrics: Dict[str, Any] = {}

class TacticalNarrative(BaseModel):
    """LLM-generated tactical narrative"""
    analysis_id: str
    sections: List[NarrativeSection] = []
    generated_at: Optional[str] = None
    model_used: Optional[str] = None

class ArchiveMatch(BaseModel):
    """Archived match metadata. Field names aligned with frontend types/api.ts ArchiveMatch."""
    match_id: str
    competition: str = ""
    date: str = ""
    home_team: str = ""
    away_team: str = ""
    score: Optional[str] = None
    style_archetype: str = ""
    pressing_intensity: str = ""
    formation_type: str = ""
    analysis_id: Optional[str] = None
    dna_summary: Optional[Dict[str, Any]] = None
    strengths: List[str] = []
    weaknesses: List[str] = []


class ArchiveListResponse(BaseModel):
    """Response for GET /archive/matches. Aligned with frontend ArchiveMatchesResponse."""
    matches: List[ArchiveMatch]
    total: int


class TeamDNAVector(BaseModel):
    """Team DNA vector"""
    team_id: str
    team_name: str = ""
    vector: Dict[str, float] = {}
    archetype: str = ""
    summary: str = ""
    cluster_id: Optional[int] = None

class CompatibilityResult(BaseModel):
    """Opponent compatibility analysis"""
    team_a: str
    team_b: str
    compatibility_score: float = 0.0
    zone_conflicts: List[Dict[str, Any]] = []
    overload_zones: List[Dict[str, Any]] = []
    press_resistance_index: float = 0.0
    mismatch_alerts: List[str] = []

class SimulationRequest(BaseModel):
    """What-If simulation input"""
    defensive_line_height: float = 0.5
    press_intensity: float = 0.5
    formation: str = "4-4-2"
    base_match_state: Optional[Dict[str, Any]] = None

class SimulationResponse(BaseModel):
    """What-If simulation output"""
    simulation_id: str
    compactness: float = 0.0
    vulnerability: float = 0.0
    transition_exposure: float = 0.0
    outcome: Dict[str, Any] = {}
    recommendations: List[str] = []

class ExportRequest(BaseModel):
    format: str = "pdf"  # pdf | csv

class ExportResponse(BaseModel):
    download_url: str
    format: str
    generated_at: str
