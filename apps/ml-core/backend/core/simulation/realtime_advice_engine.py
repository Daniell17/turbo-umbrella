"""
Real-Time Tactical Advice Engine
================================

This module implements a sophisticated real-time tactical advice system that provides:
1. Live tactical recommendations during matches
2. Real-time analysis of tactical effectiveness
3. Immediate alerts for tactical opportunities
4. Dynamic formation and strategy adjustments
5. Predictive tactical insights based on current match state
6. Half-time reports and final-minutes strategies

The system uses rule-based intelligence, formation matchup knowledge bases,
exponential-decay momentum tracking, and contextual awareness of score state,
fatigue, and opponent tactics to provide instant tactical guidance.
"""

import math
import json
import threading
import time
from typing import Dict, List, Tuple, Optional, Any, Set
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum

import numpy as np

from backend.core.analysis.tactical_dna_analyzer import TacticalDNA, TacticalGene, tactical_dna_analyzer
from backend.core.analysis.tactical_analyzer import TacticalAnalyzer
from backend.core.simulation.tactical_evolution_simulator import (
    TacticalEvolutionSimulator,
    FORMATION_ATTACKING_POTENTIAL,
    FORMATION_DEFENSIVE_SOLIDITY,
    FORMATION_PRESSING_RATING,
    FORMATION_POSSESSION_TENDENCY,
    FORMATION_MATCHUP_MODIFIER,
    FORMATION_THREE_AT_BACK,
)


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class AdvicePriority(Enum):
    """Priority levels for tactical advice"""
    CRITICAL = "critical"      # Immediate action required
    HIGH = "high"              # Important tactical opportunity
    MEDIUM = "medium"          # Good tactical suggestion
    LOW = "low"                # Minor tactical insight


class AdviceType(Enum):
    """Types of tactical advice"""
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


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class TacticalAdvice:
    """Represents a piece of tactical advice"""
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
    urgency_minutes: int  # How many minutes to act
    alternatives: List[Dict[str, Any]] = field(default_factory=list)
    supporting_data: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class MatchContext:
    """Current match context for advice generation"""
    match_id: str
    minute: int
    score: Dict[str, int]
    possession: Dict[str, float]
    formations: Dict[str, str]
    momentum: Dict[str, float]
    recent_events: List[Dict[str, Any]]
    tactical_phase: str
    player_fatigue: Dict[str, float]
    weather_conditions: Optional[Dict[str, Any]] = None
    crowd_factor: float = 0.5  # 0 = away, 0.5 = neutral, 1.0 = home for team1

    # Extended context fields (optional, richer data when available)
    shots: Optional[Dict[str, int]] = None
    shots_on_target: Optional[Dict[str, int]] = None
    chances_created: Optional[Dict[str, int]] = None
    chances_conceded: Optional[Dict[str, int]] = None
    tackles: Optional[Dict[str, int]] = None
    fouls: Optional[Dict[str, int]] = None
    yellow_cards: Optional[Dict[str, int]] = None
    red_cards: Optional[Dict[str, int]] = None
    injuries: Optional[Dict[str, int]] = None
    substitutions_made: Optional[Dict[str, int]] = None
    pressing_intensity: Optional[Dict[str, float]] = None
    pass_directions: Optional[Dict[str, Dict[str, float]]] = None  # forward/lateral/backward %
    possession_zones: Optional[Dict[str, Dict[str, float]]] = None  # final_third/middle_third %
    corners: Optional[Dict[str, int]] = None
    avg_height_advantage: Optional[Dict[str, float]] = None  # team height advantage for set pieces


@dataclass
class AdviceSession:
    """Active advice session for a match"""
    session_id: str
    match_id: str
    start_time: datetime
    advice_history: List[TacticalAdvice]
    active_advice: List[TacticalAdvice]
    match_context: MatchContext
    context_history: List[MatchContext] = field(default_factory=list)
    advice_frequency: int = 5  # Minutes between advice checks
    is_active: bool = True


# ---------------------------------------------------------------------------
# Formation matchup knowledge base
# ---------------------------------------------------------------------------

# Maps a defending formation to its known weaknesses and which formations exploit them.
FORMATION_WEAKNESS_MAP: Dict[str, Dict[str, Any]] = {
    "4-4-2": {
        "weakness": "narrow midfield, vulnerable in the half-spaces",
        "exploited_by": ["4-3-3", "4-2-3-1", "3-4-3"],
        "strong_against": ["5-3-2", "5-4-1"],
        "midfield_count": 4,
        "width_coverage": 0.6,
    },
    "4-3-3": {
        "weakness": "gaps between defence and midfield when pressing high",
        "exploited_by": ["4-2-3-1", "3-5-2", "4-1-4-1"],
        "strong_against": ["4-4-2", "5-4-1", "5-3-2"],
        "midfield_count": 3,
        "width_coverage": 0.8,
    },
    "3-4-3": {
        "weakness": "exposed flanks behind wing-backs, vulnerable to wide overloads",
        "exploited_by": ["4-4-2", "4-3-3"],
        "strong_against": ["5-4-1", "4-5-1"],
        "midfield_count": 4,
        "width_coverage": 0.7,
    },
    "4-2-3-1": {
        "weakness": "single striker isolated, reliant on number 10 creativity",
        "exploited_by": ["4-3-3", "3-4-3"],
        "strong_against": ["4-4-2", "4-5-1"],
        "midfield_count": 5,
        "width_coverage": 0.7,
    },
    "3-5-2": {
        "weakness": "wing-backs must cover entire flank, tires quickly",
        "exploited_by": ["4-3-3", "3-4-3"],
        "strong_against": ["4-4-2", "4-5-1"],
        "midfield_count": 5,
        "width_coverage": 0.65,
    },
    "5-3-2": {
        "weakness": "cedes possession, midfield outnumbered, predictable transition",
        "exploited_by": ["4-3-3", "3-4-3", "4-2-3-1"],
        "strong_against": ["3-4-3", "4-3-3"],
        "midfield_count": 3,
        "width_coverage": 0.5,
    },
    "5-4-1": {
        "weakness": "very passive, lone striker isolated, limited attacking output",
        "exploited_by": ["4-3-3", "3-4-3", "4-2-3-1"],
        "strong_against": ["3-4-3"],
        "midfield_count": 4,
        "width_coverage": 0.55,
    },
    "4-5-1": {
        "weakness": "lone striker starved of supply, attacking transitions slow",
        "exploited_by": ["4-3-3", "3-4-3", "4-2-3-1"],
        "strong_against": ["3-4-3"],
        "midfield_count": 5,
        "width_coverage": 0.6,
    },
    "4-1-4-1": {
        "weakness": "defensive midfielder can be bypassed, gaps either side of pivot",
        "exploited_by": ["4-3-3", "3-4-3"],
        "strong_against": ["4-4-2", "4-5-1"],
        "midfield_count": 5,
        "width_coverage": 0.7,
    },
    "3-4-1-2": {
        "weakness": "narrow attack, wing-backs overloaded, exposed wide areas",
        "exploited_by": ["4-3-3", "4-4-2"],
        "strong_against": ["4-5-1", "5-4-1"],
        "midfield_count": 5,
        "width_coverage": 0.55,
    },
    "4-4-1-1": {
        "weakness": "predictable, lacks width in final third",
        "exploited_by": ["4-3-3", "3-4-3"],
        "strong_against": ["5-3-2", "5-4-1"],
        "midfield_count": 4,
        "width_coverage": 0.6,
    },
    "4-3-2-1": {
        "weakness": "lone striker, wide players track back leaving attack sparse",
        "exploited_by": ["4-3-3", "3-4-3"],
        "strong_against": ["4-4-2"],
        "midfield_count": 5,
        "width_coverage": 0.65,
    },
}

# How many attackers each formation typically commits
FORMATION_ATTACKER_COUNT: Dict[str, int] = {
    "4-4-2": 2, "4-3-3": 3, "3-4-3": 3, "4-2-3-1": 1, "3-5-2": 2,
    "5-3-2": 2, "5-4-1": 1, "4-5-1": 1, "4-1-4-1": 1, "3-4-1-2": 2,
    "4-4-1-1": 1, "3-1-4-2": 2, "4-3-2-1": 1, "4-1-2-1-2": 2,
}

# How many defenders each formation typically commits
FORMATION_DEFENDER_COUNT: Dict[str, int] = {
    "4-4-2": 4, "4-3-3": 4, "3-4-3": 3, "4-2-3-1": 4, "3-5-2": 5,
    "5-3-2": 5, "5-4-1": 5, "4-5-1": 4, "4-1-4-1": 4, "3-4-1-2": 3,
    "4-4-1-1": 4, "3-1-4-2": 3, "4-3-2-1": 4, "4-1-2-1-2": 4,
}

# Positive momentum event weights with exponential decay
POSITIVE_EVENTS = {
    "goal": 1.0, "shot_on_target": 0.4, "shot": 0.2, "corner": 0.15,
    "chance_created": 0.35, "successful_tackle": 0.12, "interception": 0.12,
    "possession_gain": 0.15, "counter_attack": 0.3, "save": 0.1,
    "free_kick_won": 0.08,
}
NEGATIVE_EVENTS = {
    "goal_conceded": -0.8, "chance_conceded": -0.3, "foul_committed": -0.1,
    "yellow_card": -0.2, "red_card": -0.6, "missed_chance": -0.15,
    "injury": -0.25, "own_goal": -0.9,
}


def _other_team(team: str) -> str:
    """Return the opposing team identifier."""
    return "team2" if team == "team1" else "team1"


def _clamp(value: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, value))


def _safe_get(d: Optional[Dict], key: str, default: Any = 0) -> Any:
    """Safely get from a dict that might be None."""
    if d is None:
        return default
    return d.get(key, default)


# ---------------------------------------------------------------------------
# Main engine
# ---------------------------------------------------------------------------

