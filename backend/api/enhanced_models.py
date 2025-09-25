from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Any, Union
from datetime import datetime
from enum import Enum

class AnalysisType(str, Enum):
    """Types of analysis available"""
    BASIC = "basic"
    ADVANCED = "advanced"
    REAL_TIME = "real_time"
    PREDICTIVE = "predictive"
    COMPARATIVE = "comparative"

class PerformanceLevel(str, Enum):
    """Performance level classifications"""
    EXCELLENT = "excellent"
    GOOD = "good"
    AVERAGE = "average"
    BELOW_AVERAGE = "below_average"
    POOR = "poor"

class TacticalStyle(str, Enum):
    """Tactical style classifications"""
    POSSESSION_BASED = "possession_based"
    COUNTER_ATTACKING = "counter_attacking"
    PRESSING_GAME = "pressing_game"
    DIRECT_PLAY = "direct_play"
    PARKING_THE_BUS = "parking_the_bus"
    MIXED = "mixed"

class EventType(str, Enum):
    """Types of tactical events"""
    GOAL = "goal"
    SHOT = "shot"
    PASS = "pass"
    TACKLE = "tackle"
    PRESSING = "pressing"
    POSSESSION_CHANGE = "possession_change"
    FORMATION_CHANGE = "formation_change"
    SET_PIECE = "set_piece"
    TRANSITION = "transition"

class AdvancedAnalysis(BaseModel):
    """Comprehensive advanced analysis model"""
    analysis_id: str
    performance_metrics: Dict[str, Any]
    tactical_insights: Dict[str, Any]
    player_analysis: Dict[str, Any]
    team_comparison: Dict[str, Any]
    predictive_analysis: Dict[str, Any]
    heatmap_data: Dict[str, Any]
    pass_network_analysis: Dict[str, Any]
    pressing_intensity: Dict[str, Any]
    transition_analysis: Dict[str, Any]
    set_piece_analysis: Dict[str, Any]
    expected_goals: Dict[str, Any]
    momentum_analysis: Dict[str, Any]
    generated_at: datetime = Field(default_factory=datetime.now)

class PlayerMetrics(BaseModel):
    """Detailed player performance metrics"""
    player_id: str
    team: str
    position: Optional[str] = None
    jersey_number: Optional[int] = None
    
    # Physical metrics
    distance_covered: float = Field(description="Total distance covered in meters")
    average_speed: float = Field(description="Average speed in km/h")
    sprint_count: int = Field(description="Number of sprints")
    max_speed: float = Field(description="Maximum speed reached")
    
    # Technical metrics
    passes_completed: int = Field(description="Number of successful passes")
    passes_attempted: int = Field(description="Total passes attempted")
    pass_accuracy: float = Field(description="Pass accuracy percentage")
    shots_on_target: int = Field(description="Shots on target")
    shots_total: int = Field(description="Total shots attempted")
    tackles_won: int = Field(description="Successful tackles")
    interceptions: int = Field(description="Number of interceptions")
    
    # Tactical metrics
    average_position: Dict[str, float] = Field(description="Average position on field")
    movement_pattern: str = Field(description="Movement pattern classification")
    influence_score: float = Field(description="Player influence score (0-100)")
    work_rate: float = Field(description="Work rate score (0-100)")
    positional_discipline: float = Field(description="Positional discipline score")
    
    # Advanced metrics
    expected_goals_contributed: float = Field(description="Expected goals contributed")
    expected_assists: float = Field(description="Expected assists")
    pressure_intensity: float = Field(description="Pressure intensity score")
    defensive_actions: int = Field(description="Total defensive actions")
    attacking_actions: int = Field(description="Total attacking actions")
    
    # Performance classification
    overall_performance: PerformanceLevel = Field(description="Overall performance level")
    performance_score: float = Field(description="Overall performance score (0-100)")
    
    # Timestamps
    analysis_timestamp: datetime = Field(default_factory=datetime.now)

