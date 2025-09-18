"""
Simulation Models
================

Pydantic models for the Tactical Evolution Simulator API endpoints.
These models define the data structures used for simulation requests,
responses, and real-time communication.
"""

from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Any, Union
from datetime import datetime
from enum import Enum

# Enums
class SimulationDepth(str, Enum):
    QUICK = "quick"
    STANDARD = "standard"
    FULL = "full"

class AnalysisType(str, Enum):
    COUNTERFACTUAL = "counterfactual"
    SENSITIVITY = "sensitivity"
    CAUSAL_INFERENCE = "causal_inference"
    TACTICAL_OPTIMIZATION = "tactical_optimization"
    HISTORICAL_LEARNING = "historical_learning"

class AdviceType(str, Enum):
    FORMATION_CHANGE = "formation_change"
    SUBSTITUTION = "substitution"
    PRESSING_ADJUSTMENT = "pressing_adjustment"
    POSITIONING_CHANGE = "positioning_change"
    SET_PIECE_STRATEGY = "set_piece_strategy"
    TRANSITION_SPEED = "transition_speed"
    DEFENSIVE_LINE = "defensive_line"
    ATTACKING_WIDTH = "attacking_width"
    MOMENTUM_MANAGEMENT = "momentum_management"
    TIME_MANAGEMENT = "time_management"

class AdvicePriority(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"

class TacticalModificationType(str, Enum):
    FORMATION_CHANGE = "formation_change"
    SUBSTITUTION = "substitution"
    PRESSING_ADJUSTMENT = "pressing_adjustment"
    POSITIONING_CHANGE = "positioning_change"
    SET_PIECE_ROUTINE = "set_piece_routine"
    TRANSITION_SPEED = "transition_speed"
    DEFENSIVE_LINE = "defensive_line"
    ATTACKING_WIDTH = "attacking_width"

# Base Models
class TacticalModification(BaseModel):
    type: TacticalModificationType
    team: Optional[str] = None
    parameters: Dict[str, Any] = Field(default_factory=dict)
    reasoning: Optional[str] = None

class TacticalScenario(BaseModel):
    scenario_id: str
    name: str
    description: str
    modifications: List[TacticalModification]
    context: Dict[str, Any] = Field(default_factory=dict)
    expected_outcome: Optional[str] = None
    confidence_level: float = 0.0
    created_at: datetime = Field(default_factory=datetime.now)

class MatchContext(BaseModel):
    match_id: str
    minute: int
    score: Dict[str, int] = Field(default_factory=lambda: {"team1": 0, "team2": 0})
    possession: Dict[str, float] = Field(default_factory=lambda: {"team1": 0.5, "team2": 0.5})
    formations: Dict[str, str] = Field(default_factory=lambda: {"team1": "4-4-2", "team2": "4-4-2"})
    momentum: Dict[str, float] = Field(default_factory=lambda: {"team1": 0.5, "team2": 0.5})
    recent_events: List[Dict[str, Any]] = Field(default_factory=list)
    tactical_phase: str = "first_half"
    player_fatigue: Dict[str, float] = Field(default_factory=lambda: {"team1": 0.0, "team2": 0.0})
    weather_conditions: Optional[Dict[str, Any]] = None
    crowd_factor: float = 0.5

class PlayerPosition(BaseModel):
    x: float
    y: float

class MatchEvent(BaseModel):
    type: str
    minute: int
    team: str
    player: Optional[str] = None
    position: Optional[PlayerPosition] = None
    description: Optional[str] = None
    impact: Optional[str] = None

class KeyMoment(BaseModel):
    minute: int
    type: str
    team: str
    description: str
    impact: str
    scorer: Optional[str] = None
    assist: Optional[str] = None

class TacticalEvolution(BaseModel):
    minute: int
    possession: Dict[str, float]
    score: Dict[str, int]
    phase: str

class PlayerPerformance(BaseModel):
    player_id: str
    team: str
    goals: int = 0
    assists: int = 0
    events: int = 0
    performance_score: float = 0.0

class TacticalEffectiveness(BaseModel):
    formation_effectiveness: Dict[str, float] = Field(default_factory=dict)
    pressing_effectiveness: Dict[str, float] = Field(default_factory=dict)
    attacking_effectiveness: Dict[str, float] = Field(default_factory=dict)
    defensive_effectiveness: Dict[str, float] = Field(default_factory=dict)

class MatchOutcome(BaseModel):
    final_score: Dict[str, int]
    possession: Dict[str, float]
    key_events: List[MatchEvent] = Field(default_factory=list)
    tactical_changes: List[Dict[str, Any]] = Field(default_factory=list)

class SimulationResult(BaseModel):
    simulation_id: str
    scenario: TacticalScenario
    match_outcome: MatchOutcome
    tactical_effectiveness: TacticalEffectiveness
    player_performance: Dict[str, PlayerPerformance] = Field(default_factory=dict)
    key_moments: List[KeyMoment] = Field(default_factory=list)
    tactical_evolution: List[TacticalEvolution] = Field(default_factory=list)
    confidence_score: float
    simulation_duration: float
    created_at: datetime = Field(default_factory=datetime.now)

class TacticalAdvice(BaseModel):
    advice_id: str
    match_id: str
    minute: int
    advice_type: AdviceType
    priority: AdvicePriority
    title: str
    description: str
    reasoning: str
    expected_impact: float
    confidence: float
    urgency_minutes: int
    alternatives: List[Dict[str, Any]] = Field(default_factory=list)
    supporting_data: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.now)

