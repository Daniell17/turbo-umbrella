"""
Tactical Evolution Simulator
============================

This module implements a "what-if" engine for football tactics that allows coaches to:
1. Simulate how matches would play out with different tactical changes
2. Test strategies before implementing them in real matches
3. Get real-time tactical advice during matches
4. Analyze historical "what went wrong" scenarios
5. Predict tactical evolution and adaptation patterns

The simulator uses Poisson-based goal modeling, Markov-chain possession tracking,
continuous momentum dynamics, physiological fatigue accumulation, and knowledge-based
formation effectiveness tables to produce realistic minute-by-minute match simulations.
"""

import math
import json
import random
from typing import Dict, List, Tuple, Optional, Any, Set
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

import numpy as np
from scipy.stats import poisson

from backend.core.analysis.tactical_dna_analyzer import (
    TacticalDNA,
    TacticalGene,
    TacticalDNAAnalyzer,
    tactical_dna_analyzer,
)
from backend.core.analysis.tactical_analyzer import TacticalAnalyzer


# ---------------------------------------------------------------------------
# Enums and constants
# ---------------------------------------------------------------------------

class SimulationPhase(Enum):
    """Different phases of match simulation"""
    PRE_MATCH = "pre_match"
    FIRST_HALF = "first_half"
    HALF_TIME = "half_time"
    SECOND_HALF = "second_half"
    EXTRA_TIME = "extra_time"
    PENALTIES = "penalties"
    POST_MATCH = "post_match"


class TacticalModification(Enum):
    """Types of tactical modifications"""
    FORMATION_CHANGE = "formation_change"
    SUBSTITUTION = "substitution"
    PRESSING_ADJUSTMENT = "pressing_adjustment"
    POSITIONING_CHANGE = "positioning_change"
    SET_PIECE_ROUTINE = "set_piece_routine"
    TRANSITION_SPEED = "transition_speed"
    DEFENSIVE_LINE = "defensive_line"
    ATTACKING_WIDTH = "attacking_width"


# The set of valid modification type strings for scenario validation.
# This includes all TacticalModification values PLUS additional ad-hoc types
# that scenario templates and users may supply.
VALID_MODIFICATION_TYPES: Set[str] = {
    m.value for m in TacticalModification
} | {
    "positioning_adjustment",
    "wing_back_positions",
    "formation_adjustment",
}


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class TacticalScenario:
    """Represents a specific tactical scenario to simulate"""
    scenario_id: str
    name: str
    description: str
    modifications: List[Dict[str, Any]]
    context: Dict[str, Any]
    expected_outcome: Optional[str] = None
    confidence_level: float = 0.0
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class SimulationResult:
    """Results from a tactical simulation"""
    simulation_id: str
    scenario: TacticalScenario
    match_outcome: Dict[str, Any]
    tactical_effectiveness: Dict[str, float]
    player_performance: Dict[str, Dict[str, Any]]
    key_moments: List[Dict[str, Any]]
    tactical_evolution: List[Dict[str, Any]]
    confidence_score: float
    simulation_duration: float
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class MatchState:
    """Current state of a simulated match at a specific minute"""
    minute: int
    score: Dict[str, int]
    possession: Dict[str, float]
    formations: Dict[str, str]
    player_positions: Dict[str, List[Tuple[float, float]]]
    ball_position: Tuple[float, float]
    momentum: Dict[str, float]
    fatigue_levels: Dict[str, float]
    tactical_phase: str
    recent_events: List[Dict[str, Any]]
    # Extended state fields
    shots: Dict[str, int] = field(default_factory=lambda: {"team1": 0, "team2": 0})
    shots_on_target: Dict[str, int] = field(default_factory=lambda: {"team1": 0, "team2": 0})
    fouls: Dict[str, int] = field(default_factory=lambda: {"team1": 0, "team2": 0})
    corners: Dict[str, int] = field(default_factory=lambda: {"team1": 0, "team2": 0})
    yellow_cards: Dict[str, int] = field(default_factory=lambda: {"team1": 0, "team2": 0})
    red_cards: Dict[str, int] = field(default_factory=lambda: {"team1": 0, "team2": 0})
    injuries: Dict[str, int] = field(default_factory=lambda: {"team1": 0, "team2": 0})
    substitutions_made: Dict[str, int] = field(default_factory=lambda: {"team1": 0, "team2": 0})
    pressing_intensity: Dict[str, float] = field(default_factory=lambda: {"team1": 0.5, "team2": 0.5})
    consecutive_possession_minutes: Dict[str, int] = field(default_factory=lambda: {"team1": 0, "team2": 0})
    half_time_adjustments_applied: bool = False


# ---------------------------------------------------------------------------
# Formation effectiveness lookup tables
# ---------------------------------------------------------------------------

# Base expected goals per 90 minutes for each formation (attacking potential).
# Higher value = more attacking formation.
FORMATION_ATTACKING_POTENTIAL: Dict[str, float] = {
    "4-4-2":   1.25,
    "4-3-3":   1.50,
    "3-4-3":   1.60,
    "4-2-3-1": 1.40,
    "3-5-2":   1.30,
    "5-3-2":   1.00,
    "5-4-1":   0.85,
    "4-5-1":   0.90,
    "4-1-4-1": 1.05,
    "3-4-1-2": 1.35,
    "4-4-1-1": 1.10,
    "3-1-4-2": 1.30,
    "4-3-2-1": 1.25,
    "4-1-2-1-2": 1.20,
}

# Defensive solidity rating [0..1].  Higher = harder to score against.
FORMATION_DEFENSIVE_SOLIDITY: Dict[str, float] = {
    "4-4-2":   0.60,
    "4-3-3":   0.50,
    "3-4-3":   0.40,
    "4-2-3-1": 0.55,
    "3-5-2":   0.55,
    "5-3-2":   0.75,
    "5-4-1":   0.80,
    "4-5-1":   0.75,
    "4-1-4-1": 0.70,
    "3-4-1-2": 0.45,
    "4-4-1-1": 0.65,
    "3-1-4-2": 0.50,
    "4-3-2-1": 0.55,
    "4-1-2-1-2": 0.60,
}

# Pressing rating [0..1].  How intensely the formation naturally presses.
FORMATION_PRESSING_RATING: Dict[str, float] = {
    "4-4-2":   0.50,
    "4-3-3":   0.75,
    "3-4-3":   0.70,
    "4-2-3-1": 0.60,
    "3-5-2":   0.55,
    "5-3-2":   0.40,
    "5-4-1":   0.35,
    "4-5-1":   0.40,
    "4-1-4-1": 0.55,
    "3-4-1-2": 0.55,
    "4-4-1-1": 0.50,
    "3-1-4-2": 0.50,
    "4-3-2-1": 0.50,
    "4-1-2-1-2": 0.55,
}