class TeamPerformance(BaseModel):
    """Comprehensive team performance analysis"""
    team_id: str
    team_name: Optional[str] = None
    
    # Possession metrics
    possession_percentage: float = Field(description="Possession percentage")
    possession_quality: float = Field(description="Quality of possession (0-100)")
    possession_zones: Dict[str, float] = Field(description="Possession by field zones")
    
    # Attacking metrics
    shots_on_target: int = Field(description="Shots on target")
    shots_total: int = Field(description="Total shots")
    shot_accuracy: float = Field(description="Shot accuracy percentage")
    expected_goals: float = Field(description="Expected goals (xG)")
    goals_scored: int = Field(description="Actual goals scored")
    attacking_efficiency: float = Field(description="Attacking efficiency score")
    
    # Defensive metrics
    tackles_won: int = Field(description="Successful tackles")
    interceptions: int = Field(description="Interceptions made")
    clearances: int = Field(description="Clearances made")
    defensive_actions: int = Field(description="Total defensive actions")
    defensive_efficiency: float = Field(description="Defensive efficiency score")
    
    # Passing metrics
    passes_completed: int = Field(description="Successful passes")
    passes_attempted: int = Field(description="Total passes attempted")
    pass_accuracy: float = Field(description="Pass accuracy percentage")
    key_passes: int = Field(description="Key passes made")
    pass_network_density: float = Field(description="Pass network density")
    
    # Pressing metrics
    pressing_intensity: float = Field(description="Pressing intensity score")
    pressing_triggers: int = Field(description="Number of pressing triggers")
    pressing_success_rate: float = Field(description="Pressing success rate")
    high_pressure_periods: int = Field(description="Number of high pressure periods")
    
    # Transition metrics
    transition_speed: float = Field(description="Transition speed score")
    counter_attacks: int = Field(description="Counter attacks attempted")
    counter_attack_success: float = Field(description="Counter attack success rate")
    
    # Set piece metrics
    set_pieces_won: int = Field(description="Set pieces won")
    set_piece_conversion: float = Field(description="Set piece conversion rate")
    corners_won: int = Field(description="Corners won")
    free_kicks_won: int = Field(description="Free kicks won")
    
    # Formation and tactical metrics
    formation_effectiveness: float = Field(description="Formation effectiveness score")
    tactical_coherence: float = Field(description="Tactical coherence score")
    playing_style: TacticalStyle = Field(description="Identified playing style")
    
    # Overall performance
    overall_performance: PerformanceLevel = Field(description="Overall performance level")
    performance_score: float = Field(description="Overall performance score (0-100)")
    
    # Analysis metadata
    analysis_timestamp: datetime = Field(default_factory=datetime.now)

class TacticalReport(BaseModel):
    """Comprehensive tactical analysis report"""
    report_id: str
    analysis_id: str
    generated_at: datetime = Field(default_factory=datetime.now)
    
    # Executive summary
    executive_summary: str = Field(description="Executive summary of the match")
    key_findings: List[str] = Field(description="Key tactical findings")
    match_outcome: str = Field(description="Match outcome analysis")
    
    # Tactical analysis
    formation_analysis: Dict[str, Any] = Field(description="Formation analysis")
    tactical_patterns: List[Dict[str, Any]] = Field(description="Identified tactical patterns")
    tactical_adaptations: List[Dict[str, Any]] = Field(description="Tactical adaptations made")
    
    # Performance analysis
    team_performance: Dict[str, TeamPerformance] = Field(description="Team performance analysis")
    individual_performances: Dict[str, PlayerMetrics] = Field(description="Individual player performances")
    
    # Key moments
    key_moments: List[Dict[str, Any]] = Field(description="Key moments in the match")
    momentum_shifts: List[Dict[str, Any]] = Field(description="Momentum shifts identified")
    
    # Insights and recommendations
    tactical_insights: List[str] = Field(description="Tactical insights")
    recommendations: List[Dict[str, Any]] = Field(description="Tactical recommendations")
    strengths_weaknesses: Dict[str, List[str]] = Field(description="Team strengths and weaknesses")
    
    # Statistics
    comprehensive_stats: Dict[str, Any] = Field(description="Comprehensive statistics")
    
    # Report metadata
    analysis_duration: float = Field(description="Analysis duration in seconds")
    confidence_score: float = Field(description="Analysis confidence score")

class MatchComparison(BaseModel):
    """Comparison between two matches"""
    comparison_id: str
    match1_id: str
    match2_id: str
    comparison_date: datetime = Field(default_factory=datetime.now)
    
    # Performance comparison
    performance_comparison: Dict[str, Dict[str, float]] = Field(description="Performance metrics comparison")
    tactical_comparison: Dict[str, Any] = Field(description="Tactical approach comparison")
    style_comparison: Dict[str, Any] = Field(description="Playing style comparison")
    
    # Statistical comparison
    statistical_differences: Dict[str, float] = Field(description="Statistical differences")
    improvement_areas: Dict[str, List[str]] = Field(description="Areas of improvement")
    
    # Similarities and differences
    similarities: List[str] = Field(description="Similar tactical elements")
    differences: List[str] = Field(description="Key tactical differences")
    
    # Comparative insights
    comparative_insights: List[str] = Field(description="Comparative insights")
    evolution_analysis: Dict[str, Any] = Field(description="Tactical evolution analysis")