class CriticalMoment(BaseModel):
    moment_id: str
    match_id: str
    minute: int
    moment_type: str
    original_action: Dict[str, Any]
    alternative_actions: List[Dict[str, Any]] = Field(default_factory=list)
    impact_scores: Dict[str, float] = Field(default_factory=dict)
    optimal_action: Optional[Dict[str, Any]] = None
    learning_value: float = 0.0

class CausalFactor(BaseModel):
    moment_id: str
    minute: int
    type: str
    original_action: Dict[str, Any]
    optimal_action: Optional[Dict[str, Any]] = None
    impact_score: float
    causal_strength: float

class ImpactAnalysis(BaseModel):
    score_impact: Dict[str, Dict[str, int]] = Field(default_factory=dict)
    possession_impact: Dict[str, Dict[str, float]] = Field(default_factory=dict)
    effectiveness_impact: Dict[str, Dict[str, float]] = Field(default_factory=dict)
    overall_impact: Dict[str, float] = Field(default_factory=dict)

class CounterfactualOutcome(BaseModel):
    average_score: Dict[str, int]
    average_confidence: float
    scenario_count: int
    best_scenario: str

class CounterfactualResult(BaseModel):
    analysis_id: str
    original_outcome: MatchOutcome
    counterfactual_outcome: CounterfactualOutcome
    impact_analysis: ImpactAnalysis
    causal_factors: List[CausalFactor] = Field(default_factory=list)
    confidence_score: float
    learning_insights: List[str] = Field(default_factory=list)
    tactical_recommendations: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.now)

# Request Models
class CreateScenarioRequest(BaseModel):
    name: str = Field(..., description="Name of the tactical scenario")
    description: str = Field(..., description="Description of the scenario")
    modifications: List[TacticalModification] = Field(..., description="List of tactical modifications")
    context: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional context")

class SimulateMatchRequest(BaseModel):
    scenario_id: str = Field(..., description="ID of the scenario to simulate")
    base_match_data: Dict[str, Any] = Field(..., description="Base match data to modify")
    simulation_depth: SimulationDepth = Field(default=SimulationDepth.STANDARD, description="Simulation depth")

class WhatIfAnalysisRequest(BaseModel):
    match_data: Dict[str, Any] = Field(..., description="Historical match data to analyze")
    analysis_type: AnalysisType = Field(default=AnalysisType.COUNTERFACTUAL, description="Type of analysis to perform")

class StartAdviceSessionRequest(BaseModel):
    match_id: str = Field(..., description="ID of the match")
    initial_context: MatchContext = Field(..., description="Initial match context")