# Possession tendency [0..1].  How possession-oriented the formation is.
FORMATION_POSSESSION_TENDENCY: Dict[str, float] = {
    "4-4-2":   0.48,
    "4-3-3":   0.55,
    "3-4-3":   0.52,
    "4-2-3-1": 0.58,
    "3-5-2":   0.55,
    "5-3-2":   0.40,
    "5-4-1":   0.38,
    "4-5-1":   0.45,
    "4-1-4-1": 0.50,
    "3-4-1-2": 0.52,
    "4-4-1-1": 0.47,
    "3-1-4-2": 0.50,
    "4-3-2-1": 0.53,
    "4-1-2-1-2": 0.52,
}

# Whether a formation uses 3 at the back (wing-backs fatigue faster).
FORMATION_THREE_AT_BACK: Set[str] = {
    "3-4-3", "3-5-2", "3-4-1-2", "3-1-4-2",
}

# Pairwise formation matchup modifiers.
# Key: (attacking_formation, defending_formation) -> xG multiplier.
# Values > 1.0 mean the attacking formation has an advantage.
# Only asymmetric pairs are listed; missing pairs default to 1.0.
FORMATION_MATCHUP_MODIFIER: Dict[Tuple[str, str], float] = {
    ("4-3-3", "4-4-2"):   1.10,   # midfield overload
    ("4-3-3", "5-4-1"):   0.90,   # compact block neutralises width
    ("4-3-3", "5-3-2"):   0.92,
    ("3-4-3", "4-4-2"):   1.12,
    ("3-4-3", "5-3-2"):   0.88,
    ("4-2-3-1", "4-4-2"): 1.08,
    ("4-2-3-1", "4-3-3"): 0.95,
    ("5-3-2", "4-3-3"):   0.85,   # deep block concedes possession
    ("5-3-2", "3-4-3"):   0.80,
    ("5-4-1", "4-3-3"):   0.82,
    ("5-4-1", "3-4-3"):   0.78,
    ("4-4-2", "4-3-3"):   0.92,
    ("4-4-2", "3-5-2"):   1.05,
    ("3-5-2", "4-4-2"):   0.95,
    ("3-5-2", "4-3-3"):   0.90,
    ("4-5-1", "4-3-3"):   0.80,
    ("4-1-4-1", "4-3-3"): 0.88,
}

# Time-of-match goal probability multiplier.
# Goals cluster around the end of halves and after common substitution windows.
MINUTE_GOAL_MULTIPLIER: Dict[int, float] = {}
for _m in range(0, 96):
    _mult = 1.0
    # First 15 minutes: teams settling in, slightly fewer goals
    if _m < 15:
        _mult = 0.85
    # Minutes 30-45: fatigue sets in before half-time, more errors
    elif 30 <= _m < 45:
        _mult = 1.10
    # Stoppage time first half
    elif _m == 45:
        _mult = 1.40
    # First 15 of second half: tactical adjustments, fresh legs from subs
    elif 46 <= _m < 60:
        _mult = 1.05
    # Substitution window (60-70) often produces goals
    elif 60 <= _m < 70:
        _mult = 1.15
    # Late game (75-85): tired legs, desperate attacks
    elif 75 <= _m < 85:
        _mult = 1.20
    # Final minutes + stoppage time
    elif _m >= 85:
        _mult = 1.35
    MINUTE_GOAL_MULTIPLIER[_m] = _mult


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _get_formation_value(table: Dict[str, float], formation: str, default: float) -> float:
    """Look up a formation in a table with a fallback default."""
    return table.get(formation, default)


def _get_matchup_modifier(atk_formation: str, def_formation: str) -> float:
    """Get the pairwise matchup modifier, defaulting to 1.0 for unknown pairs."""
    return FORMATION_MATCHUP_MODIFIER.get((atk_formation, def_formation), 1.0)


def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


# ---------------------------------------------------------------------------
# Main simulator class
# ---------------------------------------------------------------------------