class SeasonStats(BaseModel):
    """Season-long statistics for a team"""
    team_id: str
    season: str
    total_matches: int = Field(description="Total matches played")
    
    # Season performance
    wins: int = Field(description="Number of wins")
    draws: int = Field(description="Number of draws")
    losses: int = Field(description="Number of losses")
    points: int = Field(description="Total points")
    goals_for: int = Field(description="Goals scored")
    goals_against: int = Field(description="Goals conceded")
    goal_difference: int = Field(description="Goal difference")
    
    # Performance trends
    performance_trend: Dict[str, float] = Field(description="Performance trend over season")
    form_analysis: Dict[str, Any] = Field(description="Form analysis")
    
    # Tactical evolution
    tactical_evolution: List[Dict[str, Any]] = Field(description="Tactical evolution throughout season")
    formation_usage: Dict[str, int] = Field(description="Formation usage statistics")
    
    # Player statistics
    top_performers: List[Dict[str, Any]] = Field(description="Top performing players")
    player_development: Dict[str, Dict[str, float]] = Field(description="Player development tracking")
    
    # Advanced metrics
    expected_goals_season: float = Field(description="Season expected goals")
    possession_average: float = Field(description="Average possession percentage")
    pass_accuracy_season: float = Field(description="Season pass accuracy")
    
    # Analysis metadata
    last_updated: datetime = Field(default_factory=datetime.now)

class RealTimeInsights(BaseModel):
    """Real-time tactical insights"""
    insight_id: str
    analysis_id: str
    timestamp: datetime = Field(default_factory=datetime.now)
    
    # Current state
    current_formations: Dict[str, str] = Field(description="Current team formations")
    recent_events: List[Dict[str, Any]] = Field(description="Recent tactical events")
    performance_trend: str = Field(description="Current performance trend")
    
    # Tactical observations
    tactical_observations: List[str] = Field(description="Real-time tactical observations")
    momentum_indicator: float = Field(description="Current momentum indicator")
    
    # Predictive elements
    next_event_probability: Dict[str, float] = Field(description="Probability of next events")
    tactical_adjustments: List[str] = Field(description="Suggested tactical adjustments")
    
    # Live metrics
    live_metrics: Dict[str, float] = Field(description="Live performance metrics")
    pressure_map: Dict[str, Any] = Field(description="Current pressure map data")

class PredictiveAnalysis(BaseModel):
    """AI-powered predictive analysis"""
    prediction_id: str
    analysis_id: str
    prediction_timestamp: datetime = Field(default_factory=datetime.now)
    
    # Goal predictions
    next_goal_probability: Dict[str, float] = Field(description="Probability of next goal by team")
    goal_timing_prediction: Dict[str, Any] = Field(description="Predicted goal timing")
    
    # Match outcome predictions
    match_outcome_probability: Dict[str, float] = Field(description="Match outcome probabilities")
    confidence_level: float = Field(description="Prediction confidence level")
    
    # Tactical predictions
    tactical_changes_prediction: List[Dict[str, Any]] = Field(description="Predicted tactical changes")
    formation_adaptation_probability: Dict[str, float] = Field(description="Formation change probabilities")
    
    # Player performance predictions
    player_performance_prediction: Dict[str, Dict[str, float]] = Field(description="Player performance predictions")
    injury_risk_assessment: Dict[str, float] = Field(description="Player injury risk assessment")
    
    # Fatigue and momentum predictions
    fatigue_impact_prediction: Dict[str, float] = Field(description="Predicted fatigue impact")
    momentum_prediction: Dict[str, Any] = Field(description="Momentum predictions")
    
    # Model information
    model_version: str = Field(description="Prediction model version")
    model_accuracy: float = Field(description="Model accuracy score")
    factors_considered: List[str] = Field(description="Factors considered in prediction")

class HeatmapData(BaseModel):
    """Heatmap visualization data"""
    heatmap_id: str
    analysis_id: str
    heatmap_type: str = Field(description="Type of heatmap (player, team, pressure, etc.)")
    
    # Heatmap data
    coordinates: List[Dict[str, float]] = Field(description="Heatmap coordinates")
    intensity_values: List[float] = Field(description="Intensity values for each coordinate")
    color_scale: Dict[str, str] = Field(description="Color scale mapping")
    
    # Metadata
    field_dimensions: Dict[str, float] = Field(description="Field dimensions")
    time_period: Dict[str, float] = Field(description="Time period covered")
    player_filter: Optional[str] = Field(description="Player filter if applicable")
    team_filter: Optional[str] = Field(description="Team filter if applicable")