class RealTimeAdviceEngine:
    """
    Advanced real-time tactical advice system that provides instant tactical
    guidance during live matches based on current match state, formation
    matchup analysis, momentum tracking, and fatigue modelling.

    All analysis is rule-based and statistical -- no untrained ML models.
    """

    def __init__(self, simulator: Optional[TacticalEvolutionSimulator] = None):
        self.simulator = simulator or TacticalEvolutionSimulator()
        self.active_sessions: Dict[str, AdviceSession] = {}
        self.advice_cache: Dict[str, Any] = {}

        # Real-time parameters
        self.update_frequency = 30  # Update every 30 seconds
        self.advice_threshold = 0.6  # Minimum confidence for advice
        self.max_active_advice = 5   # Maximum concurrent advice pieces
        self.advice_cooldown = 2     # Minutes between similar advice

        # Momentum tracking state per session
        self._momentum_history: Dict[str, deque] = defaultdict(lambda: deque(maxlen=200))

        # Initialize knowledge bases (already done via module-level constants)
        self._init_real_time_processors()

    # ------------------------------------------------------------------
    # Initialization
    # ------------------------------------------------------------------

    def _init_real_time_processors(self):
        """Initialize real-time data processors."""
        self.real_time_processors = {
            "analysis_thread": None,
            "is_processing": False,
        }

    # ------------------------------------------------------------------
    # Session management
    # ------------------------------------------------------------------

    def start_advice_session(self, match_id: str, initial_context: MatchContext) -> AdviceSession:
        """Start a new real-time advice session for a match."""
        session_id = f"advice_{match_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        session = AdviceSession(
            session_id=session_id,
            match_id=match_id,
            start_time=datetime.now(),
            advice_history=[],
            active_advice=[],
            match_context=initial_context,
            context_history=[initial_context],
        )

        self.active_sessions[match_id] = session
        self._start_real_time_processing(session)
        return session

    def stop_advice_session(self, match_id: str):
        """Stop an active advice session."""
        if match_id in self.active_sessions:
            session = self.active_sessions[match_id]
            session.is_active = False
            self._stop_real_time_processing(session)
            del self.active_sessions[match_id]

    def update_match_context(self, match_id: str, new_context: MatchContext):
        """Update match context with new data and trigger advice check."""
        if match_id in self.active_sessions:
            session = self.active_sessions[match_id]
            session.context_history.append(new_context)
            session.match_context = new_context

            # Trigger immediate advice check
            self._check_for_advice_opportunities(session)

            # Automatically trigger final-minutes strategy after minute 80
            if new_context.minute >= 80:
                for team in new_context.score:
                    strategy = self.generate_final_minutes_strategy(new_context, team)
                    if strategy:
                        # Convert strategy to a TacticalAdvice and add to session
                        advice = TacticalAdvice(
                            advice_id=f"final_minutes_{team}_{new_context.minute}",
                            match_id=new_context.match_id,
                            minute=new_context.minute,
                            advice_type=AdviceType.TIME_MANAGEMENT,
                            priority=AdvicePriority.HIGH,
                            title=strategy.get("title", f"Final Minutes Strategy - {team}"),
                            description=strategy.get("primary_strategy", ""),
                            reasoning=strategy.get("reasoning", "Late-game tactical adjustment needed"),
                            expected_impact=strategy.get("expected_impact", 0.6),
                            confidence=strategy.get("confidence", 0.75),
                            urgency_minutes=max(1, 90 - new_context.minute),
                            alternatives=strategy.get("alternatives", []),
                            supporting_data=strategy,
                        )
                        self._add_advice_to_session(session, advice)

    def get_current_advice(self, match_id: str) -> List[TacticalAdvice]:
        """Get current active advice for a match."""
        if match_id in self.active_sessions:
            return self.active_sessions[match_id].active_advice
        return []

    def get_advice_history(self, match_id: str) -> List[TacticalAdvice]:
        """Get advice history for a match."""
        if match_id in self.active_sessions:
            return self.active_sessions[match_id].advice_history
        return []

    # ------------------------------------------------------------------
    # Real-time processing loop
    # ------------------------------------------------------------------

    def _start_real_time_processing(self, session: AdviceSession):
        """Start real-time processing for a session."""
        def process_loop():
            while session.is_active:
                try:
                    self._process_real_time_data(session)
                    time.sleep(self.update_frequency)
                except Exception as e:
                    # Log and retry
                    time.sleep(5)

        processing_thread = threading.Thread(target=process_loop, daemon=True)
        processing_thread.start()
        self.real_time_processors["analysis_thread"] = processing_thread
        self.real_time_processors["is_processing"] = True

    def _stop_real_time_processing(self, session: AdviceSession):
        """Stop real-time processing for a session."""
        self.real_time_processors["is_processing"] = False

    def _process_real_time_data(self, session: AdviceSession):
        """Process real-time match data and generate advice."""
        context = session.match_context
        tactical_analysis = self._analyze_current_tactics(context)
        advice_opportunities = self._identify_advice_opportunities(context, tactical_analysis)

        for opportunity in advice_opportunities:
            if opportunity["priority"] in ["critical", "high"]:
                advice = self._generate_tactical_advice(context, opportunity)
                if advice and advice.confidence >= self.advice_threshold:
                    self._add_advice_to_session(session, advice)

    # ------------------------------------------------------------------
    # Core analysis methods
    # ------------------------------------------------------------------

    def _analyze_current_tactics(self, context: MatchContext) -> Dict[str, Any]:
        """Perform comprehensive analysis of the current tactical situation."""
        analysis = {
            "formation_effectiveness": self._analyze_formation_effectiveness(context),
            "possession_quality": self._analyze_possession_quality(context),
            "momentum_analysis": self._analyze_momentum(context),
            "fatigue_impact": self._analyze_fatigue_impact(context),
            "tactical_risks": self._identify_tactical_risks(context),
            "opportunities": self._identify_opportunities(context),
        }
        return analysis

    # ------------------------------------------------------------------
    # 1. Formation Effectiveness Analysis
    # ------------------------------------------------------------------

    def _analyze_formation_effectiveness(self, context: MatchContext) -> Dict[str, Any]:
        """
        Analyse each team's formation effectiveness considering:
        - Formation matchup vs opponent's formation
        - Score state (defensive formation when winning = sensible; when losing = bad)
        - Possession (high possession with defensive formation = underperforming)
        - Chances created vs conceded
        Returns per-team score 0-1 with a detailed breakdown.
        """
        results: Dict[str, Any] = {}

        teams = list(context.formations.keys())
        if len(teams) < 2:
            return results

        for team in teams:
            opp = _other_team(team)
            formation = context.formations.get(team, "4-4-2")
            opp_formation = context.formations.get(opp, "4-4-2")

            # --- 1. Matchup score ---
            matchup_mod = FORMATION_MATCHUP_MODIFIER.get(
                (formation, opp_formation), 1.0
            )
            # Normalise around 0.5: modifier 1.0 -> 0.5, 1.2 -> 0.7, 0.8 -> 0.3
            matchup_score = _clamp(0.5 + (matchup_mod - 1.0) * 2.5)

            # Cross-check with weakness knowledge base
            opp_weakness = FORMATION_WEAKNESS_MAP.get(opp_formation, {})
            if formation in opp_weakness.get("exploited_by", []):
                matchup_score = _clamp(matchup_score + 0.15)
            if formation in opp_weakness.get("strong_against", []):
                matchup_score = _clamp(matchup_score - 0.1)

            # --- 2. Score-state alignment ---
            goal_diff = context.score.get(team, 0) - context.score.get(opp, 0)
            def_solidity = FORMATION_DEFENSIVE_SOLIDITY.get(formation, 0.5)
            atk_potential_raw = FORMATION_ATTACKING_POTENTIAL.get(formation, 1.2)
            # Normalise attacking potential to 0-1 (range is roughly 0.8 to 1.6)
            atk_potential = _clamp((atk_potential_raw - 0.7) / 1.0)

            if goal_diff > 0:
                # Winning: defensive formation is sensible
                score_alignment = 0.4 * def_solidity + 0.3 * matchup_score + 0.3 * 0.6
            elif goal_diff < 0:
                # Losing: attacking formation is needed
                score_alignment = 0.5 * atk_potential + 0.3 * matchup_score + 0.2 * (1.0 - def_solidity)
            else:
                # Drawing: balanced is fine
                score_alignment = 0.5 * (atk_potential + def_solidity) / 2.0 + 0.5 * matchup_score

            score_alignment = _clamp(score_alignment)

            # --- 3. Possession alignment ---
            poss = context.possession.get(team, 0.5)
            poss_tendency = FORMATION_POSSESSION_TENDENCY.get(formation, 0.5)
            # If we have high possession but a low-possession formation, we are underperforming
            poss_mismatch = abs(poss - poss_tendency)
            if poss > 0.55 and def_solidity > 0.65:
                # High possession with defensive formation = underperforming
                possession_score = _clamp(0.35 - poss_mismatch * 0.5)
            elif poss < 0.40 and atk_potential > 0.6:
                # Low possession with attacking formation = not working
                possession_score = _clamp(0.35 - poss_mismatch * 0.5)
            else:
                possession_score = _clamp(0.6 - poss_mismatch)

            # --- 4. Chances created/conceded factor ---
            chances_created = _safe_get(context.chances_created, team, 0)
            chances_conceded = _safe_get(context.chances_conceded, team, 0)
            shots_on = _safe_get(context.shots_on_target, team, 0)

            if context.minute > 0:
                chance_rate = (chances_created + shots_on) / max(context.minute, 1) * 90
            else:
                chance_rate = 0.0
            # A good team creates ~12-15 chances per 90
            chance_factor = _clamp(chance_rate / 15.0)

            concede_rate = chances_conceded / max(context.minute, 1) * 90 if context.minute > 0 else 0.0
            concede_penalty = _clamp(concede_rate / 15.0)
            chance_score = _clamp(chance_factor * 0.6 + (1.0 - concede_penalty) * 0.4)

            # --- Weighted composite ---
            effectiveness = (
                0.30 * matchup_score
                + 0.25 * score_alignment
                + 0.20 * possession_score
                + 0.25 * chance_score
            )

            results[team] = {
                "score": _clamp(effectiveness),
                "breakdown": {
                    "matchup_score": round(matchup_score, 3),
                    "score_alignment": round(score_alignment, 3),
                    "possession_alignment": round(possession_score, 3),
                    "chance_creation_score": round(chance_score, 3),
                },
                "formation": formation,
                "opponent_formation": opp_formation,
                "matchup_modifier": matchup_mod,
                "is_underperforming": effectiveness < 0.4,
            }

        return results

    # ------------------------------------------------------------------
    # 2. Possession Quality Analysis
    # ------------------------------------------------------------------

    def _analyze_possession_quality(self, context: MatchContext) -> Dict[str, Any]:
        """
        Analyse possession quality beyond raw percentage:
        - Possession in final third vs middle third (attacking quality)
        - Progressive passes vs lateral/backward (forward intent)
        - Sterile possession detection (high % but no chances)
        Returns per-team quality score with reasoning.
        """
        results: Dict[str, Any] = {}

        for team in context.possession:
            opp = _other_team(team)
            raw_poss = context.possession.get(team, 0.5)

            # --- Final-third possession ---
            poss_zones = context.possession_zones
            if poss_zones and team in poss_zones:
                final_third_pct = poss_zones[team].get("final_third", 0.33)
                middle_third_pct = poss_zones[team].get("middle_third", 0.34)
            else:
                # Estimate from events: ratio of attacking events to total
                attacking_events = sum(
                    1 for e in context.recent_events
                    if e.get("team") == team and e.get("type") in (
                        "shot", "shot_on_target", "chance_created", "corner",
                        "cross", "attack",
                    )
                )
                total_events = max(
                    sum(1 for e in context.recent_events if e.get("team") == team), 1
                )
                final_third_pct = min(0.6, attacking_events / total_events)
                middle_third_pct = 1.0 - final_third_pct

            attacking_quality = _clamp(final_third_pct / 0.40)  # 40%+ in final third is excellent

            # --- Progressive pass ratio ---
            pass_dirs = context.pass_directions
            if pass_dirs and team in pass_dirs:
                fwd_pct = pass_dirs[team].get("forward", 0.33)
                lat_pct = pass_dirs[team].get("lateral", 0.34)
                bwd_pct = pass_dirs[team].get("backward", 0.33)
            else:
                # Estimate from possession zones
                fwd_pct = final_third_pct * 0.6 + 0.2
                lat_pct = 0.35
                bwd_pct = max(0.0, 1.0 - fwd_pct - lat_pct)

            progressive_score = _clamp(fwd_pct / 0.40)  # 40%+ forward passes is very progressive

            # --- Sterile possession detection ---
            chances_created = _safe_get(context.chances_created, team, 0)
            shots = _safe_get(context.shots, team, 0)
            is_sterile = False
            sterile_score = 0.0

            if raw_poss > 0.55 and context.minute > 15:
                expected_chances = raw_poss * context.minute / 6.0  # ~1 chance per 6 min at 100% poss
                actual_output = chances_created + shots * 0.5
                if actual_output < expected_chances * 0.5:
                    is_sterile = True
                    sterile_score = _clamp(1.0 - actual_output / max(expected_chances, 0.1))

            # --- Composite quality ---
            if is_sterile:
                quality = (
                    0.20 * raw_poss
                    + 0.25 * attacking_quality
                    + 0.25 * progressive_score
                    - 0.30 * sterile_score
                )
            else:
                quality = (
                    0.30 * raw_poss
                    + 0.35 * attacking_quality
                    + 0.35 * progressive_score
                )

            quality = _clamp(quality)

            reasoning_parts = []
            if is_sterile:
                reasoning_parts.append(
                    f"Sterile possession detected: {raw_poss:.0%} possession but only "
                    f"{chances_created} chances created in {context.minute} minutes"
                )
            if progressive_score > 0.7:
                reasoning_parts.append("Highly progressive passing, moving the ball forward effectively")
            elif progressive_score < 0.3:
                reasoning_parts.append("Overly cautious passing, too many lateral and backward passes")
            if attacking_quality > 0.7:
                reasoning_parts.append("Strong presence in the final third")
            elif attacking_quality < 0.3:
                reasoning_parts.append("Possession mostly in safe areas, not penetrating final third")

            results[team] = {
                "quality_score": round(quality, 3),
                "raw_possession": round(raw_poss, 3),
                "final_third_presence": round(final_third_pct, 3),
                "progressive_pass_ratio": round(fwd_pct, 3),
                "is_sterile_possession": is_sterile,
                "sterile_severity": round(sterile_score, 3) if is_sterile else 0.0,
                "attacking_quality": round(attacking_quality, 3),
                "reasoning": "; ".join(reasoning_parts) if reasoning_parts else "Possession quality is balanced",
            }

        return results

    # ------------------------------------------------------------------
    # 3. Momentum Analysis
    # ------------------------------------------------------------------

    def _analyze_momentum(self, context: MatchContext) -> Dict[str, Any]:
        """
        Sophisticated momentum analysis using:
        - Exponential decay on recent events (more recent = more weight)
        - Crowd factor (home advantage amplifies positive momentum)
        - Momentum shift detection (3+ consecutive positive events = swing)
        Returns per-team momentum direction, magnitude, and shift info.
        """
        teams = list(context.score.keys())
        if len(teams) < 2:
            return {}

        # Compute per-team momentum from recent events with exponential decay
        decay_half_life = 5.0  # events (not minutes) -- recent events matter exponentially more
        team_momentum: Dict[str, float] = {t: 0.0 for t in teams}
        team_event_sequence: Dict[str, List[float]] = {t: [] for t in teams}

        events = context.recent_events
        n_events = len(events)

        for i, event in enumerate(events):
            event_team = event.get("team", "")
            event_type = event.get("type", "")
            age = n_events - i  # older events have higher age

            decay = math.exp(-math.log(2) * age / decay_half_life)

            # Positive contribution
            if event_type in POSITIVE_EVENTS and event_team in team_momentum:
                weight = POSITIVE_EVENTS[event_type] * decay
                team_momentum[event_team] += weight
                team_event_sequence[event_team].append(weight)

            # Negative contribution (affects the team that suffered)
            if event_type in NEGATIVE_EVENTS:
                affected_team = event_team if event_type != "goal_conceded" else _other_team(event_team) if event_team else ""
                if not affected_team and event_team:
                    affected_team = event_team
                if affected_team in team_momentum:
                    weight = abs(NEGATIVE_EVENTS[event_type]) * decay
                    team_momentum[affected_team] -= weight
                    team_event_sequence[affected_team].append(-weight)

            # Goal events affect both sides
            if event_type == "goal" and event_team in team_momentum:
                opp = _other_team(event_team)
                if opp in team_momentum:
                    team_momentum[opp] -= 0.5 * decay  # demoralisation

        # Apply crowd factor: home team (team1 when crowd_factor > 0.5) gets a boost
        crowd = context.crowd_factor
        for team in teams:
            if team == "team1":
                crowd_boost = (crowd - 0.5) * 0.3  # up to +0.15 at full home, -0.15 at full away
            else:
                crowd_boost = (0.5 - crowd) * 0.3
            team_momentum[team] += crowd_boost

        # Detect momentum shifts: 3+ consecutive positive or negative events
        shifts: Dict[str, Any] = {}
        for team in teams:
            seq = team_event_sequence[team]
            if len(seq) >= 3:
                last_three = seq[-3:]
                if all(v > 0 for v in last_three):
                    shifts[team] = {
                        "direction": "positive_swing",
                        "consecutive_positive": sum(1 for v in reversed(seq) if v > 0),
                        "description": f"{team} has momentum: {sum(1 for v in reversed(seq) if v > 0)} consecutive positive events",
                    }
                elif all(v < 0 for v in last_three):
                    shifts[team] = {
                        "direction": "negative_swing",
                        "consecutive_negative": sum(1 for v in reversed(seq) if v < 0),
                        "description": f"{team} losing momentum: {sum(1 for v in reversed(seq) if v < 0)} consecutive negative events",
                    }

        # Also incorporate base momentum from context (if provided from external tracking)
        for team in teams:
            if team in context.momentum:
                team_momentum[team] = 0.6 * team_momentum[team] + 0.4 * context.momentum[team]

        # Normalise to [-1, 1] using tanh
        max_abs = max(abs(v) for v in team_momentum.values()) if team_momentum else 1.0
        if max_abs < 0.01:
            max_abs = 1.0

        normalized: Dict[str, float] = {}
        for team in teams:
            normalized[team] = round(math.tanh(team_momentum[team] / max(max_abs * 0.5, 0.1)), 4)

        # Determine overall direction
        results: Dict[str, Any] = {}
        for team in teams:
            magnitude = abs(normalized[team])
            if normalized[team] > 0.2:
                direction = "positive"
            elif normalized[team] < -0.2:
                direction = "negative"
            else:
                direction = "neutral"

            results[team] = {
                "momentum_score": normalized[team],
                "direction": direction,
                "magnitude": round(magnitude, 3),
                "shift": shifts.get(team),
                "raw_momentum": round(team_momentum[team], 4),
            }

        return results

    # ------------------------------------------------------------------
    # 4. Fatigue Impact Analysis
    # ------------------------------------------------------------------

    def _analyze_fatigue_impact(self, context: MatchContext) -> Dict[str, Any]:
        """
        Nuanced fatigue analysis factoring:
        - Base fatigue from context
        - Number of sprints (approximated from pressing intensity and events)
        - Higher fatigue when pressing heavily
        - Match time effect (fatigue matters more after 60')
        - Prediction of when fatigue becomes critical
        """
        results: Dict[str, Any] = {}

        for team, base_fatigue in context.player_fatigue.items():
            opp = _other_team(team)
            minute = context.minute

            # --- Sprint approximation ---
            pressing = _safe_get(context.pressing_intensity, team, 0.5)
            tackles = _safe_get(context.tackles, team, 0)
            fouls = _safe_get(context.fouls, team, 0)

            # High pressing = more sprints, more fatigue
            pressing_fatigue_bonus = pressing * 0.15  # up to +0.15 at full pressing

            # Tackles and fouls indicate physical engagement
            physical_engagement = (tackles + fouls) / max(minute, 1) * 10
            engagement_bonus = _clamp(physical_engagement * 0.05, 0.0, 0.1)

            # --- Time-based fatigue amplification ---
            # Fatigue matters exponentially more after 60 minutes
            if minute <= 45:
                time_multiplier = 1.0
            elif minute <= 60:
                time_multiplier = 1.1
            elif minute <= 75:
                time_multiplier = 1.3
            else:
                time_multiplier = 1.5 + (minute - 75) * 0.02

            # Three-at-back formations tire wing-backs faster
            formation = context.formations.get(team, "4-4-2")
            if formation in FORMATION_THREE_AT_BACK:
                time_multiplier *= 1.1

            # --- Effective fatigue ---
            effective_fatigue = _clamp(
                (base_fatigue + pressing_fatigue_bonus + engagement_bonus) * time_multiplier
            )

            # --- Performance reduction ---
            if effective_fatigue > 0.85:
                performance_reduction = 0.35  # Severe -- sprint speed drops ~35%
            elif effective_fatigue > 0.70:
                performance_reduction = 0.20
            elif effective_fatigue > 0.55:
                performance_reduction = 0.10
            elif effective_fatigue > 0.40:
                performance_reduction = 0.05
            else:
                performance_reduction = 0.0

            # --- Predict critical fatigue minute ---
            # Model fatigue as linearly increasing; extrapolate when it hits 0.85
            if minute > 10 and base_fatigue > 0.1:
                fatigue_rate = base_fatigue / minute  # fatigue per minute
                remaining_to_critical = max(0.0, 0.85 - effective_fatigue)
                if fatigue_rate > 0.001:
                    minutes_to_critical = remaining_to_critical / fatigue_rate
                    predicted_critical_minute = int(minute + minutes_to_critical)
                else:
                    predicted_critical_minute = 95  # effectively never in regulation
            else:
                predicted_critical_minute = 95

            predicted_critical_minute = min(predicted_critical_minute, 95)

            # --- Sustainability of current pressing ---
            pressing_sustainable = True
            pressing_sustainability_minutes = 90 - minute
            if pressing > 0.6 and effective_fatigue > 0.5:
                pressing_sustainable = False
                # Estimate how many more minutes of high pressing before collapse
                collapse_fatigue = 0.80
                fatigue_rate_with_pressing = (base_fatigue + pressing_fatigue_bonus) / max(minute, 1)
                if fatigue_rate_with_pressing > 0.001:
                    pressing_sustainability_minutes = int(
                        (collapse_fatigue - effective_fatigue) / fatigue_rate_with_pressing
                    )
                else:
                    pressing_sustainability_minutes = 30
                pressing_sustainability_minutes = max(0, min(pressing_sustainability_minutes, 90 - minute))

            results[team] = {
                "effective_fatigue": round(effective_fatigue, 3),
                "base_fatigue": round(base_fatigue, 3),
                "pressing_fatigue_bonus": round(pressing_fatigue_bonus, 3),
                "time_multiplier": round(time_multiplier, 3),
                "performance_reduction": round(performance_reduction, 3),
                "predicted_critical_minute": predicted_critical_minute,
                "is_critical": effective_fatigue > 0.80,
                "is_concerning": effective_fatigue > 0.65,
                "pressing_sustainable": pressing_sustainable,
                "pressing_sustainability_minutes": pressing_sustainability_minutes,
                "recommendation": self._fatigue_recommendation(
                    effective_fatigue, minute, pressing, predicted_critical_minute
                ),
            }

        return results

    def _fatigue_recommendation(
        self, fatigue: float, minute: int, pressing: float, critical_minute: int
    ) -> str:
        """Generate a human-readable fatigue recommendation."""
        if fatigue > 0.80:
            return (
                f"CRITICAL fatigue level. Immediate substitution recommended. "
                f"Performance reduced by ~35%. Injury risk is elevated."
            )
        if fatigue > 0.65:
            if pressing > 0.6:
                return (
                    f"High fatigue with intense pressing. Reduce pressing intensity or "
                    f"make substitution within {max(1, critical_minute - minute)} minutes. "
                    f"Fatigue will reach critical at minute {critical_minute}."
                )
            return (
                f"Fatigue building. Consider substitution by minute {min(critical_minute, 85)}. "
                f"Current pressing intensity is sustainable for now."
            )
        if fatigue > 0.50 and minute > 60:
            return (
                f"Moderate fatigue, typical for minute {minute}. "
                f"Plan substitution for minute {min(critical_minute - 5, 80)} to avoid late-game issues."
            )
        return "Fatigue levels are manageable. No immediate action needed."

    # ------------------------------------------------------------------
    # 5. Tactical Risk Identification
    # ------------------------------------------------------------------

    def _identify_tactical_risks(self, context: MatchContext) -> List[Dict[str, Any]]:
        """
        Smart risk detection including:
        - Exposed flanks when fullbacks push high
        - Vulnerable to counter when many players in attacking half
        - Overreliance on one side of the pitch
        - Defensive line too high for team's recovery speed
        - Pressing trap exploitable if opponent plays through
        - Red card risk if tackle count is high and players are tired
        """
        risks: List[Dict[str, Any]] = []

        for team in context.formations:
            opp = _other_team(team)
            formation = context.formations.get(team, "4-4-2")
            opp_formation = context.formations.get(opp, "4-4-2")
            fatigue = context.player_fatigue.get(team, 0.0)
            pressing = _safe_get(context.pressing_intensity, team, 0.5)
            tackles = _safe_get(context.tackles, team, 0)
            fouls = _safe_get(context.fouls, team, 0)
            yellows = _safe_get(context.yellow_cards, team, 0)
            reds = _safe_get(context.red_cards, team, 0)
            minute = context.minute

            # --- 1. Exposed flanks (3-at-back or attacking fullbacks) ---
            if formation in FORMATION_THREE_AT_BACK:
                opp_width = FORMATION_WEAKNESS_MAP.get(opp_formation, {}).get("width_coverage", 0.6)
                if opp_width > 0.7:
                    risks.append({
                        "type": "exposed_flanks",
                        "team": team,
                        "severity": "high",
                        "description": (
                            f"Wing-backs in {formation} leave flanks exposed. "
                            f"Opponent's {opp_formation} has wide coverage ({opp_width:.0%}) "
                            f"to exploit these gaps."
                        ),
                        "mitigation": "Drop wing-backs deeper or switch to a 4-at-back formation",
                    })

            # --- 2. Counter-attack vulnerability ---
            atk_potential = FORMATION_ATTACKING_POTENTIAL.get(formation, 1.2)
            def_solidity = FORMATION_DEFENSIVE_SOLIDITY.get(formation, 0.5)
            poss = context.possession.get(team, 0.5)

            if poss > 0.58 and def_solidity < 0.5:
                opp_transition_threat = FORMATION_ATTACKING_POTENTIAL.get(opp_formation, 1.2)
                if opp_transition_threat > 1.2:
                    risks.append({
                        "type": "counter_attack_vulnerability",
                        "team": team,
                        "severity": "high",
                        "description": (
                            f"High possession ({poss:.0%}) with low defensive solidity ({def_solidity:.0%}) "
                            f"leaves the team vulnerable to counter-attacks. Opponent's {opp_formation} "
                            f"has strong transition potential."
                        ),
                        "mitigation": (
                            "Keep at least one holding midfielder back during attacks, "
                            "or adjust to a more balanced formation"
                        ),
                    })

            # --- 3. Overreliance on one side ---
            pass_dirs = context.pass_directions
            if pass_dirs and team in pass_dirs:
                # This is a simplification; ideally we'd have left/right distribution
                fwd = pass_dirs[team].get("forward", 0.33)
                lat = pass_dirs[team].get("lateral", 0.34)
                if lat > 0.50:
                    risks.append({
                        "type": "predictable_play",
                        "team": team,
                        "severity": "medium",
                        "description": (
                            f"Over {lat:.0%} of passes are lateral. Play has become predictable "
                            f"and easy to read. Opponent can compress the pitch."
                        ),
                        "mitigation": "Encourage more vertical passes and direct through-balls",
                    })

            # --- 4. High defensive line with fatigued players ---
            pressing_rating = FORMATION_PRESSING_RATING.get(formation, 0.5)
            if pressing_rating > 0.6 and fatigue > 0.6 and minute > 60:
                risks.append({
                    "type": "high_line_fatigue",
                    "team": team,
                    "severity": "high",
                    "description": (
                        f"High pressing line ({formation}) with fatigued players (fatigue: {fatigue:.0%}). "
                        f"Recovery speed is compromised after minute {minute}. "
                        f"Long balls over the top will be difficult to recover."
                    ),
                    "mitigation": (
                        "Drop the defensive line by 10-15 metres or reduce pressing intensity. "
                        "Consider a deeper formation like 4-5-1 or 4-1-4-1."
                    ),
                })

            # --- 5. Pressing trap exploitation risk ---
            if pressing > 0.65:
                opp_poss_tendency = FORMATION_POSSESSION_TENDENCY.get(opp_formation, 0.5)
                if opp_poss_tendency > 0.55:
                    risks.append({
                        "type": "pressing_trap_exploitable",
                        "team": team,
                        "severity": "medium",
                        "description": (
                            f"High pressing intensity ({pressing:.0%}) against a possession-oriented "
                            f"opponent ({opp_formation}, possession tendency: {opp_poss_tendency:.0%}). "
                            f"Opponent can play through the press with short passes."
                        ),
                        "mitigation": (
                            "Use a mid-block instead of high press, or commit to pressing only "
                            "on specific triggers (backward passes, loose touches)"
                        ),
                    })

            # --- 6. Red card risk ---
            if minute > 0:
                tackle_rate = tackles / minute * 90
                foul_rate = fouls / minute * 90
            else:
                tackle_rate = 0
                foul_rate = 0

            card_risk = False
            if foul_rate > 18 and fatigue > 0.5:
                card_risk = True
            if yellows >= 3 and foul_rate > 15:
                card_risk = True
            if tackle_rate > 25 and fatigue > 0.6:
                card_risk = True

            if card_risk:
                risks.append({
                    "type": "card_risk",
                    "team": team,
                    "severity": "high" if yellows >= 4 else "medium",
                    "description": (
                        f"High foul rate ({foul_rate:.0f}/90) with {yellows} yellow cards and "
                        f"elevated fatigue ({fatigue:.0%}). Tired players make reckless challenges. "
                        f"Red card risk is significant."
                    ),
                    "mitigation": (
                        "Substitute players on yellow cards, reduce pressing intensity, "
                        "and instruct cautious tackling"
                    ),
                })

            # --- 7. Already reduced to 10 men ---
            if reds and reds > 0:
                risks.append({
                    "type": "numerical_disadvantage",
                    "team": team,
                    "severity": "critical",
                    "description": (
                        f"Playing with {11 - reds} players. Tactical reorganisation is essential."
                    ),
                    "mitigation": (
                        "Switch to a compact defensive formation (5-4-1 or 5-3-1). "
                        "Reduce pressing, prioritise shape and counter-attacks."
                    ),
                })

            # --- 8. Too defensive when losing ---
            goal_diff = context.score.get(team, 0) - context.score.get(opp, 0)
            if goal_diff < 0 and def_solidity > 0.65 and minute > 55:
                risks.append({
                    "type": "too_defensive_when_losing",
                    "team": team,
                    "severity": "high",
                    "description": (
                        f"Losing by {abs(goal_diff)} goal(s) with a defensive formation ({formation}). "
                        f"Only {90 - minute} minutes remaining. Current setup unlikely to produce equaliser."
                    ),
                    "mitigation": "Switch to an attacking formation immediately",
                })

        return risks

    # ------------------------------------------------------------------
    # 6. Opportunity Identification
    # ------------------------------------------------------------------

    def _identify_opportunities(self, context: MatchContext) -> List[Dict[str, Any]]:
        """
        Proactive opportunity detection including:
        - Opponent tiring (their press dropping)
        - Numerical advantage after opponent red card / injury
        - Opponent formation weakness identified
        - Zone exploitation
        - Set piece advantage
        - Time-based opportunities
        """
        opportunities: List[Dict[str, Any]] = []

        for team in context.formations:
            opp = _other_team(team)
            formation = context.formations.get(team, "4-4-2")
            opp_formation = context.formations.get(opp, "4-4-2")
            minute = context.minute
            opp_fatigue = context.player_fatigue.get(opp, 0.0)
            opp_pressing = _safe_get(context.pressing_intensity, opp, 0.5)
            opp_reds = _safe_get(context.red_cards, opp, 0)
            opp_injuries = _safe_get(context.injuries, opp, 0)

            # --- 1. Opponent tiring / press dropping ---
            if opp_fatigue > 0.6 and minute > 55:
                if opp_pressing > 0.5:
                    opportunities.append({
                        "type": "opponent_fatigue_opportunity",
                        "team": team,
                        "priority": "high",
                        "description": (
                            f"Opponent's players are fatigued ({opp_fatigue:.0%}) but still pressing "
                            f"at {opp_pressing:.0%} intensity. Gaps will appear behind their press. "
                            f"Quick transitions and through-balls can exploit the space."
                        ),
                        "suggested_action": "Increase tempo, play direct balls behind their high line",
                    })
                else:
                    opportunities.append({
                        "type": "opponent_press_dropping",
                        "team": team,
                        "priority": "medium",
                        "description": (
                            f"Opponent has dropped pressing intensity due to fatigue ({opp_fatigue:.0%}). "
                            f"More time on the ball available. Can build from the back more patiently."
                        ),
                        "suggested_action": "Take advantage of extra time, build attacks patiently from deep",
                    })

            # --- 2. Numerical advantage ---
            if opp_reds and opp_reds > 0:
                opportunities.append({
                    "type": "numerical_advantage",
                    "team": team,
                    "priority": "critical",
                    "description": (
                        f"Opponent reduced to {11 - opp_reds} players. "
                        f"Significant numerical and spatial advantage available."
                    ),
                    "suggested_action": (
                        "Switch to an attacking formation, spread play wide to stretch "
                        "the depleted opponent. Use width to create overloads."
                    ),
                })

            # --- 3. Opponent formation weakness ---
            opp_weakness_info = FORMATION_WEAKNESS_MAP.get(opp_formation, {})
            if opp_weakness_info:
                weakness = opp_weakness_info.get("weakness", "")
                if formation in opp_weakness_info.get("exploited_by", []):
                    opportunities.append({
                        "type": "formation_exploit",
                        "team": team,
                        "priority": "high",
                        "description": (
                            f"Current formation ({formation}) is well-suited to exploit "
                            f"opponent's {opp_formation}. Their weakness: {weakness}."
                        ),
                        "suggested_action": f"Maintain {formation} and target the identified weakness",
                    })
                else:
                    # Check if there's a better formation to exploit the weakness
                    better_formations = opp_weakness_info.get("exploited_by", [])
                    if better_formations and formation not in better_formations:
                        best = better_formations[0]
                        opportunities.append({
                            "type": "formation_change_opportunity",
                            "team": team,
                            "priority": "medium",
                            "description": (
                                f"Opponent's {opp_formation} is weak against {', '.join(better_formations)}. "
                                f"Current {formation} does not optimally exploit this. "
                                f"Their weakness: {weakness}."
                            ),
                            "suggested_action": f"Consider switching to {best} to exploit {weakness}",
                        })

            # --- 4. Opponent midfield outnumbered ---
            team_mid = FORMATION_WEAKNESS_MAP.get(formation, {}).get("midfield_count", 4)
            opp_mid = FORMATION_WEAKNESS_MAP.get(opp_formation, {}).get("midfield_count", 4)
            if team_mid > opp_mid + 1:
                opportunities.append({
                    "type": "midfield_overload",
                    "team": team,
                    "priority": "medium",
                    "description": (
                        f"Midfield numerical advantage: {team_mid} vs opponent's {opp_mid}. "
                        f"Can dominate possession and control tempo in central areas."
                    ),
                    "suggested_action": "Focus play through the centre, use midfield superiority to progress the ball",
                })

            # --- 5. Set piece advantage ---
            team_height = _safe_get(context.avg_height_advantage, team, 0.0)
            team_corners = _safe_get(context.corners, team, 0)
            if team_height > 0 and team_corners > 3:
                opportunities.append({
                    "type": "set_piece_advantage",
                    "team": team,
                    "priority": "medium",
                    "description": (
                        f"Height advantage at set pieces with {team_corners} corners won. "
                        f"Set pieces should be a primary attacking route."
                    ),
                    "suggested_action": "Prioritise delivery into the box from set pieces, target near and far post",
                })

            # --- 6. Time-based opportunity (late goals tendency) ---
            if minute >= 75:
                goal_diff = context.score.get(team, 0) - context.score.get(opp, 0)
                if goal_diff <= 0:
                    opportunities.append({
                        "type": "late_game_push",
                        "team": team,
                        "priority": "high" if goal_diff < 0 else "medium",
                        "description": (
                            f"Minutes 75-90 historically produce more goals due to fatigue and "
                            f"tactical shifts. The match is open for a late push."
                        ),
                        "suggested_action": (
                            "Fresh attacking substitutions, increase tempo, take calculated risks"
                        ),
                    })

            # --- 7. Substitution opportunity based on fatigue ---
            team_fatigue = context.player_fatigue.get(team, 0.0)
            subs_made = _safe_get(context.substitutions_made, team, 0)
            max_subs = 5  # modern rules allow 5 substitutions
            if team_fatigue > 0.55 and subs_made < max_subs and minute > 50:
                opportunities.append({
                    "type": "substitution_opportunity",
                    "team": team,
                    "priority": "medium" if team_fatigue < 0.7 else "high",
                    "description": (
                        f"Team fatigue at {team_fatigue:.0%} with {max_subs - subs_made} substitutions remaining. "
                        f"Fresh legs can provide an energy boost."
                    ),
                    "suggested_action": "Identify the most fatigued positions and bring on replacements",
                })

        return opportunities

    # ------------------------------------------------------------------
    # Advice opportunity identification and routing
    # ------------------------------------------------------------------

    def _identify_advice_opportunities(
        self, context: MatchContext, analysis: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Identify opportunities for tactical advice from the analysis results."""
        opportunities: List[Dict[str, Any]] = []

        # --- Formation effectiveness ---
        formation_eff = analysis.get("formation_effectiveness", {})
        for team, data in formation_eff.items():
            if isinstance(data, dict) and data.get("is_underperforming", False):
                opportunities.append({
                    "type": "formation_change",
                    "team": team,
                    "priority": "high",
                    "reasoning": (
                        f"Formation effectiveness is low ({data['score']:.2f}). "
                        f"Breakdown: matchup={data['breakdown']['matchup_score']:.2f}, "
                        f"score_alignment={data['breakdown']['score_alignment']:.2f}, "
                        f"possession={data['breakdown']['possession_alignment']:.2f}, "
                        f"chances={data['breakdown']['chance_creation_score']:.2f}"
                    ),
                    "analysis_data": data,
                })

        # --- Tactical risks -> advice ---
        for risk in analysis.get("tactical_risks", []):
            severity = risk.get("severity", "low")
            if severity in ("critical", "high"):
                prio = "critical" if severity == "critical" else "high"
                opportunities.append({
                    "type": "risk_mitigation",
                    "team": risk["team"],
                    "priority": prio,
                    "reasoning": risk["description"],
                    "risk_data": risk,
                })

        # --- Opportunities ---
        for opp in analysis.get("opportunities", []):
            if opp.get("priority") in ("critical", "high"):
                opportunities.append({
                    "type": opp["type"],
                    "team": opp["team"],
                    "priority": opp["priority"],
                    "reasoning": opp["description"],
                    "opportunity_data": opp,
                })

        # --- Sterile possession ---
        poss_quality = analysis.get("possession_quality", {})
        for team, data in poss_quality.items():
            if isinstance(data, dict) and data.get("is_sterile_possession", False):
                opportunities.append({
                    "type": "pressing_opportunity",
                    "team": team,
                    "priority": "medium",
                    "reasoning": data["reasoning"],
                })

        # --- Momentum shift ---
        momentum = analysis.get("momentum_analysis", {})
        for team, data in momentum.items():
            if isinstance(data, dict):
                shift = data.get("shift")
                if shift and shift["direction"] == "negative_swing":
                    opportunities.append({
                        "type": "momentum_management",
                        "team": team,
                        "priority": "high",
                        "reasoning": shift["description"],
                    })

        return opportunities

    # ------------------------------------------------------------------
    # Advice generation
    # ------------------------------------------------------------------

    def _generate_tactical_advice(
        self, context: MatchContext, opportunity: Dict[str, Any]
    ) -> Optional[TacticalAdvice]:
        """Route opportunity to the correct advice generator."""
        advice_type = opportunity["type"]
        team = opportunity["team"]
        priority = opportunity["priority"]
        reasoning = opportunity["reasoning"]

        generators = {
            "formation_change": self._generate_formation_advice,
            "formation_change_opportunity": self._generate_formation_advice,
            "substitution_opportunity": self._generate_substitution_advice,
            "pressing_opportunity": self._generate_pressing_advice,
            "opponent_fatigue_opportunity": self._generate_pressing_advice,
            "opponent_press_dropping": self._generate_pressing_advice,
            "risk_mitigation": self._generate_risk_mitigation_advice,
            "counter_attack_vulnerability": self._generate_risk_mitigation_advice,
            "numerical_advantage": self._generate_formation_advice,
            "momentum_management": self._generate_momentum_advice,
            "late_game_push": self._generate_substitution_advice,
        }

        generator = generators.get(advice_type, self._generate_generic_advice)
        return generator(context, team, priority, reasoning, opportunity)

    # ------------------------------------------------------------------
    # Formation Advice -- Context-Aware
    # ------------------------------------------------------------------

    def _generate_formation_advice(
        self,
        context: MatchContext,
        team: str,
        priority: str,
        reasoning: str,
        opportunity: Optional[Dict[str, Any]] = None,
    ) -> TacticalAdvice:
        """
        Generate context-aware formation change advice:
        - Suggests formations that counter the opponent's current formation
        - Explains WHY each suggestion works
        - Includes risk assessment for each option
        - Suggests positional changes within the formation
        """
        opp = _other_team(team)
        current_formation = context.formations.get(team, "4-4-2")
        opp_formation = context.formations.get(opp, "4-4-2")
        goal_diff = context.score.get(team, 0) - context.score.get(opp, 0)
        minute = context.minute
        fatigue = context.player_fatigue.get(team, 0.0)

        opp_weakness = FORMATION_WEAKNESS_MAP.get(opp_formation, {})
        exploiters = opp_weakness.get("exploited_by", [])
        opp_weakness_desc = opp_weakness.get("weakness", "no known specific weakness")

        alternatives: List[Dict[str, Any]] = []

        # Score candidate formations
        candidates = list(FORMATION_ATTACKING_POTENTIAL.keys())
        candidate_scores: List[Tuple[str, float, str, str]] = []

        for candidate in candidates:
            if candidate == current_formation:
                continue

            matchup_mod = FORMATION_MATCHUP_MODIFIER.get((candidate, opp_formation), 1.0)
            atk_pot = FORMATION_ATTACKING_POTENTIAL.get(candidate, 1.2)
            def_sol = FORMATION_DEFENSIVE_SOLIDITY.get(candidate, 0.5)

            # Score based on match state
            if goal_diff < 0:
                # Losing: prioritise attacking potential
                score = 0.5 * (matchup_mod - 0.8) * 5 + 0.4 * atk_pot / 1.6 + 0.1 * def_sol
            elif goal_diff > 0:
                # Winning: prioritise defensive solidity
                score = 0.4 * (matchup_mod - 0.8) * 5 + 0.2 * atk_pot / 1.6 + 0.4 * def_sol
            else:
                # Drawing: balanced
                score = 0.5 * (matchup_mod - 0.8) * 5 + 0.3 * atk_pot / 1.6 + 0.2 * def_sol

            # Bonus for formations that exploit the opponent
            if candidate in exploiters:
                score += 0.3

            # Penalty for fatigue-heavy formations when tired
            if candidate in FORMATION_THREE_AT_BACK and fatigue > 0.6:
                score -= 0.2

            # Determine risk
            risk_desc = ""
            if def_sol < 0.45:
                risk_desc = f"Exposes the defence (solidity: {def_sol:.0%})"
            elif atk_pot < 1.0:
                risk_desc = f"Limited attacking output (potential: {atk_pot:.2f} xG/90)"

            # Why this formation works
            why = []
            if candidate in exploiters:
                why.append(f"Exploits opponent's {opp_formation} weakness: {opp_weakness_desc}")
            if matchup_mod > 1.0:
                why.append(f"Favourable matchup modifier ({matchup_mod:.2f}x)")
            if goal_diff < 0 and atk_pot > 1.3:
                why.append(f"High attacking potential ({atk_pot:.2f} xG/90) needed when trailing")
            if goal_diff > 0 and def_sol > 0.65:
                why.append(f"Strong defensive solidity ({def_sol:.0%}) to protect the lead")

            candidate_scores.append((candidate, score, "; ".join(why) if why else "General tactical adjustment", risk_desc))

        # Sort by score descending and take top 3
        candidate_scores.sort(key=lambda x: x[1], reverse=True)
        top_candidates = candidate_scores[:3]

        best_formation = top_candidates[0][0] if top_candidates else "4-3-3"
        best_reason = top_candidates[0][2] if top_candidates else "Versatile formation"

        for cand, score, why, risk in top_candidates:
            positional_changes = self._suggest_positional_changes(current_formation, cand, context, team)
            alternatives.append({
                "formation": cand,
                "score": round(score, 3),
                "reasoning": why,
                "risk_assessment": risk or "Low risk",
                "positional_changes": positional_changes,
            })

        # Determine confidence based on how much better the best option is
        confidence = _clamp(0.5 + (top_candidates[0][1] if top_candidates else 0) * 0.3, 0.4, 0.95)

        return TacticalAdvice(
            advice_id=f"formation_{team}_{context.minute}",
            match_id=context.match_id,
            minute=context.minute,
            advice_type=AdviceType.FORMATION_CHANGE,
            priority=AdvicePriority(priority),
            title=f"Switch to {best_formation} - {team.replace('team', 'Team ')}",
            description=(
                f"Switch from {current_formation} to {best_formation} to exploit opponent's "
                f"{opp_formation}. {best_reason}."
            ),
            reasoning=reasoning,
            expected_impact=round(_clamp(confidence * 0.8 + 0.1), 2),
            confidence=round(confidence, 2),
            urgency_minutes=5 if goal_diff >= 0 else 3,
            alternatives=alternatives,
            supporting_data={
                "current_formation": current_formation,
                "opponent_formation": opp_formation,
                "opponent_weakness": opp_weakness_desc,
                "score_state": goal_diff,
            },
        )

    def _suggest_positional_changes(
        self, from_formation: str, to_formation: str, context: MatchContext, team: str
    ) -> List[str]:
        """Suggest specific positional changes when transitioning between formations."""
        changes: List[str] = []

        from_def = FORMATION_DEFENDER_COUNT.get(from_formation, 4)
        to_def = FORMATION_DEFENDER_COUNT.get(to_formation, 4)
        from_atk = FORMATION_ATTACKER_COUNT.get(from_formation, 2)
        to_atk = FORMATION_ATTACKER_COUNT.get(to_formation, 2)

        if to_def > from_def:
            changes.append(
                f"Add {to_def - from_def} defender(s): drop a midfielder into the backline"
            )
        elif to_def < from_def:
            changes.append(
                f"Push {from_def - to_def} defender(s) forward into midfield to create overloads"
            )

        if to_atk > from_atk:
            changes.append(
                f"Add {to_atk - from_atk} attacker(s): push a midfielder into the forward line"
            )
        elif to_atk < from_atk:
            changes.append(
                f"Drop {from_atk - to_atk} attacker(s) deeper to strengthen midfield"
            )

        # Formation-specific advice
        if to_formation in FORMATION_THREE_AT_BACK and from_formation not in FORMATION_THREE_AT_BACK:
            changes.append("Fullbacks become wing-backs: must cover entire flank offensively and defensively")
        if from_formation in FORMATION_THREE_AT_BACK and to_formation not in FORMATION_THREE_AT_BACK:
            changes.append("Wing-backs become fullbacks: prioritise defensive positioning")

        if "3" in to_formation.split("-")[-1]:  # e.g. 4-3-3, 3-4-3
            changes.append("Wingers should hug the touchline to stretch the opponent wide")
        if to_formation == "4-2-3-1":
            changes.append("Number 10 should float between the lines to receive between opponent's midfield and defence")

        return changes

    # ------------------------------------------------------------------
    # Substitution Advice -- Smart
    # ------------------------------------------------------------------

    def _generate_substitution_advice(
        self,
        context: MatchContext,
        team: str,
        priority: str,
        reasoning: str,
        opportunity: Optional[Dict[str, Any]] = None,
    ) -> TacticalAdvice:
        """
        Smart substitution advice:
        - Identify which positions need fresh legs
        - Suggest player TYPE based on tactical need
        - Optimal timing
        - Consider opponent's upcoming tactical window
        """
        opp = _other_team(team)
        minute = context.minute
        fatigue = context.player_fatigue.get(team, 0.0)
        goal_diff = context.score.get(team, 0) - context.score.get(opp, 0)
        formation = context.formations.get(team, "4-4-2")
        subs_made = _safe_get(context.substitutions_made, team, 0)
        remaining_subs = max(0, 5 - subs_made)

        # --- Determine which positions need fresh legs ---
        positions_needing_subs: List[Dict[str, Any]] = []

        # Wing-backs in 3-at-back tire fastest
        if formation in FORMATION_THREE_AT_BACK:
            positions_needing_subs.append({
                "position": "wing-back",
                "reason": "Wing-backs in 3-at-back cover the most ground and tire fastest",
                "urgency": "high" if fatigue > 0.65 else "medium",
            })

        # High pressing means midfielders tire
        pressing = _safe_get(context.pressing_intensity, team, 0.5)
        if pressing > 0.6 and fatigue > 0.5:
            positions_needing_subs.append({
                "position": "central midfielder",
                "reason": "High pressing intensity has exhausted central midfielders",
                "urgency": "high" if fatigue > 0.7 else "medium",
            })

        # --- Determine player TYPE based on tactical need ---
        alternatives: List[Dict[str, Any]] = []

        if goal_diff < 0:
            # Losing: need attacking impetus
            alternatives.append({
                "player_type": "Pacy forward / winger",
                "reasoning": (
                    f"Trailing by {abs(goal_diff)}: need pace to stretch a tiring opponent. "
                    f"A fresh, fast attacker can exploit spaces behind the defensive line."
                ),
                "position_target": "forward or wing",
            })
            alternatives.append({
                "player_type": "Creative midfielder / playmaker",
                "reasoning": "Need creativity to unlock a compact defence. Fresh legs in the number 10 role.",
                "position_target": "attacking midfield",
            })
        elif goal_diff > 0:
            # Winning: need solidity
            alternatives.append({
                "player_type": "Defensive midfielder / holding player",
                "reasoning": (
                    f"Leading by {goal_diff}: fresh defensive midfielder to protect the lead "
                    f"and add energy to the press."
                ),
                "position_target": "defensive midfield",
            })
            alternatives.append({
                "player_type": "Experienced defender",
                "reasoning": "Calm presence at the back to see out the game",
                "position_target": "centre-back or fullback",
            })
        else:
            # Drawing: balanced approach
            alternatives.append({
                "player_type": "Box-to-box midfielder",
                "reasoning": "Fresh energy across midfield to tip the balance",
                "position_target": "central midfield",
            })
            alternatives.append({
                "player_type": "Impact substitute (forward)",
                "reasoning": "Fresh attacking threat to try to win the match",
                "position_target": "forward",
            })

        # --- Optimal timing ---
        if fatigue > 0.75:
            timing = "immediately"
            timing_reasoning = "Fatigue is critical -- delaying risks injury and performance collapse"
        elif minute < 55:
            timing = f"minute {max(minute + 5, 55)}"
            timing_reasoning = "Too early for maximum impact; wait until the 55-60 minute window"
        elif minute < 70:
            timing = f"minute {minute}-{minute + 5}"
            timing_reasoning = "Optimal substitution window: enough time for the sub to make an impact"
        elif minute < 80:
            timing = "now"
            timing_reasoning = "Approaching the last 10 minutes -- substitute now for maximum remaining impact"
        else:
            timing = "immediately"
            timing_reasoning = "Final minutes -- every second counts, make the change now"

        # --- Opponent tactical window consideration ---
        opp_subs = _safe_get(context.substitutions_made, opp, 0)
        opp_context = ""
        if opp_subs < 3 and minute > 55:
            opp_context = (
                f" Note: opponent has {5 - opp_subs} substitutions remaining -- "
                f"expect tactical changes from them soon. Consider reacting accordingly."
            )

        description = (
            f"Make substitution at {timing}. "
            f"Priority position: {positions_needing_subs[0]['position'] if positions_needing_subs else 'most fatigued player'}. "
            f"{timing_reasoning}.{opp_context}"
        )

        return TacticalAdvice(
            advice_id=f"substitution_{team}_{context.minute}",
            match_id=context.match_id,
            minute=context.minute,
            advice_type=AdviceType.SUBSTITUTION,
            priority=AdvicePriority(priority),
            title=f"Substitution Recommended - {team.replace('team', 'Team ')}",
            description=description,
            reasoning=reasoning,
            expected_impact=round(_clamp(0.4 + (fatigue - 0.4) * 0.8), 2),
            confidence=round(_clamp(0.5 + fatigue * 0.4), 2),
            urgency_minutes=3 if fatigue > 0.7 else 8,
            alternatives=alternatives,
            supporting_data={
                "fatigue": fatigue,
                "remaining_subs": remaining_subs,
                "optimal_timing": timing,
                "positions_needing_subs": positions_needing_subs,
                "goal_difference": goal_diff,
            },
        )

    # ------------------------------------------------------------------
    # Pressing Advice -- Tactical
    # ------------------------------------------------------------------

    def _generate_pressing_advice(
        self,
        context: MatchContext,
        team: str,
        priority: str,
        reasoning: str,
        opportunity: Optional[Dict[str, Any]] = None,
    ) -> TacticalAdvice:
        """
        Tactical pressing advice:
        - Recommend intensity based on score state, fatigue, opponent style
        - Suggest pressing triggers
        - Identify pressing traps
        - Warn about sustainability
        """
        opp = _other_team(team)
        minute = context.minute
        fatigue = context.player_fatigue.get(team, 0.0)
        goal_diff = context.score.get(team, 0) - context.score.get(opp, 0)
        current_pressing = _safe_get(context.pressing_intensity, team, 0.5)
        opp_formation = context.formations.get(opp, "4-4-2")
        opp_poss_tendency = FORMATION_POSSESSION_TENDENCY.get(opp_formation, 0.5)
        opp_fatigue = context.player_fatigue.get(opp, 0.0)

        # --- Determine recommended intensity ---
        if goal_diff < 0 and minute > 70 and fatigue < 0.7:
            recommended_intensity = "high"
            intensity_value = 0.8
            intensity_reasoning = (
                f"Trailing with {90 - minute} minutes left. High press to win the ball "
                f"in dangerous areas. Fatigue is still manageable ({fatigue:.0%})."
            )
        elif goal_diff < 0 and fatigue > 0.7:
            recommended_intensity = "selective"
            intensity_value = 0.5
            intensity_reasoning = (
                f"Trailing but fatigued ({fatigue:.0%}). Cannot sustain high press. "
                f"Use selective pressing on opponent's weaker foot or backward passes."
            )
        elif goal_diff > 0 and minute > 75:
            recommended_intensity = "low"
            intensity_value = 0.3
            intensity_reasoning = (
                f"Protecting the lead in final minutes. Drop into a mid-block, "
                f"conserve energy, and press only when the opponent enters the final third."
            )
        elif goal_diff > 0 and opp_fatigue > 0.6:
            recommended_intensity = "medium-high"
            intensity_value = 0.65
            intensity_reasoning = (
                f"Opponent is fatigued ({opp_fatigue:.0%}). Moderate pressing will force errors "
                f"without overexerting your own players."
            )
        elif fatigue > 0.6:
            recommended_intensity = "low-medium"
            intensity_value = 0.4
            intensity_reasoning = (
                f"Team fatigue is elevated ({fatigue:.0%}). Reduce pressing to conserve energy. "
                f"Focus on compactness and positional discipline."
            )
        else:
            recommended_intensity = "medium"
            intensity_value = 0.55
            intensity_reasoning = "Balanced pressing intensity appropriate for the current match state."

        # --- Pressing triggers ---
        triggers: List[str] = []
        if opp_poss_tendency > 0.55:
            triggers.append(
                "Press on backward passes to the goalkeeper or centre-backs -- "
                "possession-oriented teams are vulnerable when forced backward"
            )
        triggers.append("Press immediately on a poor first touch or miscontrolled pass")
        if opp_fatigue > 0.5:
            triggers.append(
                "Press on the switch of play -- tired opponents are slow to transition laterally"
            )
        if minute > 70:
            triggers.append(
                "Press when opponent receives in their own half -- less time to recover if dispossessed"
            )

        # --- Pressing traps ---
        traps: List[str] = []
        opp_width = FORMATION_WEAKNESS_MAP.get(opp_formation, {}).get("width_coverage", 0.6)
        if opp_width < 0.6:
            traps.append(
                f"Force play to the flanks: opponent's {opp_formation} is narrow ({opp_width:.0%} width). "
                f"Overload the touchline and win the ball in wide areas."
            )
        if opp_poss_tendency > 0.55:
            traps.append(
                "Set a pressing trap in midfield: show the pass inside, then close down aggressively "
                "to win the ball in a congested central zone"
            )

        # --- Sustainability warning ---
        sustainability_minutes = 90 - minute
        if intensity_value > 0.6:
            if fatigue > 0.5:
                fatigue_rate = fatigue / max(minute, 1)
                collapse_at = min(90, int(minute + (0.80 - fatigue) / max(fatigue_rate, 0.001)))
                sustainability_minutes = max(0, collapse_at - minute)
            else:
                sustainability_minutes = min(25, 90 - minute)

        sustainability_warning = ""
        if sustainability_minutes < 15 and intensity_value > 0.6:
            sustainability_warning = (
                f"WARNING: Current pressing intensity is sustainable for approximately "
                f"{sustainability_minutes} minutes before fatigue becomes critical. "
                f"Plan to reduce intensity after that window."
            )

        description = (
            f"Adjust pressing to {recommended_intensity} ({intensity_value:.0%}). "
            f"{intensity_reasoning}"
        )
        if sustainability_warning:
            description += f" {sustainability_warning}"

        alternatives = [
            {
                "intensity": recommended_intensity,
                "value": intensity_value,
                "triggers": triggers,
                "pressing_traps": traps,
                "sustainability_minutes": sustainability_minutes,
            }
        ]

        return TacticalAdvice(
            advice_id=f"pressing_{team}_{context.minute}",
            match_id=context.match_id,
            minute=context.minute,
            advice_type=AdviceType.PRESSING_ADJUSTMENT,
            priority=AdvicePriority(priority),
            title=f"Adjust Pressing to {recommended_intensity.title()} - {team.replace('team', 'Team ')}",
            description=description,
            reasoning=reasoning,
            expected_impact=round(_clamp(abs(intensity_value - current_pressing) * 1.5), 2),
            confidence=round(_clamp(0.6 + abs(intensity_value - current_pressing) * 0.3), 2),
            urgency_minutes=2,
            alternatives=alternatives,
            supporting_data={
                "current_pressing": current_pressing,
                "recommended_intensity": intensity_value,
                "fatigue": fatigue,
                "opponent_fatigue": opp_fatigue,
                "sustainability_minutes": sustainability_minutes,
            },
        )

    # ------------------------------------------------------------------
    # Risk Mitigation Advice
    # ------------------------------------------------------------------

    def _generate_risk_mitigation_advice(
        self,
        context: MatchContext,
        team: str,
        priority: str,
        reasoning: str,
        opportunity: Optional[Dict[str, Any]] = None,
    ) -> TacticalAdvice:
        """Generate advice to mitigate identified tactical risks."""
        risk_data = opportunity.get("risk_data", {}) if opportunity else {}
        risk_type = risk_data.get("type", "unknown")
        mitigation = risk_data.get("mitigation", "Review tactical setup")

        # Determine advice type based on risk
        if risk_type in ("exposed_flanks", "counter_attack_vulnerability", "high_line_fatigue"):
            advice_type = AdviceType.DEFENSIVE_LINE
        elif risk_type == "card_risk":
            advice_type = AdviceType.PRESSING_ADJUSTMENT
        elif risk_type == "numerical_disadvantage":
            advice_type = AdviceType.FORMATION_CHANGE
        elif risk_type == "too_defensive_when_losing":
            advice_type = AdviceType.FORMATION_CHANGE
        else:
            advice_type = AdviceType.POSITIONING_CHANGE

        # Build alternatives
        alternatives: List[Dict[str, Any]] = []
        if risk_type == "exposed_flanks":
            alternatives = [
                {"action": "Drop wing-backs deeper", "risk": "Reduces attacking width"},
                {"action": "Switch to 4-at-back", "risk": "Requires structural change mid-game"},
                {"action": "Narrow the midfield to cover flanks", "risk": "Cedes wide areas to opponent"},
            ]
        elif risk_type == "counter_attack_vulnerability":
            alternatives = [
                {"action": "Keep one midfielder as a sitting player", "risk": "Reduces midfield dynamism"},
                {"action": "Lower the defensive line", "risk": "Compresses midfield space"},
                {"action": "Switch to formation with holding midfielder", "risk": "May lose attacking impetus"},
            ]
        elif risk_type == "too_defensive_when_losing":
            opp = _other_team(team)
            opp_formation = context.formations.get(opp, "4-4-2")
            opp_weak = FORMATION_WEAKNESS_MAP.get(opp_formation, {})
            exploiters = opp_weak.get("exploited_by", ["4-3-3"])
            alternatives = [
                {
                    "action": f"Switch to {exploiters[0]}",
                    "risk": "Opens up defensively but necessary when trailing",
                }
            ]
        elif risk_type == "numerical_disadvantage":
            alternatives = [
                {"action": "Switch to 5-4-1 compact block", "risk": "Very limited attacking threat"},
                {"action": "Switch to 4-4-1 and counter-attack", "risk": "Must be disciplined"},
            ]

        return TacticalAdvice(
            advice_id=f"risk_{team}_{context.minute}",
            match_id=context.match_id,
            minute=context.minute,
            advice_type=advice_type,
            priority=AdvicePriority(priority),
            title=f"Risk Alert: {risk_type.replace('_', ' ').title()} - {team.replace('team', 'Team ')}",
            description=f"{reasoning}. Recommended action: {mitigation}",
            reasoning=reasoning,
            expected_impact=0.75,
            confidence=0.85,
            urgency_minutes=2 if priority == "critical" else 5,
            alternatives=alternatives,
            supporting_data=risk_data,
        )

    # ------------------------------------------------------------------
    # Momentum Management Advice
    # ------------------------------------------------------------------

    def _generate_momentum_advice(
        self,
        context: MatchContext,
        team: str,
        priority: str,
        reasoning: str,
        opportunity: Optional[Dict[str, Any]] = None,
    ) -> TacticalAdvice:
        """Generate advice to manage or reverse momentum shifts."""
        minute = context.minute
        goal_diff = context.score.get(team, 0) - context.score.get(_other_team(team), 0)

        alternatives: List[Dict[str, Any]] = []

        # Momentum is going against us
        if goal_diff >= 0:
            # We're not losing, but momentum is shifting
            alternatives = [
                {
                    "action": "Slow the game down: take time over set pieces, goalkeeper holds the ball",
                    "reasoning": "Breaking the opponent's rhythm stops their momentum",
                },
                {
                    "action": "Make a tactical substitution to change the game's dynamic",
                    "reasoning": "A fresh player changes the tempo and forces the opponent to readjust",
                },
                {
                    "action": "Change the formation shape to disrupt the opponent's patterns",
                    "reasoning": "Even a small positional tweak forces the opponent to re-read the game",
                },
            ]
        else:
            # Losing and momentum against us -- need drastic action
            alternatives = [
                {
                    "action": "Double substitution with attacking players",
                    "reasoning": "Shock the game into a new pattern, fresh energy and tactical surprise",
                },
                {
                    "action": "Switch to a high pressing system to force turnovers",
                    "reasoning": "Aggression can reverse momentum, even at the cost of energy",
                },
                {
                    "action": "Change formation to a more direct system",
                    "reasoning": "Bypass the midfield battle entirely, play direct to forwards",
                },
            ]

        return TacticalAdvice(
            advice_id=f"momentum_{team}_{context.minute}",
            match_id=context.match_id,
            minute=context.minute,
            advice_type=AdviceType.MOMENTUM_MANAGEMENT,
            priority=AdvicePriority(priority),
            title=f"Momentum Shift Warning - {team.replace('team', 'Team ')}",
            description=(
                f"Momentum is shifting against {team.replace('team', 'Team ')}. "
                f"Immediate tactical intervention recommended to arrest the slide."
            ),
            reasoning=reasoning,
            expected_impact=0.6,
            confidence=0.7,
            urgency_minutes=3,
            alternatives=alternatives,
        )

    # ------------------------------------------------------------------
    # Generic Advice (fallback)
    # ------------------------------------------------------------------

    def _generate_generic_advice(
        self,
        context: MatchContext,
        team: str,
        priority: str,
        reasoning: str,
        opportunity: Optional[Dict[str, Any]] = None,
    ) -> TacticalAdvice:
        """Generate generic tactical advice as a fallback."""
        return TacticalAdvice(
            advice_id=f"generic_{team}_{context.minute}",
            match_id=context.match_id,
            minute=context.minute,
            advice_type=AdviceType.POSITIONING_CHANGE,
            priority=AdvicePriority(priority),
            title=f"Tactical Adjustment - {team.replace('team', 'Team ')}",
            description=reasoning,
            reasoning=reasoning,
            expected_impact=0.5,
            confidence=0.6,
            urgency_minutes=5,
            alternatives=[],
        )

    # ------------------------------------------------------------------
    # Half-Time Report
    # ------------------------------------------------------------------

    def generate_half_time_report(
        self, context: MatchContext, team: str
    ) -> Dict[str, Any]:
        """
        Generate a comprehensive half-time report:
        - What worked well and what didn't
        - Specific adjustments for second half
        - Opponent's likely adjustments
        - Priority-ranked action items for the coach
        """
        opp = _other_team(team)
        formation = context.formations.get(team, "4-4-2")
        opp_formation = context.formations.get(opp, "4-4-2")
        goal_diff = context.score.get(team, 0) - context.score.get(opp, 0)
        poss = context.possession.get(team, 0.5)
        fatigue = context.player_fatigue.get(team, 0.0)

        # Run full analysis
        analysis = self._analyze_current_tactics(context)

        formation_eff = analysis["formation_effectiveness"].get(team, {})
        poss_quality = analysis["possession_quality"].get(team, {})
        momentum_data = analysis["momentum_analysis"].get(team, {})
        fatigue_data = analysis["fatigue_impact"].get(team, {})

        # --- What worked well ---
        positives: List[str] = []
        if isinstance(formation_eff, dict) and formation_eff.get("score", 0) > 0.55:
            positives.append(
                f"Formation ({formation}) has been effective (score: {formation_eff['score']:.2f})"
            )
        if poss > 0.55 and isinstance(poss_quality, dict) and not poss_quality.get("is_sterile_possession"):
            positives.append(
                f"Good possession quality ({poss:.0%}) with meaningful attacking presence"
            )
        if isinstance(momentum_data, dict) and momentum_data.get("direction") == "positive":
            positives.append("Positive momentum heading into half-time")
        shots_on = _safe_get(context.shots_on_target, team, 0)
        if shots_on > 2:
            positives.append(f"Threatening with {shots_on} shots on target")
        if goal_diff > 0:
            positives.append(f"Leading by {goal_diff} goal(s) -- the tactical plan is working")
        if not positives:
            positives.append("Need to find a new approach -- first half performance was below expectations")

        # --- What didn't work ---
        negatives: List[str] = []
        if isinstance(poss_quality, dict) and poss_quality.get("is_sterile_possession"):
            negatives.append(
                f"Sterile possession: {poss:.0%} of the ball but only "
                f"{_safe_get(context.chances_created, team, 0)} chances created"
            )
        if isinstance(formation_eff, dict) and formation_eff.get("is_underperforming"):
            negatives.append(
                f"Formation ({formation}) is underperforming against opponent's {opp_formation}"
            )
        chances_conceded = _safe_get(context.chances_conceded, team, 0)
        if chances_conceded > 3:
            negatives.append(f"Conceded {chances_conceded} chances -- defensive organisation needs improvement")
        if isinstance(momentum_data, dict) and momentum_data.get("direction") == "negative":
            negatives.append("Lost momentum in the first half, opponent was in the ascendancy")
        fouls = _safe_get(context.fouls, team, 0)
        yellows = _safe_get(context.yellow_cards, team, 0)
        if fouls > 8 or yellows >= 2:
            negatives.append(f"Disciplinary concerns: {fouls} fouls, {yellows} yellow cards")

        # --- Specific second-half adjustments ---
        adjustments: List[Dict[str, Any]] = []

        # Formation adjustment
        if isinstance(formation_eff, dict) and formation_eff.get("is_underperforming"):
            opp_weak = FORMATION_WEAKNESS_MAP.get(opp_formation, {})
            exploiters = opp_weak.get("exploited_by", [])
            if exploiters:
                adjustments.append({
                    "category": "formation",
                    "action": f"Switch to {exploiters[0]}",
                    "reasoning": (
                        f"Opponent's {opp_formation} is weak against {exploiters[0]}. "
                        f"Their weakness: {opp_weak.get('weakness', 'general')}"
                    ),
                    "priority": 1,
                })

        # Pressing adjustment
        if isinstance(fatigue_data, dict) and fatigue_data.get("is_concerning"):
            adjustments.append({
                "category": "pressing",
                "action": "Reduce pressing intensity by 20%",
                "reasoning": (
                    f"Fatigue at {fatigue_data.get('effective_fatigue', fatigue):.0%} -- "
                    f"cannot sustain first-half pressing level. "
                    f"Switch to selective pressing on triggers."
                ),
                "priority": 2,
            })

        # Substitution planning
        if fatigue > 0.4:
            adjustments.append({
                "category": "substitution",
                "action": "Plan first substitution for minute 55-60",
                "reasoning": "Proactive substitution before fatigue becomes critical",
                "priority": 3,
            })

        # Attacking adjustment if sterile possession
        if isinstance(poss_quality, dict) and poss_quality.get("is_sterile_possession"):
            adjustments.append({
                "category": "attacking",
                "action": "Increase directness: more forward passes, earlier crosses, more shots from distance",
                "reasoning": "Possession has been sterile -- need to convert ball control into chances",
                "priority": 1,
            })

        # Score-based adjustment
        if goal_diff < 0:
            adjustments.append({
                "category": "tactical",
                "action": "Increase attacking commitment -- accept more defensive risk",
                "reasoning": f"Trailing by {abs(goal_diff)}: must take more chances in the second half",
                "priority": 1,
            })
        elif goal_diff > 1:
            adjustments.append({
                "category": "tactical",
                "action": "Focus on game management -- control tempo, reduce unnecessary risks",
                "reasoning": f"Comfortable lead of {goal_diff}. Protect the advantage.",
                "priority": 2,
            })

        # Sort adjustments by priority
        adjustments.sort(key=lambda x: x["priority"])

        # --- Opponent's likely adjustments ---
        opp_likely: List[str] = []
        opp_goal_diff = -goal_diff
        if opp_goal_diff < 0:
            opp_likely.append(
                f"Opponent is trailing: expect more attacking formation, higher pressing, "
                f"and early substitutions"
            )
        if opp_goal_diff == 0:
            opp_likely.append(
                "Opponent will also be making adjustments -- expect tactical tweaks in the first 15 minutes"
            )
        if opp_goal_diff > 0:
            opp_likely.append(
                "Opponent is leading: expect them to become more conservative, drop deeper, "
                "and play on the counter"
            )

        opp_fatigue = context.player_fatigue.get(opp, 0.0)
        if opp_fatigue > 0.4:
            opp_likely.append(
                f"Opponent's fatigue ({opp_fatigue:.0%}) suggests they may make early substitutions "
                f"and reduce pressing intensity"
            )

        opp_weak = FORMATION_WEAKNESS_MAP.get(opp_formation, {})
        if opp_weak.get("weakness"):
            opp_likely.append(
                f"If opponent maintains {opp_formation}, continue targeting: {opp_weak['weakness']}"
            )

        # --- Priority action items ---
        action_items: List[Dict[str, str]] = []
        for i, adj in enumerate(adjustments[:5], 1):
            action_items.append({
                "rank": str(i),
                "action": adj["action"],
                "category": adj["category"],
                "reasoning": adj["reasoning"],
            })

        return {
            "team": team,
            "match_id": context.match_id,
            "half_time_score": {
                team: context.score.get(team, 0),
                opp: context.score.get(opp, 0),
            },
            "what_worked_well": positives,
            "what_didnt_work": negatives,
            "second_half_adjustments": adjustments,
            "opponent_likely_adjustments": opp_likely,
            "priority_action_items": action_items,
            "formation_effectiveness": formation_eff,
            "possession_quality": poss_quality,
            "momentum": momentum_data,
            "fatigue_status": fatigue_data,
            "overall_first_half_rating": round(
                _clamp(
                    (formation_eff.get("score", 0.5) if isinstance(formation_eff, dict) else 0.5) * 0.3
                    + (poss_quality.get("quality_score", 0.5) if isinstance(poss_quality, dict) else 0.5) * 0.3
                    + (0.5 + goal_diff * 0.15) * 0.4
                ),
                2,
            ),
        }

    # ------------------------------------------------------------------
    # Final Minutes Strategy
    # ------------------------------------------------------------------

    def generate_final_minutes_strategy(
        self, context: MatchContext, team: str
    ) -> Optional[Dict[str, Any]]:
        """
        Generate strategy for the final minutes (80+):
        - If winning: how to see out the game
        - If drawing: calculated risks for a winner
        - If losing: all-out attack options
        - Substitution strategy for final push
        """
        opp = _other_team(team)
        goal_diff = context.score.get(team, 0) - context.score.get(opp, 0)
        minute = context.minute
        remaining = max(1, 90 - minute + 3)  # +3 for stoppage time estimate
        fatigue = context.player_fatigue.get(team, 0.0)
        formation = context.formations.get(team, "4-4-2")
        subs_remaining = max(0, 5 - _safe_get(context.substitutions_made, team, 0))

        strategy: Dict[str, Any] = {
            "team": team,
            "minute": minute,
            "remaining_minutes": remaining,
            "score_state": "winning" if goal_diff > 0 else ("drawing" if goal_diff == 0 else "losing"),
            "goal_difference": goal_diff,
        }

        if goal_diff > 0:
            # --- WINNING: see out the game ---
            strategy["title"] = f"Game Management - Protect {goal_diff}-goal lead"
            strategy["primary_strategy"] = (
                f"See out the game with {remaining} minutes remaining. "
                f"Focus on defensive solidity and time management."
            )
            strategy["reasoning"] = (
                f"Leading by {goal_diff} with {remaining} minutes left. "
                f"Priority is to close out the match without conceding."
            )

            tactics: List[Dict[str, str]] = []

            # Formation adjustment
            if FORMATION_DEFENSIVE_SOLIDITY.get(formation, 0.5) < 0.6:
                tactics.append({
                    "category": "formation",
                    "action": "Switch to a more defensive formation (5-4-1 or 5-3-2)",
                    "detail": "Add an extra defender to create a compact, hard-to-break-down block",
                })

            # Time management
            tactics.append({
                "category": "time_management",
                "action": "Slow down the tempo",
                "detail": (
                    "Take time over goal kicks, throw-ins, and free kicks. "
                    "Keep possession in safe areas. Run the ball into corners."
                ),
            })

            # Pressing
            tactics.append({
                "category": "pressing",
                "action": "Drop to a deep block",
                "detail": (
                    "Only press in the final third when the opponent enters your half. "
                    "Stay compact, force the opponent to play around you."
                ),
            })

            # Substitutions
            if subs_remaining > 0:
                sub_advice = []
                if subs_remaining >= 2:
                    sub_advice.append(
                        "Use remaining subs to waste time (substitution process takes ~30 seconds each)"
                    )
                sub_advice.append("Bring on a defensive midfielder or centre-back for a forward")
                if fatigue > 0.6:
                    sub_advice.append("Replace the most fatigued outfield player to reduce error risk")
                tactics.append({
                    "category": "substitution",
                    "action": f"Make {min(subs_remaining, 2)} defensive substitution(s)",
                    "detail": "; ".join(sub_advice),
                })

            strategy["tactics"] = tactics
            strategy["expected_impact"] = 0.7
            strategy["confidence"] = 0.8
            strategy["risk_level"] = "low"
            strategy["alternatives"] = [
                {
                    "approach": "Counter-attacking",
                    "description": (
                        "Instead of pure defence, keep one fast player up front for counters. "
                        "Opponent will commit players forward -- exploit the space behind."
                    ),
                    "risk": "Slightly more open, but can kill the game with a second/third goal",
                }
            ]

        elif goal_diff == 0:
            # --- DRAWING: calculated risks ---
            strategy["title"] = "Push for the Winner"
            strategy["primary_strategy"] = (
                f"Drawing with {remaining} minutes remaining. "
                f"Take calculated risks to win the match without becoming exposed."
            )
            strategy["reasoning"] = (
                "A draw may not be satisfactory. Calculated tactical risks can "
                "create a winning opportunity without fully compromising defensively."
            )

            tactics = []

            # Attacking formation shift
            if FORMATION_ATTACKING_POTENTIAL.get(formation, 1.2) < 1.3:
                tactics.append({
                    "category": "formation",
                    "action": "Shift to a more attacking formation (4-3-3 or 3-4-3)",
                    "detail": "Extra attacker creates overloads and more chance creation",
                })

            # Increase tempo
            tactics.append({
                "category": "attacking",
                "action": "Increase tempo and directness",
                "detail": (
                    "Play more direct balls forward, take shots from distance, "
                    "and increase crossing volume. Fortune favours the brave."
                ),
            })

            # Substitutions
            if subs_remaining > 0:
                tactics.append({
                    "category": "substitution",
                    "action": "Bring on an impact attacker",
                    "detail": (
                        "Fresh, pacy forward to stretch a tiring defence. "
                        "Also consider a set-piece specialist if corner count is high."
                    ),
                })

            # Pressing
            if fatigue < 0.7:
                tactics.append({
                    "category": "pressing",
                    "action": "Increase pressing for the next 5-7 minutes",
                    "detail": (
                        "Short burst of intense pressing to force a turnover in a dangerous area. "
                        "Sustainable for ~5-7 minutes at this fatigue level."
                    ),
                })

            # Risk management
            tactics.append({
                "category": "defensive",
                "action": "Keep one holding midfielder disciplined",
                "detail": (
                    "Even while pushing forward, ensure one player stays back to prevent counter-attacks. "
                    "A draw is better than a loss."
                ),
            })

            strategy["tactics"] = tactics
            strategy["expected_impact"] = 0.55
            strategy["confidence"] = 0.65
            strategy["risk_level"] = "medium"
            strategy["alternatives"] = [
                {
                    "approach": "Conservative",
                    "description": "Accept the draw and maintain current setup. Lower risk.",
                    "risk": "May miss the chance to win but avoids the chance of losing",
                },
                {
                    "approach": "All-out attack",
                    "description": "Commit an extra player forward, overlap fullbacks constantly",
                    "risk": "High risk of conceding on the counter, but maximises scoring chances",
                },
            ]

        else:
            # --- LOSING: all-out attack ---
            strategy["title"] = f"All-Out Attack - Need {abs(goal_diff)} goal(s)"
            strategy["primary_strategy"] = (
                f"Trailing by {abs(goal_diff)} with {remaining} minutes remaining. "
                f"Maximum attacking commitment required."
            )
            strategy["reasoning"] = (
                f"Must score {abs(goal_diff)} goal(s) in {remaining} minutes. "
                f"Defensive risk must be accepted entirely."
            )

            tactics = []

            # Formation -- most attacking option
            tactics.append({
                "category": "formation",
                "action": "Switch to 3-4-3 or 3-3-4 (if desperate)",
                "detail": (
                    "Maximum attacking players. Three at the back with wing-backs bombing forward. "
                    "Accept the defensive vulnerability."
                ),
            })

            # Goalkeeper
            if abs(goal_diff) >= 2 and remaining < 10:
                tactics.append({
                    "category": "set_piece",
                    "action": "Goalkeeper comes up for corners and free kicks",
                    "detail": "Extra body in the box for set pieces. Desperate but justified.",
                })

            # Pressing
            tactics.append({
                "category": "pressing",
                "action": "Full-court press -- press from the front relentlessly",
                "detail": (
                    "Win the ball as high as possible. Doesn't matter if energy runs out "
                    "by minute 88 -- the game is lost otherwise."
                ),
            })

            # Substitutions
            if subs_remaining > 0:
                tactics.append({
                    "category": "substitution",
                    "action": f"Make all {subs_remaining} remaining substitution(s) NOW",
                    "detail": (
                        "Bring on every available attacker and pace merchant. "
                        "No point saving substitutions when trailing in the final minutes."
                    ),
                })

            # Direct play
            tactics.append({
                "category": "attacking",
                "action": "Play as direct as possible",
                "detail": (
                    "Long balls, early crosses, shots from everywhere. Volume of chances "
                    "is the only route back. Patient build-up wastes precious time."
                ),
            })

            # Set pieces
            tactics.append({
                "category": "set_piece",
                "action": "Maximise bodies in the box for every set piece",
                "detail": (
                    "Send defenders forward for every corner and free kick. "
                    "Set pieces are a realistic route to a goal at this stage."
                ),
            })

            strategy["tactics"] = tactics
            strategy["expected_impact"] = 0.4 if abs(goal_diff) <= 1 else 0.2
            strategy["confidence"] = 0.5 if abs(goal_diff) <= 1 else 0.3
            strategy["risk_level"] = "very_high"
            strategy["alternatives"] = [
                {
                    "approach": "Controlled aggression",
                    "description": (
                        "Increase attacking intent but maintain some structure. "
                        "Score one goal first, then reassess."
                    ),
                    "risk": "Less likely to score multiple goals but less likely to concede more",
                },
            ]

        return strategy

    # ------------------------------------------------------------------
    # Session management helpers
    # ------------------------------------------------------------------

    def _add_advice_to_session(self, session: AdviceSession, advice: TacticalAdvice):
        """Add advice to active session, checking for duplicates and limits."""
        if self._is_duplicate_advice(session, advice):
            return

        session.active_advice.append(advice)

        # Limit active advice -- keep highest priority
        if len(session.active_advice) > self.max_active_advice:
            # Sort: critical > high > medium > low, then by recency
            priority_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
            session.active_advice.sort(
                key=lambda a: (priority_order.get(a.priority.value, 4), -a.minute)
            )
            session.active_advice = session.active_advice[: self.max_active_advice]

        session.advice_history.append(advice)

    def _is_duplicate_advice(self, session: AdviceSession, advice: TacticalAdvice) -> bool:
        """Check if advice is duplicate of recent advice."""
        cutoff = datetime.now() - timedelta(minutes=self.advice_cooldown)
        recent_advice = [
            a for a in session.advice_history if a.created_at > cutoff
        ]

        for recent in recent_advice:
            if (
                recent.advice_type == advice.advice_type
                and recent.match_id == advice.match_id
                and abs(recent.minute - advice.minute) < 5
            ):
                return True

        return False

    def _check_for_advice_opportunities(self, session: AdviceSession):
        """Check for immediate advice opportunities."""
        context = session.match_context
        analysis = self._analyze_current_tactics(context)
        opportunities = self._identify_advice_opportunities(context, analysis)

        for opportunity in opportunities:
            if opportunity["priority"] in ["critical", "high"]:
                advice = self._generate_tactical_advice(context, opportunity)
                if advice and advice.confidence >= self.advice_threshold:
                    self._add_advice_to_session(session, advice)

    # ------------------------------------------------------------------
    # Statistics
    # ------------------------------------------------------------------

    def get_advice_statistics(self, match_id: str) -> Dict[str, Any]:
        """Get statistics for advice given in a match."""
        if match_id not in self.active_sessions:
            return {}

        session = self.active_sessions[match_id]

        stats: Dict[str, Any] = {
            "total_advice": len(session.advice_history),
            "active_advice": len(session.active_advice),
            "advice_by_type": {},
            "advice_by_priority": {},
            "average_confidence": 0.0,
            "average_expected_impact": 0.0,
            "session_duration": (datetime.now() - session.start_time).total_seconds(),
        }

        for advice in session.advice_history:
            atype = advice.advice_type.value
            apriority = advice.priority.value
            stats["advice_by_type"][atype] = stats["advice_by_type"].get(atype, 0) + 1
            stats["advice_by_priority"][apriority] = stats["advice_by_priority"].get(apriority, 0) + 1

        if session.advice_history:
            stats["average_confidence"] = round(
                sum(a.confidence for a in session.advice_history) / len(session.advice_history), 3
            )
            stats["average_expected_impact"] = round(
                sum(a.expected_impact for a in session.advice_history) / len(session.advice_history), 3
            )

        return stats


# ---------------------------------------------------------------------------
# Global instance
# ---------------------------------------------------------------------------
realtime_advice_engine = RealTimeAdviceEngine()