class TacticalEvolutionSimulator:
    """
    Advanced tactical simulation engine that predicts match outcomes
    based on tactical modifications using Poisson goal models, Markov-chain
    possession tracking, continuous momentum dynamics, and physiological
    fatigue accumulation.
    """

    def __init__(self, dna_analyzer: Optional[TacticalDNAAnalyzer] = None):
        self.dna_analyzer = dna_analyzer or tactical_dna_analyzer
        self.simulation_cache: Dict[str, SimulationResult] = {}
        self.scenario_templates: Dict[str, Dict[str, Any]] = {}

        # Simulation parameters
        self.simulation_accuracy = 0.85
        self.max_simulation_time = 300  # seconds wall-clock
        self.minute_resolution = 1

        self._init_scenario_templates()

    # ------------------------------------------------------------------
    # Scenario templates
    # ------------------------------------------------------------------

    def _init_scenario_templates(self):
        """Initialize common tactical scenario templates."""
        self.scenario_templates = {
            "formation_change": {
                "name": "Formation Change",
                "description": "Test different formation setups",
                "modifications": [
                    {"type": "formation_change", "from": "4-4-2", "to": "4-3-3"},
                    {"type": "positioning_adjustment", "intensity": 0.7},
                ],
            },
            "pressing_intensity": {
                "name": "Pressing Intensity",
                "description": "Adjust pressing intensity and triggers",
                "modifications": [
                    {"type": "pressing_adjustment", "intensity": 0.8, "triggers": ["high", "midfield"]},
                    {"type": "defensive_line", "height": 0.6},
                ],
            },
            "attacking_width": {
                "name": "Attacking Width",
                "description": "Modify attacking width and wing play",
                "modifications": [
                    {"type": "attacking_width", "width": 0.8},
                    {"type": "wing_back_positions", "advanced": True},
                ],
            },
            "substitution_impact": {
                "name": "Substitution Impact",
                "description": "Test impact of key substitutions",
                "modifications": [
                    {"type": "substitution", "player_out": "midfielder", "player_in": "attacker", "minute": 60},
                    {"type": "formation_adjustment", "automatic": True},
                ],
            },
            "set_piece_routine": {
                "name": "Set Piece Routine",
                "description": "Test new set piece routines",
                "modifications": [
                    {"type": "set_piece_routine", "corners": "short", "free_kicks": "direct"},
                    {"type": "positioning_change", "set_pieces": True},
                ],
            },
        }

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def simulate_tactical_scenario(
        self,
        scenario: TacticalScenario,
        base_match_data: Dict[str, Any],
        simulation_depth: str = "full",
    ) -> SimulationResult:
        """
        Simulate a complete match with tactical modifications.

        Args:
            scenario: The tactical scenario to simulate.
            base_match_data: Original match data (formations, pressing, etc.).
            simulation_depth: "quick" (every 15 min), "standard" (every 5 min),
                              or "full" (every minute).

        Returns:
            SimulationResult with detailed match simulation.
        """
        start_time = datetime.now()

        if not self._validate_scenario(scenario):
            raise ValueError("Invalid tactical scenario: each modification must have a recognised 'type'.")

        match_state = self._prepare_match_state(base_match_data, scenario)

        if simulation_depth == "quick":
            simulation_data = self._run_quick_simulation(match_state, scenario)
        elif simulation_depth == "standard":
            simulation_data = self._run_standard_simulation(match_state, scenario)
        else:
            simulation_data = self._run_full_simulation(match_state, scenario)

        tactical_effectiveness = self._analyze_tactical_effectiveness(simulation_data, scenario)
        player_performance = self._analyze_player_performance(simulation_data)
        key_moments = self._identify_key_moments(simulation_data)
        tactical_evolution = self._track_tactical_evolution(simulation_data)
        confidence_score = self._calculate_simulation_confidence(simulation_data, scenario)

        result = SimulationResult(
            simulation_id=f"sim_{scenario.scenario_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            scenario=scenario,
            match_outcome=simulation_data["match_outcome"],
            tactical_effectiveness=tactical_effectiveness,
            player_performance=player_performance,
            key_moments=key_moments,
            tactical_evolution=tactical_evolution,
            confidence_score=confidence_score,
            simulation_duration=(datetime.now() - start_time).total_seconds(),
        )

        self.simulation_cache[result.simulation_id] = result
        return result

    def create_custom_scenario(
        self,
        name: str,
        description: str,
        modifications: List[Dict[str, Any]],
        context: Optional[Dict[str, Any]] = None,
    ) -> TacticalScenario:
        """Create a custom tactical scenario."""
        scenario_id = f"custom_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{random.randint(1000, 9999)}"
        return TacticalScenario(
            scenario_id=scenario_id,
            name=name,
            description=description,
            modifications=modifications,
            context=context or {},
            confidence_level=0.0,
        )

    def get_scenario_templates(self) -> Dict[str, Dict[str, Any]]:
        """Get available scenario templates."""
        return self.scenario_templates.copy()

    def compare_scenarios(self, scenario_ids: List[str]) -> Dict[str, Any]:
        """Compare multiple tactical scenarios that have already been simulated."""
        if len(scenario_ids) < 2:
            raise ValueError("Need at least 2 scenarios to compare")

        comparisons: Dict[str, Any] = {}
        for i, sid1 in enumerate(scenario_ids):
            for sid2 in scenario_ids[i + 1:]:
                if sid1 in self.simulation_cache and sid2 in self.simulation_cache:
                    r1 = self.simulation_cache[sid1]
                    r2 = self.simulation_cache[sid2]
                    comparisons[f"{sid1}_vs_{sid2}"] = {
                        "scenario1": r1.scenario.name,
                        "scenario2": r2.scenario.name,
                        "outcome_difference": {
                            "team1": r1.match_outcome.get("team1", 0) - r2.match_outcome.get("team1", 0),
                            "team2": r1.match_outcome.get("team2", 0) - r2.match_outcome.get("team2", 0),
                        },
                        "effectiveness_comparison": self._compare_effectiveness(
                            r1.tactical_effectiveness, r2.tactical_effectiveness
                        ),
                        "confidence_difference": r1.confidence_score - r2.confidence_score,
                    }
        return comparisons

    def get_simulation_history(self) -> List[SimulationResult]:
        """Get history of all simulations."""
        return list(self.simulation_cache.values())

    def export_simulation_data(self, simulation_id: str, fmt: str = "json") -> str:
        """Export simulation data in the specified format."""
        if simulation_id not in self.simulation_cache:
            raise ValueError("Simulation not found")
        result = self.simulation_cache[simulation_id]
        if fmt == "json":
            return json.dumps(result.__dict__, default=str, indent=2)
        elif fmt == "csv":
            return self._convert_to_csv(result)
        else:
            raise ValueError(f"Unsupported format: {fmt}")

    # ------------------------------------------------------------------
    # Scenario validation
    # ------------------------------------------------------------------

    def _validate_scenario(self, scenario: TacticalScenario) -> bool:
        """Validate that a scenario is properly configured.

        Validates modification types against the VALID_MODIFICATION_TYPES set
        (plain strings) rather than trying to instantiate an Enum, which would
        break for ad-hoc types used by scenario templates.
        """
        if not scenario.modifications:
            return False

        for modification in scenario.modifications:
            if "type" not in modification:
                return False
            if modification["type"] not in VALID_MODIFICATION_TYPES:
                return False

        return True

    # ------------------------------------------------------------------
    # Match state preparation
    # ------------------------------------------------------------------

    def _prepare_match_state(
        self, base_match_data: Dict[str, Any], scenario: TacticalScenario
    ) -> MatchState:
        """Prepare the initial match state for simulation."""
        formations = base_match_data.get("formations", {"team1": "4-4-2", "team2": "4-4-2"})
        player_positions = base_match_data.get("player_positions", {})

        modified_formations = self._apply_formation_modifications(formations, scenario.modifications)

        # Determine initial pressing intensities from scenario context and modifications.
        pressing = {"team1": 0.5, "team2": 0.5}
        for mod in scenario.modifications:
            if mod["type"] == "pressing_adjustment":
                team = mod.get("team", "team1")
                pressing[team] = mod.get("intensity", 0.5)

        # Also derive pressing from formation defaults if not explicitly set.
        for team in ("team1", "team2"):
            formation = modified_formations.get(team, "4-4-2")
            base_press = FORMATION_PRESSING_RATING.get(formation, 0.5)
            # Blend: if scenario explicitly set pressing, keep it; otherwise use formation default.
            if not any(m["type"] == "pressing_adjustment" and m.get("team", "team1") == team
                       for m in scenario.modifications):
                pressing[team] = base_press

        return MatchState(
            minute=0,
            score={"team1": 0, "team2": 0},
            possession={"team1": 0.5, "team2": 0.5},
            formations=modified_formations,
            player_positions=player_positions,
            ball_position=(52.5, 34.0),  # centre of a 105x68 pitch
            momentum={"team1": 0.0, "team2": 0.0},
            fatigue_levels={"team1": 0.0, "team2": 0.0},
            tactical_phase="kickoff",
            recent_events=[],
            pressing_intensity=pressing,
        )

    def _apply_formation_modifications(
        self, formations: Dict[str, str], modifications: List[Dict[str, Any]]
    ) -> Dict[str, str]:
        """Apply formation-related modifications."""
        result = formations.copy()
        for mod in modifications:
            if mod["type"] == "formation_change":
                team = mod.get("team", "team1")
                result[team] = mod.get("to", result.get(team, "4-4-2"))
            elif mod["type"] == "substitution" and "formation_adjustment" in mod:
                team = mod.get("team", "team1")
                result[team] = mod["formation_adjustment"]
        return result

    # ------------------------------------------------------------------
    # Simulation runners (quick / standard / full)
    # ------------------------------------------------------------------

    def _run_quick_simulation(
        self, match_state: MatchState, scenario: TacticalScenario
    ) -> Dict[str, Any]:
        """Run a quick simulation sampling every 15 minutes."""
        return self._run_simulation_loop(match_state, scenario, step=15)

    def _run_standard_simulation(
        self, match_state: MatchState, scenario: TacticalScenario
    ) -> Dict[str, Any]:
        """Run a standard simulation sampling every 5 minutes."""
        return self._run_simulation_loop(match_state, scenario, step=5)

    def _run_full_simulation(
        self, match_state: MatchState, scenario: TacticalScenario
    ) -> Dict[str, Any]:
        """Run a full minute-by-minute simulation."""
        return self._run_simulation_loop(match_state, scenario, step=1)

    def _run_simulation_loop(
        self, match_state: MatchState, scenario: TacticalScenario, step: int
    ) -> Dict[str, Any]:
        """Core simulation loop used by all depth levels.

        For step > 1 the simulation still runs every minute internally but only
        records snapshots at the requested interval.  This ensures fatigue,
        momentum, and score accumulate correctly even in quick mode.
        """
        simulation_data: Dict[str, Any] = {
            "match_outcome": {"team1": 0, "team2": 0},
            "possession": {"team1": 0.5, "team2": 0.5},
            "events": [],
            "tactical_changes": [],
            "player_performance": {},
            "minute_by_minute": [],
            "final_state": None,
        }

        # Simulate 90 minutes plus up to 5 minutes of added time.
        total_minutes = 95

        for minute in range(total_minutes):
            # --- Half-time logic (between minute 45 and 46) ---
            if minute == 46 and not match_state.half_time_adjustments_applied:
                self._apply_half_time(match_state, scenario)

            # --- Check for scheduled substitutions ---
            self._check_substitutions(match_state, minute, scenario)

            # --- Simulate this minute ---
            minute_data = self._simulate_minute(match_state, minute, scenario)

            simulation_data["events"].extend(minute_data["events"])
            simulation_data["match_outcome"] = minute_data["score"].copy()
            simulation_data["possession"] = minute_data["possession"].copy()

            if step == 1 or minute % step == 0 or minute in (45, 90):
                simulation_data["minute_by_minute"].append(minute_data)

        simulation_data["final_state"] = {
            "score": match_state.score.copy(),
            "possession": match_state.possession.copy(),
            "momentum": match_state.momentum.copy(),
            "fatigue": match_state.fatigue_levels.copy(),
            "shots": match_state.shots.copy(),
            "shots_on_target": match_state.shots_on_target.copy(),
            "fouls": match_state.fouls.copy(),
            "corners": match_state.corners.copy(),
            "yellow_cards": match_state.yellow_cards.copy(),
            "red_cards": match_state.red_cards.copy(),
            "injuries": match_state.injuries.copy(),
            "substitutions_made": match_state.substitutions_made.copy(),
        }

        return simulation_data

    # ------------------------------------------------------------------
    # Per-minute simulation
    # ------------------------------------------------------------------

    def _simulate_minute(
        self, match_state: MatchState, minute: int, scenario: TacticalScenario
    ) -> Dict[str, Any]:
        """Simulate a single minute of the match.

        Sequence: update fatigue -> update possession (Markov) -> update momentum
        -> calculate goal probability (Poisson) -> generate events -> update state.
        """
        # 1. Update fatigue
        self._update_fatigue(match_state, minute)

        # 2. Update possession (Markov chain)
        new_possession = self._update_possession(match_state, minute, scenario)
        match_state.possession = new_possession

        # Track consecutive possession minutes
        for team in ("team1", "team2"):
            if new_possession[team] > 0.55:
                match_state.consecutive_possession_minutes[team] += 1
            else:
                match_state.consecutive_possession_minutes[team] = 0

        # 3. Update momentum
        self._update_momentum(match_state, minute)

        # 4. Calculate Poisson-based goal probabilities
        goal_probs = self._calculate_goal_probability(match_state, minute, scenario)

        # 5. Generate all events for this minute
        events = self._generate_minute_events(match_state, minute, goal_probs, scenario)

        # 6. Apply events to match state
        for event in events:
            self._apply_event_to_state(match_state, event)

        # 7. Update match state bookkeeping
        match_state.minute = minute
        match_state.recent_events = events

        # Determine tactical phase
        if minute < 45:
            match_state.tactical_phase = "first_half"
        elif minute == 45:
            match_state.tactical_phase = "half_time"
        elif minute < 90:
            match_state.tactical_phase = "second_half"
        else:
            match_state.tactical_phase = "added_time"

        return {
            "minute": minute,
            "score": match_state.score.copy(),
            "possession": match_state.possession.copy(),
            "momentum": match_state.momentum.copy(),
            "fatigue": match_state.fatigue_levels.copy(),
            "events": events,
            "tactical_phase": match_state.tactical_phase,
        }

    # ------------------------------------------------------------------
    # Fatigue model
    # ------------------------------------------------------------------

    def _update_fatigue(self, state: MatchState, minute: int) -> None:
        """Accumulate fatigue for both teams.

        Fatigue starts at 0 and grows towards 1.

        - Base rate: +0.005 per minute.
        - Pressing multiplier: high pressing (0.8+) -> 1.5x fatigue rate.
        - After minute 70: accelerated (+0.01 extra per minute).
        - 3-at-back formations: wing-backs fatigue 1.3x (applied as team-wide bump).
        - Substitutions provide a partial reset (handled in _apply_substitution).
        """
        for team in ("team1", "team2"):
            base_rate = 0.005

            # Pressing intensity multiplier
            pressing = state.pressing_intensity.get(team, 0.5)
            if pressing >= 0.8:
                press_mult = 1.5
            elif pressing >= 0.6:
                press_mult = 1.2
            else:
                press_mult = 1.0

            rate = base_rate * press_mult

            # Three-at-back wing-back fatigue bump
            formation = state.formations.get(team, "4-4-2")
            if formation in FORMATION_THREE_AT_BACK:
                rate *= 1.15  # averaged team-wide approximation of the 1.3x on wing-backs

            # Late-game acceleration
            if minute >= 70:
                rate += 0.01

            state.fatigue_levels[team] = _clamp(state.fatigue_levels[team] + rate, 0.0, 1.0)

    # ------------------------------------------------------------------
    # Possession model (Markov chain)
    # ------------------------------------------------------------------

    def _update_possession(
        self, state: MatchState, minute: int, scenario: TacticalScenario
    ) -> Dict[str, float]:
        """Update possession as a Markov chain.

        Each minute there is a probability of possession shifting towards one
        team based on:
        - Formation possession tendency difference
        - Pressing ratings (high press recovers the ball more often)
        - Current momentum (team with momentum wins more duels)
        - Fatigue differential (tired teams lose the ball more)
        - Tactical modifications (pressing adjustments directly affect this)
        """
        f1 = state.formations.get("team1", "4-4-2")
        f2 = state.formations.get("team2", "4-4-2")

        # Base tendency from formations
        tend1 = FORMATION_POSSESSION_TENDENCY.get(f1, 0.50)
        tend2 = FORMATION_POSSESSION_TENDENCY.get(f2, 0.50)
        tendency_diff = tend1 - tend2  # positive => favours team1

        # Pressing effect: higher pressing = higher chance of winning the ball back.
        press1 = state.pressing_intensity.get("team1", 0.5)
        press2 = state.pressing_intensity.get("team2", 0.5)
        pressing_diff = (press1 - press2) * 0.15

        # Momentum effect
        mom_diff = (state.momentum["team1"] - state.momentum["team2"]) * 0.10

        # Fatigue effect: more fatigued team loses possession
        fat_diff = (state.fatigue_levels["team2"] - state.fatigue_levels["team1"]) * 0.12

        # Combined shift
        shift = tendency_diff * 0.4 + pressing_diff + mom_diff + fat_diff

        # Current possession with inertia (possession doesn't flip instantly)
        current = state.possession["team1"]
        target = 0.5 + shift
        # Exponential smoothing: possession moves 15% towards the target each minute.
        new_team1 = current + 0.15 * (target - current)
        # Add a tiny random jitter
        new_team1 += random.gauss(0, 0.015)
        new_team1 = _clamp(new_team1, 0.25, 0.75)

        return {"team1": round(new_team1, 4), "team2": round(1.0 - new_team1, 4)}

    # ------------------------------------------------------------------
    # Momentum model
    # ------------------------------------------------------------------

    def _update_momentum(self, state: MatchState, minute: int) -> None:
        """Update momentum for both teams.

        Momentum is a continuous value in [-1, +1].

        - Goals: +0.4 for scorer, -0.3 for conceder (applied in _apply_event_to_state).
        - Sustained possession (>55%): +0.02 per minute.
        - Fatigue drains momentum: -0.01 per minute after minute 60.
        - Natural decay towards 0: 3% per minute (prevents runaway values).
        """
        for team in ("team1", "team2"):
            mom = state.momentum[team]

            # Sustained possession boost
            if state.possession[team] > 0.55:
                mom += 0.02
            elif state.possession[team] < 0.40:
                mom -= 0.01

            # Fatigue drain after minute 60
            if minute >= 60:
                mom -= 0.01 * state.fatigue_levels[team]

            # Natural decay towards 0
            mom *= 0.97

            state.momentum[team] = _clamp(round(mom, 4), -1.0, 1.0)

    # ------------------------------------------------------------------
    # Goal probability (Poisson-based)
    # ------------------------------------------------------------------

    def _calculate_goal_probability(
        self, state: MatchState, minute: int, scenario: TacticalScenario
    ) -> Dict[str, float]:
        """Calculate per-minute goal probability for each team using a Poisson model.

        The expected goals per 90 (xG90) for each team is derived from:
        1. Formation attacking potential.
        2. Opponent's defensive solidity.
        3. Pairwise matchup modifier.
        4. Possession share boost.
        5. Momentum boost.
        6. Fatigue effect (tired teams create fewer chances but concede more).
        7. Score state (losing team takes more risks).
        8. Time-of-match multiplier.
        9. Red card adjustment.

        The xG90 is then converted to a per-minute probability using the Poisson PMF.
        """
        probs: Dict[str, float] = {}

        for attacking_team, defending_team in [("team1", "team2"), ("team2", "team1")]:
            atk_form = state.formations.get(attacking_team, "4-4-2")
            def_form = state.formations.get(defending_team, "4-4-2")

            # Base xG90 from formation attacking potential
            xg90 = _get_formation_value(FORMATION_ATTACKING_POTENTIAL, atk_form, 1.25)

            # Reduce by opponent's defensive solidity
            def_solid = _get_formation_value(FORMATION_DEFENSIVE_SOLIDITY, def_form, 0.60)
            xg90 *= (1.0 - 0.35 * def_solid)  # max ~28% reduction

            # Pairwise matchup modifier
            matchup = _get_matchup_modifier(atk_form, def_form)
            xg90 *= matchup

            # Possession boost: each 1% above 50% adds ~0.8% to xG
            poss = state.possession.get(attacking_team, 0.5)
            poss_mult = 1.0 + (poss - 0.5) * 1.6
            xg90 *= poss_mult

            # Momentum boost: up to +/- 15%
            mom = state.momentum.get(attacking_team, 0.0)
            xg90 *= (1.0 + mom * 0.15)

            # Fatigue effects: attacking team creates fewer chances when tired,
            # but also the defending team concedes more when tired.
            atk_fatigue = state.fatigue_levels.get(attacking_team, 0.0)
            def_fatigue = state.fatigue_levels.get(defending_team, 0.0)
            xg90 *= (1.0 - 0.20 * atk_fatigue)   # up to 20% fewer chances when exhausted
            xg90 *= (1.0 + 0.25 * def_fatigue)    # up to 25% more chances when opponent exhausted

            # Score state: losing team takes more risks -> more goals at both ends
            score_diff = state.score[attacking_team] - state.score[defending_team]
            if score_diff < 0:
                # Losing: push forward -> create more but also leave gaps
                xg90 *= 1.0 + 0.10 * abs(score_diff)
            elif score_diff > 0:
                # Winning: sit deeper -> slightly fewer chances
                xg90 *= max(0.80, 1.0 - 0.05 * score_diff)

            # Red card adjustment
            atk_reds = state.red_cards.get(attacking_team, 0)
            def_reds = state.red_cards.get(defending_team, 0)
            xg90 *= max(0.5, 1.0 - 0.15 * atk_reds)  # fewer chances with fewer players
            xg90 *= (1.0 + 0.20 * def_reds)            # more chances against 10 men

            # Time-of-match multiplier
            time_mult = MINUTE_GOAL_MULTIPLIER.get(minute, 1.0)
            xg90 *= time_mult

            # Convert xG90 to per-minute probability.
            # Poisson: P(X >= 1) = 1 - P(X = 0) = 1 - exp(-lambda)
            # where lambda = xg90 / 90.
            lambda_per_min = max(0.0, xg90 / 90.0)
            prob = 1.0 - math.exp(-lambda_per_min)

            probs[attacking_team] = prob

        return probs

    # ------------------------------------------------------------------
    # Event generation
    # ------------------------------------------------------------------

    def _generate_minute_events(
        self,
        state: MatchState,
        minute: int,
        goal_probs: Dict[str, float],
        scenario: TacticalScenario,
    ) -> List[Dict[str, Any]]:
        """Generate realistic events for a specific minute.

        Events include: goals, shots (on/off target), fouls, corners,
        yellow/red cards, injuries, pressing triggers, and substitution
        recommendations.
        """
        events: List[Dict[str, Any]] = []

        for team in ("team1", "team2"):
            other = "team2" if team == "team1" else "team1"

            # --- Shots and goals ---
            # Expected shots scale with xG (roughly 10 shots per 1.2 xG per 90).
            atk_form = state.formations.get(team, "4-4-2")
            atk_pot = _get_formation_value(FORMATION_ATTACKING_POTENTIAL, atk_form, 1.25)
            base_shot_rate = atk_pot * 10.0 / 90.0  # shots per minute
            shot_rate = base_shot_rate * (1.0 + (state.possession[team] - 0.5) * 2.0)
            shot_rate *= (1.0 + state.momentum[team] * 0.2)
            shot_rate *= (1.0 - 0.15 * state.fatigue_levels[team])
            shot_rate = max(0.0, shot_rate)

            if random.random() < shot_rate:
                # A shot is taken
                # Determine if it is on target (~35% of shots)
                on_target = random.random() < 0.35
                # Determine if it is a goal based on our Poisson probability
                is_goal = random.random() < goal_probs[team]

                if is_goal:
                    events.append({
                        "type": "goal",
                        "team": team,
                        "minute": minute,
                        "scorer": f"{team}_player_{random.randint(7, 11)}",
                        "assist": f"{team}_player_{random.randint(1, 11)}" if random.random() < 0.70 else None,
                    })
                elif on_target:
                    events.append({
                        "type": "shot_on_target",
                        "team": team,
                        "minute": minute,
                        "player": f"{team}_player_{random.randint(7, 11)}",
                    })
                else:
                    events.append({
                        "type": "shot_off_target",
                        "team": team,
                        "minute": minute,
                        "player": f"{team}_player_{random.randint(1, 11)}",
                    })

            # --- Corners ---
            # Corners correlate with attacking pressure.
            corner_rate = 0.06 * (1.0 + (state.possession[team] - 0.5) * 3.0)
            corner_rate *= (1.0 + state.momentum[team] * 0.3)
            if random.random() < corner_rate:
                events.append({
                    "type": "corner",
                    "team": team,
                    "minute": minute,
                })

            # --- Fouls ---
            # Fouls correlate with pressing intensity and fatigue.
            pressing = state.pressing_intensity.get(team, 0.5)
            foul_rate = 0.10 * pressing + 0.05 * state.fatigue_levels[team]
            if random.random() < foul_rate:
                fouling_player = f"{team}_player_{random.randint(1, 11)}"
                events.append({
                    "type": "foul",
                    "team": team,
                    "minute": minute,
                    "player": fouling_player,
                })

                # --- Yellow card probability (increases with accumulated fouls) ---
                team_fouls = state.fouls.get(team, 0)
                yellow_prob = 0.15 + 0.03 * team_fouls + 0.05 * state.fatigue_levels[team]
                if random.random() < yellow_prob:
                    events.append({
                        "type": "yellow_card",
                        "team": team,
                        "minute": minute,
                        "player": fouling_player,
                    })

                    # --- Red card: second yellow (simplified) ---
                    # Rough model: 5% chance a yellow is a second yellow.
                    if state.yellow_cards.get(team, 0) >= 2 and random.random() < 0.05:
                        events.append({
                            "type": "red_card",
                            "team": team,
                            "minute": minute,
                            "player": fouling_player,
                            "reason": "second_yellow",
                        })

            # --- Injuries ---
            # Small probability, increases with fatigue.
            injury_base = 0.002
            injury_prob = injury_base * (1.0 + 3.0 * state.fatigue_levels[team])
            if random.random() < injury_prob:
                events.append({
                    "type": "injury",
                    "team": team,
                    "minute": minute,
                    "player": f"{team}_player_{random.randint(1, 11)}",
                    "severity": random.choice(["minor", "moderate", "serious"]),
                })

            # --- Substitution recommendation ---
            # When fatigue exceeds threshold and subs remain.
            max_subs = 5
            subs_used = state.substitutions_made.get(team, 0)
            if (state.fatigue_levels[team] > 0.55
                    and minute >= 55
                    and subs_used < max_subs
                    and minute % 5 == 0):
                events.append({
                    "type": "substitution_recommendation",
                    "team": team,
                    "minute": minute,
                    "reason": f"fatigue_level_{state.fatigue_levels[team]:.2f}",
                    "subs_remaining": max_subs - subs_used,
                })

        # --- Pressing trigger events ---
        for mod in scenario.modifications:
            if mod["type"] == "pressing_adjustment":
                team = mod.get("team", "team1")
                intensity = mod.get("intensity", 0.5)
                if random.random() < intensity * 0.08:
                    events.append({
                        "type": "pressing_trigger",
                        "team": team,
                        "minute": minute,
                        "intensity": intensity,
                    })

        return events

    # ------------------------------------------------------------------
    # Apply events to match state
    # ------------------------------------------------------------------

    def _apply_event_to_state(self, state: MatchState, event: Dict[str, Any]) -> None:
        """Apply a generated event to the running match state."""
        team = event.get("team", "team1")
        other = "team2" if team == "team1" else "team1"
        etype = event["type"]

        if etype == "goal":
            state.score[team] = state.score.get(team, 0) + 1
            state.shots[team] = state.shots.get(team, 0) + 1
            state.shots_on_target[team] = state.shots_on_target.get(team, 0) + 1
            # Momentum swing
            state.momentum[team] = _clamp(state.momentum[team] + 0.40, -1.0, 1.0)
            state.momentum[other] = _clamp(state.momentum[other] - 0.30, -1.0, 1.0)

        elif etype == "shot_on_target":
            state.shots[team] = state.shots.get(team, 0) + 1
            state.shots_on_target[team] = state.shots_on_target.get(team, 0) + 1
            # Small momentum boost
            state.momentum[team] = _clamp(state.momentum[team] + 0.05, -1.0, 1.0)

        elif etype == "shot_off_target":
            state.shots[team] = state.shots.get(team, 0) + 1

        elif etype == "corner":
            state.corners[team] = state.corners.get(team, 0) + 1
            # Slight momentum from corners
            state.momentum[team] = _clamp(state.momentum[team] + 0.02, -1.0, 1.0)

        elif etype == "foul":
            state.fouls[team] = state.fouls.get(team, 0) + 1

        elif etype == "yellow_card":
            state.yellow_cards[team] = state.yellow_cards.get(team, 0) + 1

        elif etype == "red_card":
            state.red_cards[team] = state.red_cards.get(team, 0) + 1
            # Significant momentum loss for the team that gets a red card
            state.momentum[team] = _clamp(state.momentum[team] - 0.25, -1.0, 1.0)
            state.momentum[other] = _clamp(state.momentum[other] + 0.15, -1.0, 1.0)

        elif etype == "injury":
            state.injuries[team] = state.injuries.get(team, 0) + 1

    # ------------------------------------------------------------------
    # Half-time logic
    # ------------------------------------------------------------------

    def _apply_half_time(self, state: MatchState, scenario: TacticalScenario) -> None:
        """Apply half-time adjustments.

        - Partial momentum reset (decay 60% towards zero).
        - Small fatigue recovery (rest during the break).
        - Apply any half-time tactical modifications from the scenario.
        """
        for team in ("team1", "team2"):
            # Momentum partial reset
            state.momentum[team] *= 0.40

            # Slight fatigue recovery from 15-minute break
            state.fatigue_levels[team] = max(0.0, state.fatigue_levels[team] - 0.08)

        # Apply half-time tactical modifications if any are specified for minute 45/46
        for mod in scenario.modifications:
            if mod.get("apply_at") == "half_time":
                if mod["type"] == "formation_change":
                    team = mod.get("team", "team1")
                    state.formations[team] = mod.get("to", state.formations[team])
                elif mod["type"] == "pressing_adjustment":
                    team = mod.get("team", "team1")
                    state.pressing_intensity[team] = mod.get("intensity", state.pressing_intensity[team])

        state.half_time_adjustments_applied = True

    # ------------------------------------------------------------------
    # Substitution logic
    # ------------------------------------------------------------------

    def _check_substitutions(
        self, state: MatchState, minute: int, scenario: TacticalScenario
    ) -> None:
        """Check if any scheduled substitutions should be applied this minute."""
        for mod in scenario.modifications:
            if mod["type"] != "substitution":
                continue

            sub_minute = mod.get("minute", 60)
            if minute != sub_minute:
                continue

            team = mod.get("team", "team1")
            max_subs = 5
            if state.substitutions_made.get(team, 0) >= max_subs:
                continue

            self._apply_substitution(state, team, mod)

    def _apply_substitution(
        self, state: MatchState, team: str, mod: Dict[str, Any]
    ) -> None:
        """Apply a substitution's effects.

        - Partial fatigue recovery for the team (fresh legs effect).
        - Optional formation adjustment.
        - Increment substitution counter.
        - Small momentum boost (fresh player = energy).
        """
        # Fatigue: the fresh substitute brings the team average down.
        # Model as a 12% fatigue reduction (one fresh player out of 11).
        state.fatigue_levels[team] = max(0.0, state.fatigue_levels[team] - 0.12)

        # Formation adjustment if specified
        if "formation_adjustment" in mod:
            state.formations[team] = mod["formation_adjustment"]

        # Small momentum boost from fresh legs
        state.momentum[team] = _clamp(state.momentum[team] + 0.08, -1.0, 1.0)

        state.substitutions_made[team] = state.substitutions_made.get(team, 0) + 1

    # ------------------------------------------------------------------
    # Post-simulation analysis
    # ------------------------------------------------------------------

    def _analyze_tactical_effectiveness(
        self, simulation_data: Dict[str, Any], scenario: TacticalScenario
    ) -> Dict[str, float]:
        """Analyze how effective each tactical modification was.

        Effectiveness is scored 0.0 - 1.0 based on:
        - Goals scored / expected
        - Possession share improvement
        - Shots and shots on target generated
        - Momentum trajectory
        """
        effectiveness: Dict[str, float] = {}
        final = simulation_data.get("final_state", {})

        for mod in scenario.modifications:
            mod_type = mod["type"]
            team = mod.get("team", "team1")
            other = "team2" if team == "team1" else "team1"
            key = f"{mod_type}_{team}"

            if mod_type == "formation_change":
                new_form = mod.get("to", "4-3-3")
                atk_pot = _get_formation_value(FORMATION_ATTACKING_POTENTIAL, new_form, 1.25)
                expected_goals_90 = atk_pot
                actual_goals = simulation_data["match_outcome"].get(team, 0)
                goals_eff = min(1.0, actual_goals / max(expected_goals_90, 0.5))

                poss_eff = simulation_data["possession"].get(team, 0.5)

                shots_total = final.get("shots", {}).get(team, 0)
                shots_eff = min(1.0, shots_total / 12.0)  # 12 shots ~ good game

                effectiveness[key] = round(0.40 * goals_eff + 0.30 * poss_eff + 0.30 * shots_eff, 3)

            elif mod_type == "pressing_adjustment":
                intensity = mod.get("intensity", 0.5)
                # Count pressing trigger events
                pressing_events = [
                    e for e in simulation_data["events"]
                    if e.get("type") == "pressing_trigger" and e.get("team") == team
                ]
                pressing_score = min(1.0, len(pressing_events) / max(1, intensity * 10))

                # Measure possession won (proxy: higher possession with high press)
                poss_score = min(1.0, simulation_data["possession"].get(team, 0.5) / 0.55)

                effectiveness[key] = round(0.50 * pressing_score + 0.50 * poss_score, 3)

            elif mod_type == "substitution":
                # Effectiveness based on post-sub performance (goals, momentum)
                sub_minute = mod.get("minute", 60)
                post_sub_events = [
                    e for e in simulation_data["events"]
                    if e.get("minute", 0) >= sub_minute and e.get("team") == team
                ]
                goals_after = sum(1 for e in post_sub_events if e["type"] == "goal")
                shots_after = sum(1 for e in post_sub_events if e["type"] in ("shot_on_target", "goal"))
                effectiveness[key] = round(min(1.0, goals_after * 0.4 + shots_after * 0.1 + 0.3), 3)

            elif mod_type in ("attacking_width", "defensive_line", "transition_speed"):
                # Generic effectiveness: based on goal difference and possession
                goals_for = simulation_data["match_outcome"].get(team, 0)
                goals_against = simulation_data["match_outcome"].get(other, 0)
                gd = goals_for - goals_against
                effectiveness[key] = round(_clamp(0.5 + gd * 0.15 +
                                                  (simulation_data["possession"].get(team, 0.5) - 0.5), 0.0, 1.0), 3)

            else:
                # Fallback for other modification types
                effectiveness[key] = round(min(1.0, 0.5 +
                                               simulation_data["match_outcome"].get(team, 0) * 0.15), 3)

        return effectiveness

    def _analyze_player_performance(
        self, simulation_data: Dict[str, Any]
    ) -> Dict[str, Dict[str, Any]]:
        """Analyze individual player performance from simulation events."""
        players: Dict[str, Dict[str, Any]] = {}

        for event in simulation_data["events"]:
            # Track scorers
            if event["type"] == "goal":
                scorer = event.get("scorer", "unknown")
                if scorer not in players:
                    players[scorer] = {"goals": 0, "assists": 0, "shots": 0, "fouls": 0,
                                       "yellow_cards": 0, "red_cards": 0, "performance_score": 0.0}
                players[scorer]["goals"] += 1
                players[scorer]["shots"] += 1

                assister = event.get("assist")
                if assister:
                    if assister not in players:
                        players[assister] = {"goals": 0, "assists": 0, "shots": 0, "fouls": 0,
                                             "yellow_cards": 0, "red_cards": 0, "performance_score": 0.0}
                    players[assister]["assists"] += 1

            elif event["type"] in ("shot_on_target", "shot_off_target"):
                player = event.get("player", "unknown")
                if player not in players:
                    players[player] = {"goals": 0, "assists": 0, "shots": 0, "fouls": 0,
                                       "yellow_cards": 0, "red_cards": 0, "performance_score": 0.0}
                players[player]["shots"] += 1

            elif event["type"] == "foul":
                player = event.get("player", "unknown")
                if player not in players:
                    players[player] = {"goals": 0, "assists": 0, "shots": 0, "fouls": 0,
                                       "yellow_cards": 0, "red_cards": 0, "performance_score": 0.0}
                players[player]["fouls"] += 1

            elif event["type"] == "yellow_card":
                player = event.get("player", "unknown")
                if player not in players:
                    players[player] = {"goals": 0, "assists": 0, "shots": 0, "fouls": 0,
                                       "yellow_cards": 0, "red_cards": 0, "performance_score": 0.0}
                players[player]["yellow_cards"] += 1

            elif event["type"] == "red_card":
                player = event.get("player", "unknown")
                if player not in players:
                    players[player] = {"goals": 0, "assists": 0, "shots": 0, "fouls": 0,
                                       "yellow_cards": 0, "red_cards": 0, "performance_score": 0.0}
                players[player]["red_cards"] += 1

        # Calculate performance scores
        for player, stats in players.items():
            score = (
                stats["goals"] * 3.0
                + stats["assists"] * 2.0
                + stats["shots"] * 0.3
                - stats["fouls"] * 0.3
                - stats["yellow_cards"] * 0.8
                - stats["red_cards"] * 3.0
            )
            # Normalise to ~0..1 range (cap at 10 raw points)
            stats["performance_score"] = round(_clamp(score / 10.0, 0.0, 1.0), 3)

        return players

    def _identify_key_moments(self, simulation_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identify key moments in the simulation."""
        key_moments: List[Dict[str, Any]] = []

        for event in simulation_data["events"]:
            etype = event["type"]
            minute = event.get("minute", 0)

            if etype == "goal":
                key_moments.append({
                    "minute": minute,
                    "type": "goal",
                    "team": event["team"],
                    "scorer": event.get("scorer"),
                    "assist": event.get("assist"),
                    "impact": "high",
                    "description": f"Goal scored by {event.get('scorer', 'Unknown')} ({event['team']})",
                })

            elif etype == "red_card":
                key_moments.append({
                    "minute": minute,
                    "type": "red_card",
                    "team": event["team"],
                    "player": event.get("player"),
                    "impact": "high",
                    "description": f"Red card for {event.get('player', 'Unknown')} ({event['team']})",
                })

            elif etype == "injury" and event.get("severity") == "serious":
                key_moments.append({
                    "minute": minute,
                    "type": "injury",
                    "team": event["team"],
                    "player": event.get("player"),
                    "impact": "medium",
                    "description": f"Serious injury to {event.get('player', 'Unknown')} ({event['team']})",
                })

        return sorted(key_moments, key=lambda x: x["minute"])

    def _track_tactical_evolution(self, simulation_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Track how tactics evolved during the simulation, sampled every 15 minutes."""
        evolution: List[Dict[str, Any]] = []

        for md in simulation_data.get("minute_by_minute", []):
            minute = md["minute"]
            if minute % 15 == 0 or minute in (45, 90):
                evolution.append({
                    "minute": minute,
                    "possession": md.get("possession", {}),
                    "score": md.get("score", {}),
                    "momentum": md.get("momentum", {}),
                    "fatigue": md.get("fatigue", {}),
                    "phase": md.get("tactical_phase", "unknown"),
                })

        return evolution

    def _calculate_simulation_confidence(
        self, simulation_data: Dict[str, Any], scenario: TacticalScenario
    ) -> float:
        """Calculate confidence in the simulation results.

        Factors:
        - Number of events generated (more events = more realistic sample).
        - Number of modifications (fewer = more predictable).
        - Simulation resolution (more minute_by_minute entries = higher fidelity).
        """
        confidence = 0.50

        num_events = len(simulation_data.get("events", []))
        if num_events > 50:
            confidence += 0.15
        elif num_events > 20:
            confidence += 0.10
        elif num_events > 5:
            confidence += 0.05

        num_snapshots = len(simulation_data.get("minute_by_minute", []))
        if num_snapshots >= 90:
            confidence += 0.15  # full resolution
        elif num_snapshots >= 18:
            confidence += 0.10
        else:
            confidence += 0.05

        num_mods = len(scenario.modifications)
        if num_mods <= 2:
            confidence += 0.10
        elif num_mods <= 4:
            confidence += 0.05
        else:
            confidence -= 0.05  # many modifications => harder to predict

        # Bonus if the match produced a realistic scoreline (0-4 goals per team)
        for team in ("team1", "team2"):
            goals = simulation_data["match_outcome"].get(team, 0)
            if goals > 5:
                confidence -= 0.05  # unrealistic blowout

        return round(_clamp(confidence, 0.0, 1.0), 3)

    # ------------------------------------------------------------------
    # Utility methods
    # ------------------------------------------------------------------

    def _compare_effectiveness(
        self, eff1: Dict[str, float], eff2: Dict[str, float]
    ) -> Dict[str, Any]:
        """Compare tactical effectiveness between two scenarios."""
        comparison: Dict[str, Any] = {}
        all_keys = set(eff1.keys()) | set(eff2.keys())
        for key in sorted(all_keys):
            v1 = eff1.get(key, 0.0)
            v2 = eff2.get(key, 0.0)
            comparison[key] = {
                "scenario1": v1,
                "scenario2": v2,
                "difference": round(v1 - v2, 4),
                "improvement": v1 > v2,
            }
        return comparison

    def _convert_to_csv(self, result: SimulationResult) -> str:
        """Convert simulation result to CSV format."""
        lines = ["Simulation ID,Scenario,Confidence,Duration,Team1 Goals,Team2 Goals"]
        lines.append(
            f"{result.simulation_id},{result.scenario.name},"
            f"{result.confidence_score},{result.simulation_duration:.2f},"
            f"{result.match_outcome.get('team1', 0)},{result.match_outcome.get('team2', 0)}"
        )
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# Global instance
# ---------------------------------------------------------------------------
tactical_evolution_simulator = TacticalEvolutionSimulator()