class PassNetworkData(BaseModel):
    """Pass network analysis data"""
    network_id: str
    analysis_id: str
    team: str = Field(description="Team analyzed")
    
    # Network structure
    nodes: List[Dict[str, Any]] = Field(description="Player nodes in network")
    edges: List[Dict[str, Any]] = Field(description="Pass connections between players")
    
    # Network metrics
    network_density: float = Field(description="Network density")
    centrality_scores: Dict[str, float] = Field(description="Player centrality scores")
    clustering_coefficient: float = Field(description="Network clustering coefficient")
    
    # Key players
    key_players: List[str] = Field(description="Identified key players")
    passing_patterns: List[Dict[str, Any]] = Field(description="Identified passing patterns")
    
    # Visualization data
    node_positions: Dict[str, Dict[str, float]] = Field(description="Node positions for visualization")
    edge_weights: Dict[str, float] = Field(description="Edge weights for visualization")

class SetPieceAnalysis(BaseModel):
    """Set piece analysis data"""
    set_piece_id: str
    analysis_id: str
    
    # Set piece statistics
    corners_won: int = Field(description="Corners won")
    corners_converted: int = Field(description="Corners converted to goals")
    free_kicks_won: int = Field(description="Free kicks won")
    free_kicks_converted: int = Field(description="Free kicks converted")
    penalties_won: int = Field(description="Penalties won")
    penalties_converted: int = Field(description="Penalties converted")
    
    # Effectiveness metrics
    corner_conversion_rate: float = Field(description="Corner conversion rate")
    free_kick_conversion_rate: float = Field(description="Free kick conversion rate")
    penalty_conversion_rate: float = Field(description="Penalty conversion rate")
    overall_set_piece_efficiency: float = Field(description="Overall set piece efficiency")
    
    # Tactical analysis
    set_piece_routines: List[Dict[str, Any]] = Field(description="Identified set piece routines")
    defensive_set_pieces: Dict[str, Any] = Field(description="Defensive set piece analysis")
    
    # Player performance
    set_piece_takers: List[Dict[str, Any]] = Field(description="Set piece takers performance")

class TransitionAnalysis(BaseModel):
    """Transition play analysis"""
    transition_id: str
    analysis_id: str
    
    # Transition statistics
    attack_to_defense_transitions: int = Field(description="Attack to defense transitions")
    defense_to_attack_transitions: int = Field(description="Defense to attack transitions")
    transition_speed_average: float = Field(description="Average transition speed")
    
    # Effectiveness metrics
    transition_efficiency: float = Field(description="Transition efficiency score")
    counter_attack_opportunities: int = Field(description="Counter attack opportunities")
    counter_attack_success_rate: float = Field(description="Counter attack success rate")
    
    # Tactical analysis
    transition_triggers: List[Dict[str, Any]] = Field(description="Transition triggers identified")
    transition_patterns: List[Dict[str, Any]] = Field(description="Transition patterns")
    
    # Player roles
    transition_players: Dict[str, Dict[str, Any]] = Field(description="Player roles in transitions")

class ExpectedGoalsAnalysis(BaseModel):
    """Expected goals (xG) analysis"""
    xg_id: str
    analysis_id: str
    
    # xG statistics
    total_xg: float = Field(description="Total expected goals")
    xg_by_minute: Dict[str, float] = Field(description="xG by minute")
    xg_quality: Dict[str, float] = Field(description="xG quality metrics")
    
    # Comparison with actual goals
    actual_goals: int = Field(description="Actual goals scored")
    xg_vs_actual: Dict[str, float] = Field(description="xG vs actual goals comparison")
    over_performance: float = Field(description="Over/under performance relative to xG")
    
    # Shot analysis
    shot_xg_values: List[Dict[str, Any]] = Field(description="Individual shot xG values")
    shot_quality_distribution: Dict[str, int] = Field(description="Shot quality distribution")
    
    # Player xG contribution
    player_xg_contribution: Dict[str, float] = Field(description="Player xG contribution")
    xg_assists: Dict[str, float] = Field(description="Expected assists by player")

class MomentumAnalysis(BaseModel):
    """Momentum shift analysis"""
    momentum_id: str
    analysis_id: str
    
    # Momentum timeline
    momentum_timeline: List[Dict[str, Any]] = Field(description="Momentum timeline data")
    key_momentum_shifts: List[Dict[str, Any]] = Field(description="Key momentum shifts")
    
    # Momentum factors
    momentum_factors: Dict[str, float] = Field(description="Factors affecting momentum")
    momentum_impact: Dict[str, float] = Field(description="Impact of momentum on performance")
    
    # Analysis
    momentum_patterns: List[Dict[str, Any]] = Field(description="Identified momentum patterns")
    momentum_prediction: Dict[str, Any] = Field(description="Momentum predictions")
    
    # Team momentum
    team1_momentum: List[float] = Field(description="Team 1 momentum scores")
    team2_momentum: List[float] = Field(description="Team 2 momentum scores")