class UpdateContextRequest(BaseModel):
    minute: int = Field(..., description="Current minute")
    score: Dict[str, int] = Field(..., description="Current score")
    possession: Dict[str, float] = Field(..., description="Current possession")
    formations: Dict[str, str] = Field(..., description="Current formations")
    momentum: Dict[str, float] = Field(..., description="Current momentum")
    recent_events: List[Dict[str, Any]] = Field(default_factory=list, description="Recent events")
    tactical_phase: str = Field(default="first_half", description="Current tactical phase")
    player_fatigue: Dict[str, float] = Field(default_factory=lambda: {"team1": 0.0, "team2": 0.0}, description="Player fatigue levels")
    weather_conditions: Optional[Dict[str, Any]] = Field(None, description="Weather conditions")
    crowd_factor: float = Field(default=0.5, description="Crowd factor")

class CompareScenariosRequest(BaseModel):
    scenario_ids: List[str] = Field(..., description="List of scenario IDs to compare")

class ExportDataRequest(BaseModel):
    format: str = Field(default="json", description="Export format (json, csv)")

# Response Models
class ScenarioResponse(BaseModel):
    scenario_id: str
    name: str
    description: str
    modifications: List[TacticalModification]
    context: Dict[str, Any]
    created_at: str
    message: str

class SimulationStatusResponse(BaseModel):
    simulation_id: str
    status: str
    progress: Optional[int] = None
    message: str

class SimulationResultResponse(BaseModel):
    simulation_id: str
    scenario: Dict[str, Any]
    match_outcome: MatchOutcome
    tactical_effectiveness: TacticalEffectiveness
    player_performance: Dict[str, PlayerPerformance]
    key_moments: List[KeyMoment]
    tactical_evolution: List[TacticalEvolution]
    confidence_score: float
    simulation_duration: float
    created_at: str

class WhatIfResultResponse(BaseModel):
    analysis_id: str
    original_outcome: MatchOutcome
    counterfactual_outcome: CounterfactualOutcome
    impact_analysis: ImpactAnalysis
    causal_factors: List[CausalFactor]
    learning_insights: List[str]
    tactical_recommendations: List[str]
    confidence_score: float
    created_at: str

class AdviceSessionResponse(BaseModel):
    session_id: str
    match_id: str
    status: str
    message: str

class CurrentAdviceResponse(BaseModel):
    match_id: str
    active_advice: List[TacticalAdvice]
    count: int
    message: str

class AdviceHistoryResponse(BaseModel):
    match_id: str
    advice_history: List[TacticalAdvice]
    total_advice: int
    message: str

class AdviceStatisticsResponse(BaseModel):
    match_id: str
    statistics: Dict[str, Any]
    message: str

class ScenarioComparisonResponse(BaseModel):
    scenario_ids: List[str]
    comparison: Dict[str, Any]
    message: str

class SimulationHistoryResponse(BaseModel):
    simulation_history: List[Dict[str, Any]]
    total_simulations: int
    message: str

class KnowledgeBaseResponse(BaseModel):
    knowledge_base: Dict[str, Any]
    message: str

class ExportResponse(BaseModel):
    simulation_id: Optional[str] = None
    analysis_id: Optional[str] = None
    format: str
    data: str
    message: str

class HealthCheckResponse(BaseModel):
    status: str
    services: Dict[str, str]
    active_simulations: int
    active_advice_sessions: int
    cached_results: int
    timestamp: str

# WebSocket Models
class WebSocketMessage(BaseModel):
    type: str
    match_id: str
    data: Dict[str, Any]
    timestamp: str

class AdviceUpdateMessage(WebSocketMessage):
    type: str = "advice_update"
    advice: List[TacticalAdvice]

class ContextUpdateMessage(WebSocketMessage):
    type: str = "context_update"
    context: MatchContext

class SimulationUpdateMessage(WebSocketMessage):
    type: str = "simulation_update"
    simulation_id: str
    progress: int
    status: str

# Error Models
class ErrorResponse(BaseModel):
    error: str
    detail: str
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())

class ValidationErrorResponse(BaseModel):
    error: str = "Validation Error"
    details: List[Dict[str, Any]]
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())
