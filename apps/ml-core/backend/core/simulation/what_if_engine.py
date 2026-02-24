"""
What-If Analysis Engine
=======================

This module implements a sophisticated "what-if" analysis system that allows coaches to:
1. Analyze historical matches with different tactical approaches
2. Identify critical moments where different decisions could have changed outcomes
3. Generate counterfactual scenarios for past matches
4. Learn from tactical mistakes and successes
5. Build tactical knowledge base from historical analysis

The engine uses advanced causal inference, counterfactual reasoning, and tactical DNA analysis
to provide insights into how different tactical decisions would have affected match outcomes.
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any, Set
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import json
import pickle
from pathlib import Path
from enum import Enum
import asyncio
from scipy.stats import norm, beta
import networkx as nx

# Import our simulation and analysis modules
from backend.core.simulation.tactical_evolution_simulator import (
    TacticalEvolutionSimulator,
    TacticalScenario,
    SimulationResult,
)
from backend.core.analysis.tactical_dna_analyzer import (
    TacticalDNA,
    TacticalGene,
    TacticalDNAAnalyzer,
    tactical_dna_analyzer,
)


# ---------------------------------------------------------------------------
# Formation meta-data used for deterministic impact scoring
# ---------------------------------------------------------------------------
FORMATION_PROFILES: Dict[str, Dict[str, float]] = {
    "4-4-2":    {"attacking": 0.50, "defensive": 0.65, "midfield_control": 0.50, "width": 0.60},
    "4-3-3":    {"attacking": 0.75, "defensive": 0.45, "midfield_control": 0.55, "width": 0.80},
    "3-5-2":    {"attacking": 0.55, "defensive": 0.50, "midfield_control": 0.80, "width": 0.55},
    "4-2-3-1":  {"attacking": 0.65, "defensive": 0.55, "midfield_control": 0.70, "width": 0.65},
    "5-4-1":    {"attacking": 0.25, "defensive": 0.85, "midfield_control": 0.55, "width": 0.40},
    "5-3-2":    {"attacking": 0.35, "defensive": 0.80, "midfield_control": 0.50, "width": 0.35},
    "3-4-3":    {"attacking": 0.80, "defensive": 0.35, "midfield_control": 0.60, "width": 0.75},
    "4-5-1":    {"attacking": 0.30, "defensive": 0.75, "midfield_control": 0.70, "width": 0.50},
    "4-1-4-1":  {"attacking": 0.35, "defensive": 0.70, "midfield_control": 0.65, "width": 0.55},
    "4-1-2-1-2":{"attacking": 0.55, "defensive": 0.55, "midfield_control": 0.75, "width": 0.30},
    "3-4-1-2":  {"attacking": 0.65, "defensive": 0.40, "midfield_control": 0.65, "width": 0.60},
    "4-4-1-1":  {"attacking": 0.45, "defensive": 0.65, "midfield_control": 0.55, "width": 0.55},
    "3-1-4-2":  {"attacking": 0.60, "defensive": 0.45, "midfield_control": 0.70, "width": 0.65},
    "4-3-2-1":  {"attacking": 0.55, "defensive": 0.55, "midfield_control": 0.70, "width": 0.35},
}

# Player-type contribution weights for substitution impact
PLAYER_TYPE_WEIGHTS: Dict[str, Dict[str, float]] = {
    "attacker":   {"goal_threat": 0.80, "creativity": 0.50, "defensive": 0.10, "energy": 0.70},
    "midfielder": {"goal_threat": 0.30, "creativity": 0.70, "defensive": 0.50, "energy": 0.65},
    "defender":   {"goal_threat": 0.05, "creativity": 0.20, "defensive": 0.85, "energy": 0.55},
    "winger":     {"goal_threat": 0.55, "creativity": 0.65, "defensive": 0.20, "energy": 0.75},
    "goalkeeper":  {"goal_threat": 0.00, "creativity": 0.05, "defensive": 0.95, "energy": 0.30},
}

# Set-piece delivery approach base success rates (from coaching literature)
SET_PIECE_SUCCESS_RATES: Dict[str, float] = {
    "short":     0.12,
    "direct":    0.08,
    "variation":  0.15,
    "inswinger": 0.10,
    "outswinger": 0.09,
}

# Number of stochastic runs used when estimating causal effects
CAUSAL_SIMULATION_RUNS = 4


class AnalysisType(Enum):
    """Types of what-if analysis"""
    COUNTERFACTUAL = "counterfactual"
    SENSITIVITY = "sensitivity"
    CAUSAL_INFERENCE = "causal_inference"
    TACTICAL_OPTIMIZATION = "tactical_optimization"
    HISTORICAL_LEARNING = "historical_learning"


class CriticalMoment(Enum):
    """Types of critical moments in matches"""
    FORMATION_CHANGE = "formation_change"
    SUBSTITUTION = "substitution"
    TACTICAL_ADJUSTMENT = "tactical_adjustment"
    SET_PIECE = "set_piece"
    GOAL_SCORED = "goal_scored"
    GOAL_CONCEDED = "goal_conceded"
    RED_CARD = "red_card"
    PENALTY = "penalty"


@dataclass
class WhatIfScenario:
    """Represents a what-if scenario for analysis"""
    scenario_id: str
    original_match_id: str
    analysis_type: AnalysisType
    critical_moment: CriticalMoment
    modification_point: int  # Minute when change would occur
    tactical_changes: List[Dict[str, Any]]
    context: Dict[str, Any]
    expected_impact: Optional[str] = None
    confidence_level: float = 0.0
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class CounterfactualResult:
    """Results from counterfactual analysis"""
    analysis_id: str
    original_outcome: Dict[str, Any]
    counterfactual_outcome: Dict[str, Any]
    impact_analysis: Dict[str, Any]
    causal_factors: List[Dict[str, Any]]
    confidence_score: float
    learning_insights: List[str]
    tactical_recommendations: List[str]
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class CriticalMomentAnalysis:
    """Analysis of a critical moment in a match"""
    moment_id: str
    match_id: str
    minute: int
    moment_type: CriticalMoment
    original_action: Dict[str, Any]
    alternative_actions: List[Dict[str, Any]]
    impact_scores: Dict[str, float]
    optimal_action: Optional[Dict[str, Any]] = None
    learning_value: float = 0.0


@dataclass
class MultiScenarioComparison:
    """Result of comparing multiple what-if scenarios."""
    comparison_id: str
    scenario_results: List[Dict[str, Any]]
    comparison_matrix: Dict[str, Dict[str, float]]
    pareto_optimal: List[str]
    ranked_recommendations: List[Dict[str, Any]]
    created_at: datetime = field(default_factory=datetime.now)


# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def _get_formation_profile(formation: str) -> Dict[str, float]:
    """Return the profile for a formation, falling back to a balanced default."""
    return FORMATION_PROFILES.get(formation, {"attacking": 0.50, "defensive": 0.50,
                                               "midfield_control": 0.50, "width": 0.50})


def _minute_decay_factor(minute: int) -> float:
    """
    Return a multiplier reflecting how much remaining match time amplifies an
    action's compounding effect.  Changes at minute 0 have the most time to
    compound; changes at minute 89 have almost none.
    """
    remaining = max(0, 90 - minute)
    # Normalised so minute-0 yields ~1.3 and minute-89 yields ~0.55
    return 0.55 + 0.75 * (remaining / 90.0)


def _score_state_factor(score_diff: int) -> float:
    """
    Return a multiplier based on the current score differential (team1 - team2).
    When losing, changes have higher *potential* impact (desperation premium).
    When winning comfortably, the marginal value is lower.
    """
    if score_diff < -1:
        return 1.30  # Losing badly - high potential swing
    elif score_diff == -1:
        return 1.15  # Losing by one
    elif score_diff == 0:
        return 1.00  # Level
    elif score_diff == 1:
        return 0.85  # Leading by one
    else:
        return 0.70  # Leading comfortably


def _fatigue_factor(minute: int, base_fatigue: float = 0.0) -> float:
    """
    Estimate fatigue at a given minute (0-1 scale).
    Players accumulate fatigue roughly linearly with a slight exponential tail.
    """
    linear_component = minute / 90.0
    exponential_tail = 0.0 if minute < 70 else 0.15 * ((minute - 70) / 20.0) ** 2
    return min(1.0, base_fatigue + linear_component * 0.7 + exponential_tail)


class WhatIfEngine:
    """
    Advanced what-if analysis engine that performs counterfactual analysis
    on historical matches to identify optimal tactical decisions.
    """

    def __init__(self, simulator: Optional[TacticalEvolutionSimulator] = None):
        self.simulator = simulator or TacticalEvolutionSimulator()
        self.analysis_cache: Dict[str, CounterfactualResult] = {}
        self.critical_moments_db: Dict[str, CriticalMomentAnalysis] = {}
        self.tactical_knowledge_base: Dict[str, Any] = {}

        # Analysis parameters
        self.min_confidence_threshold = 0.6
        self.max_alternative_scenarios = 10
        self.analysis_depth = "standard"  # "quick", "standard", "deep"

        # Initialise sub-systems
        self._init_knowledge_base()
        self._init_critical_moment_detector()

    # ------------------------------------------------------------------
    # Initialisation helpers
    # ------------------------------------------------------------------

    def _init_knowledge_base(self):
        """Initialise tactical knowledge base with structured categories."""
        self.tactical_knowledge_base = {
            # formation -> list of {opponent_type, impact, context, ...}
            "formation_effectiveness": defaultdict(list),
            # (minute_bucket, score_state) -> list of outcome diffs
            "substitution_patterns": defaultdict(list),
            # tactical_adjustment_type -> list of {context, outcome_diff, ...}
            "tactical_adaptations": defaultdict(list),
            # moment_type -> list of moment records
            "critical_moment_patterns": defaultdict(list),
            # generic successful pattern descriptions
            "success_factors": defaultdict(list),
            # generic failure pattern descriptions
            "failure_patterns": defaultdict(list),
            # Decision tree entries: (situation_key) -> best action + stats
            "decision_tree": defaultdict(list),
        }

    def _init_critical_moment_detector(self):
        """Initialise critical moment detection thresholds."""
        self.critical_moment_detector = {
            "formation_change_threshold": 0.7,
            "substitution_impact_threshold": 0.6,
            "tactical_adjustment_threshold": 0.5,
            "momentum_shift_threshold": 0.8,
        }

    # ------------------------------------------------------------------
    # Main public API
    # ------------------------------------------------------------------

    def analyze_historical_match(
        self,
        match_data: Dict[str, Any],
        analysis_type: AnalysisType = AnalysisType.COUNTERFACTUAL,
    ) -> CounterfactualResult:
        """
        Perform comprehensive what-if analysis on a historical match.

        Args:
            match_data: Historical match data.
            analysis_type: Type of analysis to perform.

        Returns:
            CounterfactualResult with detailed analysis.
        """
        match_id = match_data.get(
            "match_id", f"match_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        )
        original_outcome = self._extract_match_outcome(match_data)

        # Identify critical moments
        critical_moments = self._identify_critical_moments(match_data)

        # Generate what-if scenarios
        what_if_scenarios = self._generate_what_if_scenarios(
            match_data, critical_moments, analysis_type
        )

        # Run counterfactual analysis for every scenario
        counterfactual_outcomes: List[Dict[str, Any]] = []
        for scenario in what_if_scenarios:
            outcome = self._run_counterfactual_analysis(scenario, match_data)
            counterfactual_outcomes.append(outcome)

        # Analyse impact
        impact_analysis = self._analyze_impact(original_outcome, counterfactual_outcomes)

        # Identify causal factors (with repeated simulation runs)
        causal_factors = self._identify_causal_factors(
            match_data, critical_moments, counterfactual_outcomes
        )

        # Generate learning insights
        learning_insights = self._generate_learning_insights(
            impact_analysis, causal_factors, match_data
        )

        # Generate tactical recommendations
        tactical_recommendations = self._generate_tactical_recommendations(
            impact_analysis, causal_factors, match_data
        )

        # Calculate confidence score
        confidence_score = self._calculate_analysis_confidence(
            critical_moments, counterfactual_outcomes, match_data
        )

        result = CounterfactualResult(
            analysis_id=f"whatif_{match_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            original_outcome=original_outcome,
            counterfactual_outcome=self._aggregate_counterfactual_outcomes(
                counterfactual_outcomes
            ),
            impact_analysis=impact_analysis,
            causal_factors=causal_factors,
            confidence_score=confidence_score,
            learning_insights=learning_insights,
            tactical_recommendations=tactical_recommendations,
        )

        # Cache result
        self.analysis_cache[result.analysis_id] = result

        # Update knowledge base
        self._update_knowledge_base(result, critical_moments, match_data)

        return result

    # ------------------------------------------------------------------
    # Multi-scenario comparison (new method)
    # ------------------------------------------------------------------

    def run_multi_scenario_comparison(
        self,
        match_data: Dict[str, Any],
        scenarios: List[WhatIfScenario],
    ) -> MultiScenarioComparison:
        """
        Run multiple what-if scenarios, compare them, and return the
        Pareto-optimal set together with a ranked recommendation list.

        Args:
            match_data: The base match data to modify.
            scenarios: A list of WhatIfScenario objects to evaluate.

        Returns:
            MultiScenarioComparison with comparison matrix, Pareto front,
            and ranked recommendations.
        """
        original_outcome = self._extract_match_outcome(match_data)
        original_t1 = original_outcome["final_score"]["team1"]
        original_t2 = original_outcome["final_score"]["team2"]

        scenario_results: List[Dict[str, Any]] = []

        for scenario in scenarios:
            outcome = self._run_counterfactual_analysis(scenario, match_data)
            cf_score = outcome["outcome"]
            # Derive attacking benefit (goals scored more than original) and
            # defensive benefit (goals conceded fewer than original).
            attacking_delta = cf_score.get("team1", 0) - original_t1
            defensive_delta = original_t2 - cf_score.get("team2", 0)

            scenario_results.append({
                "scenario_id": scenario.scenario_id,
                "scenario": scenario,
                "outcome": outcome,
                "attacking_delta": attacking_delta,
                "defensive_delta": defensive_delta,
                "confidence": outcome["confidence"],
                "goal_diff_improvement": attacking_delta + defensive_delta,
            })

        # Build comparison matrix  (scenario x scenario)
        comparison_matrix: Dict[str, Dict[str, float]] = {}
        for sr in scenario_results:
            sid = sr["scenario_id"]
            comparison_matrix[sid] = {}
            for other in scenario_results:
                osid = other["scenario_id"]
                if sid == osid:
                    comparison_matrix[sid][osid] = 0.0
                else:
                    # Positive means *sid* is better than *osid*
                    comparison_matrix[sid][osid] = (
                        sr["goal_diff_improvement"] - other["goal_diff_improvement"]
                    )

        # Identify Pareto-optimal scenarios.
        # A scenario is Pareto-optimal if no other scenario is strictly better
        # on BOTH attacking_delta AND defensive_delta.
        pareto_ids: List[str] = []
        for sr in scenario_results:
            dominated = False
            for other in scenario_results:
                if other["scenario_id"] == sr["scenario_id"]:
                    continue
                if (other["attacking_delta"] >= sr["attacking_delta"]
                        and other["defensive_delta"] >= sr["defensive_delta"]
                        and (other["attacking_delta"] > sr["attacking_delta"]
                             or other["defensive_delta"] > sr["defensive_delta"])):
                    dominated = True
                    break
            if not dominated:
                pareto_ids.append(sr["scenario_id"])

        # Rank all scenarios by a composite score weighted by confidence
        ranked: List[Dict[str, Any]] = []
        for sr in scenario_results:
            composite = (
                sr["goal_diff_improvement"] * 0.60
                + sr["confidence"] * 0.25
                + (1.0 if sr["scenario_id"] in pareto_ids else 0.0) * 0.15
            )
            ranked.append({
                "scenario_id": sr["scenario_id"],
                "composite_score": round(composite, 4),
                "attacking_delta": sr["attacking_delta"],
                "defensive_delta": sr["defensive_delta"],
                "confidence": sr["confidence"],
                "is_pareto_optimal": sr["scenario_id"] in pareto_ids,
            })
        ranked.sort(key=lambda r: r["composite_score"], reverse=True)

        return MultiScenarioComparison(
            comparison_id=f"multi_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            scenario_results=scenario_results,
            comparison_matrix=comparison_matrix,
            pareto_optimal=pareto_ids,
            ranked_recommendations=ranked,
        )

    # ------------------------------------------------------------------
    # Outcome extraction
    # ------------------------------------------------------------------

    def _extract_match_outcome(self, match_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract match outcome from match data."""
        outcome: Dict[str, Any] = {
            "final_score": {"team1": 0, "team2": 0},
            "possession": {"team1": 0.5, "team2": 0.5},
            "key_events": [],
            "tactical_changes": [],
            "player_performance": {},
        }

        results = match_data.get("results", [])
        possession_samples_t1: List[float] = []

        for result in results:
            events = result.get("events", [])
            for event in events:
                if event.get("type") == "goal":
                    team = event.get("team", "team1")
                    outcome["final_score"][team] = outcome["final_score"].get(team, 0) + 1
                    outcome["key_events"].append(event)
                elif event.get("type") in (
                    "substitution",
                    "formation_change",
                    "tactical_adjustment",
                ):
                    outcome["tactical_changes"].append(event)

            # Accumulate possession if present
            poss = result.get("possession", {})
            if "team1" in poss:
                possession_samples_t1.append(poss["team1"])

        if possession_samples_t1:
            avg_p = float(np.mean(possession_samples_t1))
            outcome["possession"] = {"team1": avg_p, "team2": 1.0 - avg_p}

        return outcome

    # ------------------------------------------------------------------
    # Critical moment identification
    # ------------------------------------------------------------------

    def _identify_critical_moments(
        self, match_data: Dict[str, Any]
    ) -> List[CriticalMomentAnalysis]:
        """Identify critical moments in the match."""
        critical_moments: List[CriticalMomentAnalysis] = []
        results = match_data.get("results", [])

        for i, result in enumerate(results):
            minute = result.get("timestamp", i)
            events = result.get("events", [])

            for event in events:
                moment_type = self._classify_critical_moment(event)
                if moment_type is not None:
                    moment = CriticalMomentAnalysis(
                        moment_id=f"moment_{minute}_{len(critical_moments)}",
                        match_id=match_data.get("match_id", "unknown"),
                        minute=minute,
                        moment_type=moment_type,
                        original_action=event,
                        alternative_actions=[],
                        impact_scores={},
                    )
                    critical_moments.append(moment)

        # Enrich each critical moment
        for moment in critical_moments:
            match_context = self._extract_match_context(match_data, moment.minute)
            moment.alternative_actions = self._generate_alternative_actions(moment)
            moment.impact_scores = self._calculate_impact_scores(moment, match_context)
            moment.optimal_action = self._identify_optimal_action(moment)
            moment.learning_value = self._calculate_learning_value(moment)

        return critical_moments

    def _classify_critical_moment(
        self, event: Dict[str, Any]
    ) -> Optional[CriticalMoment]:
        """Classify an event as a critical moment type."""
        event_type = event.get("type", "")

        mapping = {
            "goal": CriticalMoment.GOAL_SCORED,
            "goal_conceded": CriticalMoment.GOAL_CONCEDED,
            "substitution": CriticalMoment.SUBSTITUTION,
            "formation_change": CriticalMoment.FORMATION_CHANGE,
            "corner": CriticalMoment.SET_PIECE,
            "free_kick": CriticalMoment.SET_PIECE,
            "penalty": CriticalMoment.PENALTY,
            "red_card": CriticalMoment.RED_CARD,
        }

        if event_type in mapping:
            return mapping[event_type]
        if "tactical" in event_type.lower():
            return CriticalMoment.TACTICAL_ADJUSTMENT
        return None

    # ------------------------------------------------------------------
    # Alternative action generation
    # ------------------------------------------------------------------

    def _generate_alternative_actions(
        self, moment: CriticalMomentAnalysis
    ) -> List[Dict[str, Any]]:
        """Generate alternative actions for a critical moment."""
        alternatives: List[Dict[str, Any]] = []

        if moment.moment_type == CriticalMoment.FORMATION_CHANGE:
            current_formation = moment.original_action.get("formation", "4-4-2")
            for formation, profile in FORMATION_PROFILES.items():
                if formation != current_formation:
                    alternatives.append({
                        "type": "formation_change",
                        "formation": formation,
                        "profile": profile,
                        "reasoning": self._formation_reasoning(current_formation, formation),
                    })
            # Limit to top-5 most different from current
            current_profile = _get_formation_profile(current_formation)
            alternatives.sort(
                key=lambda a: sum(
                    abs(a["profile"][k] - current_profile[k])
                    for k in current_profile
                ),
                reverse=True,
            )
            alternatives = alternatives[:5]

        elif moment.moment_type == CriticalMoment.SUBSTITUTION:
            for ptype, weights in PLAYER_TYPE_WEIGHTS.items():
                alternatives.append({
                    "type": "substitution",
                    "player_type": ptype,
                    "weights": weights,
                    "reasoning": f"Bring on {ptype} for fresh legs and tactical shift",
                })

        elif moment.moment_type == CriticalMoment.SET_PIECE:
            for approach, base_rate in SET_PIECE_SUCCESS_RATES.items():
                alternatives.append({
                    "type": "set_piece_strategy",
                    "approach": approach,
                    "base_success_rate": base_rate,
                    "reasoning": f"{approach.title()} delivery ({base_rate*100:.0f}% base conversion)",
                })

        elif moment.moment_type == CriticalMoment.TACTICAL_ADJUSTMENT:
            for adjustment in ("high_press", "low_block", "counter_attack", "possession_control"):
                alternatives.append({
                    "type": "tactical_adjustment",
                    "adjustment": adjustment,
                    "reasoning": f"Switch to {adjustment.replace('_', ' ')} style",
                })

        return alternatives

    @staticmethod
    def _formation_reasoning(current: str, proposed: str) -> str:
        cur = _get_formation_profile(current)
        pro = _get_formation_profile(proposed)
        diffs = {k: pro[k] - cur[k] for k in cur}
        biggest = max(diffs, key=lambda k: abs(diffs[k]))
        direction = "more" if diffs[biggest] > 0 else "less"
        return f"Switch to {proposed}: {direction} {biggest.replace('_', ' ')} ({diffs[biggest]:+.2f})"

    # ------------------------------------------------------------------
    # Impact scoring (replaces random.uniform)
    # ------------------------------------------------------------------

    def _calculate_impact_scores(
        self,
        moment: CriticalMomentAnalysis,
        match_context: Dict[str, Any],
    ) -> Dict[str, float]:
        """
        Calculate impact scores for each alternative action.

        The score is built from:
        - A base effectiveness derived from the action type itself.
        - A minute-decay factor (early > late).
        - A score-state factor (losing increases potential impact).
        - A fatigue factor (substitutions become more impactful as fatigue grows).
        """
        impact_scores: Dict[str, float] = {}

        score = match_context.get("score", {"team1": 0, "team2": 0})
        score_diff = score.get("team1", 0) - score.get("team2", 0)
        minute = moment.minute

        minute_factor = _minute_decay_factor(minute)
        state_factor = _score_state_factor(score_diff)
        fatigue = _fatigue_factor(minute)

        for i, alternative in enumerate(moment.alternative_actions):
            base_impact = self._compute_base_impact(
                moment, alternative, match_context, fatigue
            )
            # Combine factors multiplicatively then clamp to [0, 1]
            combined = base_impact * minute_factor * state_factor
            impact_scores[f"alternative_{i}"] = float(np.clip(combined, 0.0, 1.0))

        return impact_scores

    def _compute_base_impact(
        self,
        moment: CriticalMomentAnalysis,
        alternative: Dict[str, Any],
        match_context: Dict[str, Any],
        fatigue: float,
    ) -> float:
        """Compute the raw base impact for a single alternative action."""
        if moment.moment_type == CriticalMoment.FORMATION_CHANGE:
            return self._formation_change_impact(moment, alternative, match_context)

        if moment.moment_type == CriticalMoment.SUBSTITUTION:
            return self._substitution_impact(moment, alternative, match_context, fatigue)

        if moment.moment_type == CriticalMoment.SET_PIECE:
            return self._set_piece_impact(alternative, match_context)

        if moment.moment_type == CriticalMoment.TACTICAL_ADJUSTMENT:
            return self._tactical_adjustment_impact(alternative, match_context)

        # For other moment types (goal scored, red card, etc.) the impact is
        # contextual but fixed -- these are events, not choices.
        return 0.40

    def _formation_change_impact(
        self,
        moment: CriticalMomentAnalysis,
        alternative: Dict[str, Any],
        match_context: Dict[str, Any],
    ) -> float:
        """
        Impact of switching formation.

        Compare proposed formation's profile against the current one, weighting
        by what the match context demands (e.g. if losing, attacking matters
        more; if leading, defensive matters more).
        """
        current_formation = moment.original_action.get("formation", "4-4-2")
        proposed_formation = alternative.get("formation", "4-4-2")
        cur_prof = _get_formation_profile(current_formation)
        pro_prof = _get_formation_profile(proposed_formation)

        score = match_context.get("score", {"team1": 0, "team2": 0})
        diff = score.get("team1", 0) - score.get("team2", 0)

        # Context-dependent weights
        if diff < 0:
            # Losing - attacking matters more
            weights = {"attacking": 0.45, "defensive": 0.15, "midfield_control": 0.25, "width": 0.15}
        elif diff > 0:
            # Winning - defensive matters more
            weights = {"attacking": 0.15, "defensive": 0.45, "midfield_control": 0.25, "width": 0.15}
        else:
            weights = {"attacking": 0.30, "defensive": 0.30, "midfield_control": 0.25, "width": 0.15}

        # Weighted improvement over current formation
        improvement = sum(
            weights[k] * max(0.0, pro_prof[k] - cur_prof[k])
            for k in weights
        )
        # Also consider how well the knowledge base rates this formation
        kb_bonus = self._kb_formation_bonus(proposed_formation, match_context)

        return float(np.clip(improvement + kb_bonus, 0.05, 0.85))

    def _kb_formation_bonus(
        self, formation: str, match_context: Dict[str, Any]
    ) -> float:
        """
        Look up the knowledge base for historical formation effectiveness and
        return a small bonus/penalty.
        """
        records = self.tactical_knowledge_base.get("formation_effectiveness", {}).get(formation, [])
        if not records:
            return 0.0
        avg_impact = float(np.mean([r.get("impact_score", 0.5) for r in records]))
        return (avg_impact - 0.5) * 0.20  # up to +/-0.10 bonus

    def _substitution_impact(
        self,
        moment: CriticalMomentAnalysis,
        alternative: Dict[str, Any],
        match_context: Dict[str, Any],
        fatigue: float,
    ) -> float:
        """
        Impact of a substitution.

        Considers: player type being brought in, current fatigue, and tactical need
        based on the score state.
        """
        ptype = alternative.get("player_type", "midfielder")
        weights = alternative.get("weights", PLAYER_TYPE_WEIGHTS.get(ptype, {}))

        score = match_context.get("score", {"team1": 0, "team2": 0})
        diff = score.get("team1", 0) - score.get("team2", 0)

        # Tactical need vector
        if diff < 0:
            need = {"goal_threat": 0.50, "creativity": 0.30, "defensive": 0.05, "energy": 0.15}
        elif diff > 0:
            need = {"goal_threat": 0.10, "creativity": 0.15, "defensive": 0.50, "energy": 0.25}
        else:
            need = {"goal_threat": 0.30, "creativity": 0.25, "defensive": 0.25, "energy": 0.20}

        # Dot product of player contribution and tactical need
        alignment = sum(weights.get(k, 0) * need.get(k, 0) for k in need)

        # Fatigue bonus: the more fatigued the squad, the more a sub helps
        fatigue_bonus = fatigue * 0.25

        # Knowledge-base substitution pattern bonus
        kb_bonus = self._kb_substitution_bonus(ptype, moment.minute, diff)

        return float(np.clip(alignment + fatigue_bonus + kb_bonus, 0.05, 0.85))

    def _kb_substitution_bonus(
        self, player_type: str, minute: int, score_diff: int
    ) -> float:
        """Look up knowledge base for historical substitution effectiveness."""
        minute_bucket = "early" if minute < 60 else ("mid" if minute < 75 else "late")
        state = "losing" if score_diff < 0 else ("winning" if score_diff > 0 else "drawing")
        key = (minute_bucket, state)
        records = self.tactical_knowledge_base.get("substitution_patterns", {}).get(key, [])
        if not records:
            return 0.0
        avg_diff = float(np.mean([r.get("outcome_diff", 0.0) for r in records]))
        return np.clip(avg_diff * 0.10, -0.05, 0.10)

    def _set_piece_impact(
        self, alternative: Dict[str, Any], match_context: Dict[str, Any]
    ) -> float:
        """
        Impact of a set-piece delivery change.

        Uses the base success rate for the approach, adjusted by the opponent's
        defensive weakness (if available in context).
        """
        approach = alternative.get("approach", "direct")
        base_rate = alternative.get(
            "base_success_rate",
            SET_PIECE_SUCCESS_RATES.get(approach, 0.08),
        )

        # Opponent weakness modifier from context
        opponent_defensive = match_context.get("opponent_profile", {}).get(
            "defensive_weakness", 0.0
        )
        adjusted_rate = base_rate * (1.0 + opponent_defensive)

        # Normalise to the 0-1 impact scale (a 15% conversion is very high)
        return float(np.clip(adjusted_rate / 0.20, 0.05, 0.85))

    def _tactical_adjustment_impact(
        self, alternative: Dict[str, Any], match_context: Dict[str, Any]
    ) -> float:
        """Impact of a tactical style adjustment (press, block, counter, possession)."""
        adjustment = alternative.get("adjustment", "possession_control")

        # Baseline effectiveness per adjustment
        baseline = {
            "high_press": 0.55,
            "low_block": 0.45,
            "counter_attack": 0.50,
            "possession_control": 0.50,
        }
        base = baseline.get(adjustment, 0.45)

        # Context modifiers
        score = match_context.get("score", {"team1": 0, "team2": 0})
        diff = score.get("team1", 0) - score.get("team2", 0)

        if adjustment == "high_press" and diff >= 1:
            base += 0.10  # Pressing when leading can close games
        elif adjustment == "low_block" and diff >= 1:
            base += 0.08  # Defensive when leading is safer
        elif adjustment == "counter_attack" and diff < 0:
            base += 0.12  # Counter when losing can catch opponent off-guard

        return float(np.clip(base, 0.05, 0.85))

    # ------------------------------------------------------------------
    # Optimal action & learning value
    # ------------------------------------------------------------------

    def _identify_optimal_action(
        self, moment: CriticalMomentAnalysis
    ) -> Optional[Dict[str, Any]]:
        """Identify the best-scoring alternative action."""
        if not moment.impact_scores:
            return None

        best_key = max(moment.impact_scores, key=lambda k: moment.impact_scores[k])
        idx = int(best_key.split("_")[1])
        if idx < len(moment.alternative_actions):
            return moment.alternative_actions[idx]
        return None

    def _calculate_learning_value(self, moment: CriticalMomentAnalysis) -> float:
        """
        Learning value combines the best achievable impact with a novelty
        factor (how different is the optimal action from what actually happened).
        """
        if not moment.impact_scores:
            return 0.0

        max_impact = max(moment.impact_scores.values())

        # Novelty: 1.0 if the optimal action is a completely different type
        # from the original, 0.5 if the same type but different parameters.
        optimal = moment.optimal_action or {}
        original_type = moment.original_action.get("type", "")
        optimal_type = optimal.get("type", "")
        novelty = 1.0 if optimal_type != original_type else 0.5

        # Knowledge-base frequency discount: patterns we have seen many times
        # have lower marginal learning value.
        pattern_key = moment.moment_type.value
        kb_records = self.tactical_knowledge_base.get("critical_moment_patterns", {}).get(
            pattern_key, []
        )
        frequency_discount = 1.0 / (1.0 + 0.1 * len(kb_records))

        learning_value = max_impact * novelty * frequency_discount
        return float(np.clip(learning_value, 0.0, 1.0))

    # ------------------------------------------------------------------
    # Scenario generation
    # ------------------------------------------------------------------

    def _generate_what_if_scenarios(
        self,
        match_data: Dict[str, Any],
        critical_moments: List[CriticalMomentAnalysis],
        analysis_type: AnalysisType,
    ) -> List[WhatIfScenario]:
        """Generate what-if scenarios based on critical moments."""
        scenarios: List[WhatIfScenario] = []

        for moment in critical_moments:
            if moment.learning_value < 0.15:
                continue  # Skip low-value moments

            for i, alternative in enumerate(moment.alternative_actions):
                scenario = WhatIfScenario(
                    scenario_id=f"scenario_{moment.moment_id}_{i}",
                    original_match_id=match_data.get("match_id", "unknown"),
                    analysis_type=analysis_type,
                    critical_moment=moment.moment_type,
                    modification_point=moment.minute,
                    tactical_changes=[alternative],
                    context={
                        "original_action": moment.original_action,
                        "match_context": self._extract_match_context(
                            match_data, moment.minute
                        ),
                    },
                    confidence_level=moment.impact_scores.get(f"alternative_{i}", 0.0),
                )
                scenarios.append(scenario)

        # Sort by confidence descending, then limit
        scenarios.sort(key=lambda s: s.confidence_level, reverse=True)
        return scenarios[: self.max_alternative_scenarios]

    def _extract_match_context(
        self, match_data: Dict[str, Any], minute: int
    ) -> Dict[str, Any]:
        """Extract match context (score, possession, momentum, fatigue) at a minute."""
        context: Dict[str, Any] = {
            "score": {"team1": 0, "team2": 0},
            "possession": {"team1": 0.5, "team2": 0.5},
            "momentum": {"team1": 0.5, "team2": 0.5},
            "fatigue_levels": {
                "team1": _fatigue_factor(minute),
                "team2": _fatigue_factor(minute),
            },
        }

        results = match_data.get("results", [])
        poss_samples: List[float] = []
        goals_t1_recent = 0
        goals_t2_recent = 0

        for result in results:
            ts = result.get("timestamp", 0)
            if ts > minute:
                break
            events = result.get("events", [])
            for event in events:
                if event.get("type") == "goal":
                    team = event.get("team", "team1")
                    context["score"][team] = context["score"].get(team, 0) + 1
                    # Track recent goals for momentum
                    if ts >= minute - 15:
                        if team == "team1":
                            goals_t1_recent += 1
                        else:
                            goals_t2_recent += 1
            poss = result.get("possession", {})
            if "team1" in poss:
                poss_samples.append(poss["team1"])

        if poss_samples:
            avg = float(np.mean(poss_samples))
            context["possession"] = {"team1": avg, "team2": 1.0 - avg}

        # Momentum: recent goals shift momentum
        base_mom = 0.5
        t1_mom = base_mom + 0.15 * goals_t1_recent - 0.10 * goals_t2_recent
        t2_mom = 1.0 - t1_mom
        context["momentum"] = {
            "team1": float(np.clip(t1_mom, 0.1, 0.9)),
            "team2": float(np.clip(t2_mom, 0.1, 0.9)),
        }

        # Attach opponent profile from match data if present
        if "opponent_profile" in match_data:
            context["opponent_profile"] = match_data["opponent_profile"]

        return context

    # ------------------------------------------------------------------
    # Counterfactual simulation
    # ------------------------------------------------------------------

    def _run_counterfactual_analysis(
        self, scenario: WhatIfScenario, match_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Run counterfactual analysis for a single scenario.

        After running the simulation, compare the counterfactual events with
        the original events minute-by-minute, identify divergence points, and
        calculate a "reality distance".
        """
        tactical_scenario = TacticalScenario(
            scenario_id=scenario.scenario_id,
            name=f"What-if: {scenario.critical_moment.value}",
            description=f"Alternative action at minute {scenario.modification_point}",
            modifications=scenario.tactical_changes,
            context=scenario.context,
            confidence_level=scenario.confidence_level,
        )

        simulation_result: SimulationResult = self.simulator.simulate_tactical_scenario(
            tactical_scenario, match_data, simulation_depth=self.analysis_depth
        )

        # --- Divergence and reality-distance analysis ---
        original_events = self._collect_events_by_minute(match_data)
        cf_events = self._collect_events_by_minute_from_sim(simulation_result)
        divergence_points = self._find_divergence_points(
            original_events, cf_events, scenario.modification_point
        )
        reality_distance = self._calculate_reality_distance(
            original_events, cf_events, match_data, simulation_result
        )

        return {
            "scenario_id": scenario.scenario_id,
            "outcome": simulation_result.match_outcome,
            "effectiveness": simulation_result.tactical_effectiveness,
            "confidence": simulation_result.confidence_score,
            "key_moments": simulation_result.key_moments,
            "divergence_points": divergence_points,
            "reality_distance": reality_distance,
        }

    def _collect_events_by_minute(
        self, match_data: Dict[str, Any]
    ) -> Dict[int, List[Dict[str, Any]]]:
        """Collect original match events keyed by minute."""
        by_minute: Dict[int, List[Dict[str, Any]]] = defaultdict(list)
        for result in match_data.get("results", []):
            minute = result.get("timestamp", 0)
            for event in result.get("events", []):
                by_minute[minute].append(event)
        return dict(by_minute)

    def _collect_events_by_minute_from_sim(
        self, sim_result: SimulationResult
    ) -> Dict[int, List[Dict[str, Any]]]:
        """Collect counterfactual events from a simulation result keyed by minute."""
        by_minute: Dict[int, List[Dict[str, Any]]] = defaultdict(list)
        for km in sim_result.key_moments:
            m = km.get("minute", 0)
            by_minute[m].append(km)
        return dict(by_minute)

    def _find_divergence_points(
        self,
        original: Dict[int, List[Dict[str, Any]]],
        counterfactual: Dict[int, List[Dict[str, Any]]],
        modification_minute: int,
    ) -> List[Dict[str, Any]]:
        """
        Identify minutes where the original and counterfactual timelines differ.
        Only examines minutes at or after the modification point.
        """
        divergence_points: List[Dict[str, Any]] = []
        all_minutes = sorted(set(list(original.keys()) + list(counterfactual.keys())))

        for minute in all_minutes:
            if minute < modification_minute:
                continue
            orig_events = original.get(minute, [])
            cf_events = counterfactual.get(minute, [])

            orig_types = sorted([e.get("type", "") for e in orig_events])
            cf_types = sorted([e.get("type", "") for e in cf_events])

            if orig_types != cf_types:
                divergence_points.append({
                    "minute": minute,
                    "original_events": orig_types,
                    "counterfactual_events": cf_types,
                    "divergence_magnitude": abs(len(orig_types) - len(cf_types))
                    + sum(1 for a, b in zip(orig_types, cf_types) if a != b),
                })

        return divergence_points

    def _calculate_reality_distance(
        self,
        original_events: Dict[int, List[Dict[str, Any]]],
        cf_events: Dict[int, List[Dict[str, Any]]],
        match_data: Dict[str, Any],
        sim_result: SimulationResult,
    ) -> float:
        """
        Calculate how different the counterfactual timeline is from reality.

        Components:
        - Score distance (normalised goal difference)
        - Event-count distance
        - Key-moment divergence count
        """
        # Score distance
        orig_outcome = self._extract_match_outcome(match_data)
        orig_score = orig_outcome["final_score"]
        cf_score = sim_result.match_outcome
        score_dist = (
            abs(cf_score.get("team1", 0) - orig_score.get("team1", 0))
            + abs(cf_score.get("team2", 0) - orig_score.get("team2", 0))
        )

        # Event count distance
        orig_count = sum(len(v) for v in original_events.values())
        cf_count = sum(len(v) for v in cf_events.values())
        event_dist = abs(orig_count - cf_count)

        # Normalise and combine
        normalised_score = score_dist / max(
            1, orig_score.get("team1", 0) + orig_score.get("team2", 0) + 1
        )
        normalised_event = event_dist / max(1, orig_count + 1)

        return float(np.clip(normalised_score * 0.6 + normalised_event * 0.4, 0.0, 1.0))

    # ------------------------------------------------------------------
    # Impact analysis
    # ------------------------------------------------------------------

    def _analyze_impact(
        self,
        original_outcome: Dict[str, Any],
        counterfactual_outcomes: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Analyse the impact of all counterfactual scenarios vs original."""
        impact_analysis: Dict[str, Any] = {
            "score_impact": {},
            "possession_impact": {},
            "effectiveness_impact": {},
            "overall_impact": {},
            "divergence_summary": {},
        }

        original_score = original_outcome["final_score"]

        for outcome in counterfactual_outcomes:
            sid = outcome["scenario_id"]
            cf_score = outcome["outcome"]

            score_diff = {
                "team1": cf_score.get("team1", 0) - original_score.get("team1", 0),
                "team2": cf_score.get("team2", 0) - original_score.get("team2", 0),
            }
            impact_analysis["score_impact"][sid] = score_diff

            effectiveness = outcome.get("effectiveness", {})
            impact_analysis["effectiveness_impact"][sid] = effectiveness

            overall = self._calculate_overall_impact(score_diff, effectiveness)
            impact_analysis["overall_impact"][sid] = overall

            impact_analysis["divergence_summary"][sid] = {
                "reality_distance": outcome.get("reality_distance", 0.0),
                "divergence_count": len(outcome.get("divergence_points", [])),
            }

        return impact_analysis

    def _calculate_overall_impact(
        self, score_diff: Dict[str, int], effectiveness: Dict[str, float]
    ) -> float:
        """Weighted combination of score difference and tactical effectiveness."""
        score_impact = abs(score_diff.get("team1", 0) - score_diff.get("team2", 0))
        eff_values = list(effectiveness.values()) if effectiveness else [0.0]
        effectiveness_impact = float(np.mean(eff_values))

        overall = score_impact * 0.6 + effectiveness_impact * 0.4
        return float(np.clip(overall, 0.0, 1.0))

    # ------------------------------------------------------------------
    # Causal factor identification (with repeated simulation)
    # ------------------------------------------------------------------

    def _identify_causal_factors(
        self,
        match_data: Dict[str, Any],
        critical_moments: List[CriticalMomentAnalysis],
        counterfactual_outcomes: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """
        Identify causal factors by running the simulation with and without
        each change multiple times and measuring the difference.
        """
        causal_factors: List[Dict[str, Any]] = []
        original_outcome = self._extract_match_outcome(match_data)

        for moment in critical_moments:
            if moment.learning_value < 0.15:
                continue

            # Find the counterfactual outcomes associated with this moment
            relevant = [
                o for o in counterfactual_outcomes if moment.moment_id in o["scenario_id"]
            ]
            if not relevant:
                continue

            # Run repeated simulations to estimate causal effect robustly
            causal_strength, effect_consistency = self._estimate_causal_effect(
                moment, match_data, original_outcome
            )

            factor: Dict[str, Any] = {
                "moment_id": moment.moment_id,
                "minute": moment.minute,
                "type": moment.moment_type.value,
                "original_action": moment.original_action,
                "optimal_action": moment.optimal_action,
                "impact_score": moment.learning_value,
                "causal_strength": causal_strength,
                "effect_consistency": effect_consistency,
                "relevant_scenario_count": len(relevant),
            }
            causal_factors.append(factor)

        return sorted(causal_factors, key=lambda x: x["causal_strength"], reverse=True)

    def _estimate_causal_effect(
        self,
        moment: CriticalMomentAnalysis,
        match_data: Dict[str, Any],
        original_outcome: Dict[str, Any],
    ) -> Tuple[float, float]:
        """
        Estimate the causal strength and consistency of a moment's optimal
        alternative by running the simulation CAUSAL_SIMULATION_RUNS times
        both with and without the change.
        """
        if not moment.optimal_action:
            return 0.0, 0.0

        # Build a scenario for the optimal alternative
        scenario = TacticalScenario(
            scenario_id=f"causal_{moment.moment_id}",
            name=f"Causal test: {moment.moment_type.value}",
            description=f"Causal test at minute {moment.minute}",
            modifications=[moment.optimal_action],
            context={"original_action": moment.original_action},
            confidence_level=max(moment.impact_scores.values()) if moment.impact_scores else 0.0,
        )

        # Baseline scenario (no change -- re-simulate to get stochastic baseline)
        baseline_scenario = TacticalScenario(
            scenario_id=f"baseline_{moment.moment_id}",
            name="Baseline",
            description="Re-simulation with original tactics",
            modifications=[moment.original_action],
            context={},
            confidence_level=0.5,
        )

        treatment_diffs: List[float] = []
        baseline_diffs: List[float] = []

        orig_gd = original_outcome["final_score"].get("team1", 0) - original_outcome[
            "final_score"
        ].get("team2", 0)

        for _ in range(CAUSAL_SIMULATION_RUNS):
            # Treatment run
            try:
                t_result = self.simulator.simulate_tactical_scenario(
                    scenario, match_data, simulation_depth="quick"
                )
                t_gd = t_result.match_outcome.get("team1", 0) - t_result.match_outcome.get(
                    "team2", 0
                )
                treatment_diffs.append(t_gd - orig_gd)
            except Exception:
                treatment_diffs.append(0.0)

            # Baseline run
            try:
                b_result = self.simulator.simulate_tactical_scenario(
                    baseline_scenario, match_data, simulation_depth="quick"
                )
                b_gd = b_result.match_outcome.get("team1", 0) - b_result.match_outcome.get(
                    "team2", 0
                )
                baseline_diffs.append(b_gd - orig_gd)
            except Exception:
                baseline_diffs.append(0.0)

        # Causal effect = average treatment difference minus average baseline difference
        avg_treatment = float(np.mean(treatment_diffs))
        avg_baseline = float(np.mean(baseline_diffs))
        causal_effect = avg_treatment - avg_baseline

        # Consistency = 1 - (std of treatment diffs normalised)
        std_treatment = float(np.std(treatment_diffs)) if len(treatment_diffs) > 1 else 1.0
        consistency = float(np.clip(1.0 - std_treatment, 0.0, 1.0))

        # Normalise causal strength to [0, 1]
        causal_strength = float(np.clip(abs(causal_effect) / 3.0, 0.0, 1.0))

        return causal_strength, consistency

    # ------------------------------------------------------------------
    # Learning insights
    # ------------------------------------------------------------------

    def _generate_learning_insights(
        self,
        impact_analysis: Dict[str, Any],
        causal_factors: List[Dict[str, Any]],
        match_data: Dict[str, Any],
    ) -> List[str]:
        """Generate actionable, specific learning insights."""
        insights: List[str] = []

        # --- Formation insights ---
        formation_factors = [f for f in causal_factors if f["type"] == "formation_change"]
        for ff in formation_factors:
            opt = ff.get("optimal_action", {})
            orig = ff.get("original_action", {})
            if opt and orig:
                orig_f = orig.get("formation", "unknown")
                opt_f = opt.get("formation", "unknown")
                cs = ff["causal_strength"]
                insights.append(
                    f"Formation {opt_f} consistently outperforms {orig_f} in this "
                    f"matchup context (causal strength {cs:.0%})."
                )

        # --- Substitution timing insights ---
        sub_factors = [f for f in causal_factors if f["type"] == "substitution"]
        early_subs = [f for f in sub_factors if f["minute"] < 60]
        late_subs = [f for f in sub_factors if f["minute"] >= 75]
        if early_subs and late_subs:
            early_avg = float(np.mean([f["causal_strength"] for f in early_subs]))
            late_avg = float(np.mean([f["causal_strength"] for f in late_subs]))
            if early_avg > late_avg and late_avg > 0:
                pct_higher = ((early_avg - late_avg) / late_avg) * 100
                insights.append(
                    f"Substitutions before minute 60 show {pct_higher:.0f}% higher "
                    f"causal impact than those after minute 75."
                )

        # --- Tactical adjustment insights ---
        tact_factors = [f for f in causal_factors if f["type"] == "tactical_adjustment"]
        for tf in tact_factors:
            opt = tf.get("optimal_action", {})
            adj = opt.get("adjustment", "")
            if adj == "high_press":
                score = self._extract_match_context(match_data, tf["minute"]).get(
                    "score", {}
                )
                diff = score.get("team1", 0) - score.get("team2", 0)
                if diff > 0:
                    cs = tf["causal_strength"]
                    insights.append(
                        f"High-pressing adjustments when leading by 1+ goals "
                        f"reduce opponent goal probability (causal strength {cs:.0%})."
                    )

        # --- Highest-impact scenario insight ---
        overall = impact_analysis.get("overall_impact", {})
        if overall:
            best_sid = max(overall, key=lambda k: overall[k])
            best_val = overall[best_sid]
            if best_val > 0.3:
                insights.append(
                    f"Scenario '{best_sid}' showed the highest potential impact "
                    f"({best_val:.2f}), suggesting a significant missed opportunity."
                )

        # --- Consistency insight ---
        high_consistency = [
            f for f in causal_factors if f.get("effect_consistency", 0) > 0.7
        ]
        if high_consistency:
            insights.append(
                f"{len(high_consistency)} causal factor(s) showed high consistency "
                f"(>70%) across repeated simulations, indicating reliable improvement paths."
            )

        # Rank by actionability (formation/substitution insights first, then general)
        return insights

    # ------------------------------------------------------------------
    # Tactical recommendations
    # ------------------------------------------------------------------

    def _generate_tactical_recommendations(
        self,
        impact_analysis: Dict[str, Any],
        causal_factors: List[Dict[str, Any]],
        match_data: Dict[str, Any],
    ) -> List[str]:
        """
        Generate context-aware tactical recommendations ranked by confidence
        and expected impact, including risk assessment.
        """
        recommendations: List[Dict[str, Any]] = []

        opponent_profile = match_data.get("opponent_profile", {})
        team_dna_info = match_data.get("team_dna", {})

        for factor in causal_factors:
            if factor["causal_strength"] < 0.10:
                continue

            opt = factor.get("optimal_action")
            if not opt:
                continue

            rec_text = self._build_recommendation_text(
                factor, opt, opponent_profile, team_dna_info
            )
            risk = self._assess_risk(factor, opt)

            recommendations.append({
                "text": rec_text,
                "confidence": factor.get("effect_consistency", 0.5),
                "expected_impact": factor["causal_strength"],
                "risk": risk,
                "composite": (
                    factor["causal_strength"] * 0.50
                    + factor.get("effect_consistency", 0.5) * 0.30
                    - risk * 0.20
                ),
            })

        # Sort by composite score
        recommendations.sort(key=lambda r: r["composite"], reverse=True)

        # General contextual recommendations
        if opponent_profile.get("weaknesses"):
            weaknesses = opponent_profile["weaknesses"]
            if isinstance(weaknesses, list) and weaknesses:
                recommendations.append({
                    "text": (
                        f"Exploit opponent weaknesses: {', '.join(weaknesses[:3])}. "
                        "Tailor formation and set-piece routines to target these areas."
                    ),
                    "confidence": 0.60,
                    "expected_impact": 0.40,
                    "risk": 0.20,
                    "composite": 0.40,
                })

        if team_dna_info.get("dominant_traits"):
            traits = team_dna_info["dominant_traits"]
            if isinstance(traits, list) and traits:
                recommendations.append({
                    "text": (
                        f"Lean into team DNA strengths: {', '.join(traits[:3])}. "
                        "These patterns have historically been most effective."
                    ),
                    "confidence": 0.65,
                    "expected_impact": 0.35,
                    "risk": 0.10,
                    "composite": 0.38,
                })

        # Re-sort after adding general recs
        recommendations.sort(key=lambda r: r["composite"], reverse=True)

        # Format to plain strings with risk annotation
        result: List[str] = []
        for rec in recommendations:
            risk_label = "LOW" if rec["risk"] < 0.3 else ("MEDIUM" if rec["risk"] < 0.6 else "HIGH")
            result.append(
                f"[Impact: {rec['expected_impact']:.0%} | Confidence: {rec['confidence']:.0%} "
                f"| Risk: {risk_label}] {rec['text']}"
            )

        return result

    def _build_recommendation_text(
        self,
        factor: Dict[str, Any],
        optimal_action: Dict[str, Any],
        opponent_profile: Dict[str, Any],
        team_dna: Dict[str, Any],
    ) -> str:
        """Build a human-readable recommendation string."""
        ftype = factor["type"]
        minute = factor["minute"]

        if ftype == "formation_change":
            formation = optimal_action.get("formation", "unknown")
            reasoning = optimal_action.get("reasoning", "")
            opp_weakness = ""
            if opponent_profile.get("weaknesses"):
                opp_weakness = f" This exploits opponent weakness in {opponent_profile['weaknesses'][0]}." if isinstance(opponent_profile["weaknesses"], list) and opponent_profile["weaknesses"] else ""
            return (
                f"Around minute {minute}, switch to {formation}. "
                f"{reasoning}.{opp_weakness}"
            )

        if ftype == "substitution":
            ptype = optimal_action.get("player_type", "player")
            return (
                f"Around minute {minute}, bring on a fresh {ptype}. "
                f"{optimal_action.get('reasoning', '')}."
            )

        if ftype == "set_piece":
            approach = optimal_action.get("approach", "direct")
            return (
                f"For set pieces around minute {minute}, use {approach} delivery. "
                f"{optimal_action.get('reasoning', '')}."
            )

        if ftype == "tactical_adjustment":
            adj = optimal_action.get("adjustment", "")
            return (
                f"Around minute {minute}, switch to {adj.replace('_', ' ')}. "
                f"{optimal_action.get('reasoning', '')}."
            )

        return (
            f"At minute {minute}, consider alternative approach: "
            f"{optimal_action.get('reasoning', 'see analysis details')}."
        )

    @staticmethod
    def _assess_risk(factor: Dict[str, Any], optimal_action: Dict[str, Any]) -> float:
        """
        Assess the risk of a recommendation (0=safe, 1=very risky).

        Aggressive formations and early radical changes are riskier.
        Defensive tweaks and late subs are safer.
        """
        risk = 0.30  # baseline

        ftype = factor["type"]

        if ftype == "formation_change":
            formation = optimal_action.get("formation", "4-4-2")
            profile = _get_formation_profile(formation)
            # Very attacking or very defensive formations are riskier
            if profile["attacking"] > 0.70:
                risk += 0.25
            if profile["defensive"] < 0.40:
                risk += 0.15
            if profile["defensive"] > 0.75:
                risk -= 0.10  # Defensive is safer

        elif ftype == "substitution":
            # Bringing on an attacker when leading is risky
            ptype = optimal_action.get("player_type", "midfielder")
            if ptype == "attacker":
                risk += 0.10
            elif ptype == "defender":
                risk -= 0.10

        elif ftype == "tactical_adjustment":
            adj = optimal_action.get("adjustment", "")
            if adj == "high_press":
                risk += 0.20  # High press is high risk
            elif adj == "low_block":
                risk -= 0.10

        # Earlier changes are riskier (more unknown)
        if factor["minute"] < 30:
            risk += 0.10
        elif factor["minute"] > 75:
            risk -= 0.05

        return float(np.clip(risk, 0.0, 1.0))

    # ------------------------------------------------------------------
    # Confidence calculation
    # ------------------------------------------------------------------

    def _calculate_analysis_confidence(
        self,
        critical_moments: List[CriticalMomentAnalysis],
        counterfactual_outcomes: List[Dict[str, Any]],
        match_data: Dict[str, Any],
    ) -> float:
        """
        Sophisticated confidence score based on:
        1. Amount of historical data (knowledge base size).
        2. Convergence of simulation runs.
        3. Similarity of this match to historical matches.
        4. Number of critical moments analysed.
        """
        confidence = 0.0

        # --- Component 1: Historical data volume (max 0.25) ---
        kb_total = sum(
            len(v) if isinstance(v, list) else sum(len(vv) for vv in v.values()) if isinstance(v, dict) else 0
            for v in self.tactical_knowledge_base.values()
        )
        data_factor = min(1.0, kb_total / 50.0)  # Saturates at 50 records
        confidence += data_factor * 0.25

        # --- Component 2: Simulation convergence (max 0.30) ---
        if counterfactual_outcomes:
            confidences = [o.get("confidence", 0.5) for o in counterfactual_outcomes]
            avg_conf = float(np.mean(confidences))
            std_conf = float(np.std(confidences)) if len(confidences) > 1 else 0.5
            convergence = avg_conf * (1.0 - std_conf)
            confidence += float(np.clip(convergence, 0.0, 1.0)) * 0.30

        # --- Component 3: Match similarity to knowledge base (max 0.20) ---
        similarity = self._match_similarity_to_kb(match_data)
        confidence += similarity * 0.20

        # --- Component 4: Critical moment coverage (max 0.25) ---
        moment_types_found = set(m.moment_type for m in critical_moments)
        coverage = len(moment_types_found) / max(1, len(CriticalMoment))
        moment_count_factor = min(1.0, len(critical_moments) / 5.0)
        confidence += (coverage * 0.5 + moment_count_factor * 0.5) * 0.25

        return float(np.clip(confidence, 0.0, 1.0))

    def _match_similarity_to_kb(self, match_data: Dict[str, Any]) -> float:
        """
        Estimate how similar the current match is to the matches stored in
        the knowledge base (by formation overlap and moment-type overlap).
        """
        # Check formations used in this match
        match_formations: Set[str] = set()
        for result in match_data.get("results", []):
            for event in result.get("events", []):
                if event.get("type") == "formation_change":
                    match_formations.add(event.get("formation", ""))
        if not match_formations:
            match_formations.add(match_data.get("formations", {}).get("team1", "4-4-2"))

        known_formations = set(
            self.tactical_knowledge_base.get("formation_effectiveness", {}).keys()
        )
        if not known_formations:
            return 0.3  # No data yet, moderate default

        overlap = len(match_formations & known_formations)
        return float(np.clip(overlap / max(1, len(match_formations)), 0.0, 1.0))

    # ------------------------------------------------------------------
    # Aggregation
    # ------------------------------------------------------------------

    def _aggregate_counterfactual_outcomes(
        self, counterfactual_outcomes: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Aggregate all counterfactual outcomes into a summary."""
        if not counterfactual_outcomes:
            return {}

        avg_score = {"team1": 0.0, "team2": 0.0}
        avg_confidence = 0.0
        total_divergence = 0.0

        for outcome in counterfactual_outcomes:
            score = outcome["outcome"]
            avg_score["team1"] += score.get("team1", 0)
            avg_score["team2"] += score.get("team2", 0)
            avg_confidence += outcome.get("confidence", 0.5)
            total_divergence += outcome.get("reality_distance", 0.0)

        n = len(counterfactual_outcomes)
        avg_score["team1"] = round(avg_score["team1"] / n, 2)
        avg_score["team2"] = round(avg_score["team2"] / n, 2)
        avg_confidence /= n
        avg_divergence = total_divergence / n

        best = max(counterfactual_outcomes, key=lambda x: x.get("confidence", 0))

        return {
            "average_score": avg_score,
            "average_confidence": round(avg_confidence, 4),
            "average_reality_distance": round(avg_divergence, 4),
            "scenario_count": n,
            "best_scenario": best["scenario_id"],
        }

    # ------------------------------------------------------------------
    # Knowledge base update
    # ------------------------------------------------------------------

    def _update_knowledge_base(
        self,
        result: CounterfactualResult,
        critical_moments: List[CriticalMomentAnalysis],
        match_data: Dict[str, Any],
    ):
        """
        Update the tactical knowledge base with patterns from this analysis.

        Tracks:
        - Formation effectiveness per opponent type.
        - Substitution patterns per minute bucket and score state.
        - Decision-tree entries mapping situations to optimal actions.
        - Critical moment patterns.
        - Success and failure patterns.
        """
        opponent_type = match_data.get("opponent_profile", {}).get("type", "unknown")
        original_outcome = result.original_outcome

        # --- Formation effectiveness ---
        for factor in result.causal_factors:
            if factor["type"] == "formation_change":
                formation = factor["original_action"].get("formation", "unknown")
                opt_formation = (factor.get("optimal_action") or {}).get("formation", "")
                record = {
                    "opponent_type": opponent_type,
                    "impact_score": factor["impact_score"],
                    "causal_strength": factor["causal_strength"],
                    "consistency": factor.get("effect_consistency", 0.0),
                    "minute": factor["minute"],
                }
                self.tactical_knowledge_base["formation_effectiveness"][formation].append(record)
                if opt_formation:
                    self.tactical_knowledge_base["formation_effectiveness"][opt_formation].append({
                        **record,
                        "role": "optimal_alternative",
                    })

        # --- Substitution patterns ---
        for factor in result.causal_factors:
            if factor["type"] == "substitution":
                minute = factor["minute"]
                minute_bucket = "early" if minute < 60 else ("mid" if minute < 75 else "late")
                score = self._extract_match_context(match_data, minute).get("score", {})
                diff = score.get("team1", 0) - score.get("team2", 0)
                state = "losing" if diff < 0 else ("winning" if diff > 0 else "drawing")
                key = (minute_bucket, state)
                self.tactical_knowledge_base["substitution_patterns"][key].append({
                    "player_type": (factor.get("optimal_action") or {}).get("player_type", "unknown"),
                    "outcome_diff": factor["causal_strength"],
                    "consistency": factor.get("effect_consistency", 0.0),
                })

        # --- Tactical adaptations ---
        for factor in result.causal_factors:
            if factor["type"] == "tactical_adjustment":
                adj = (factor.get("optimal_action") or {}).get("adjustment", "unknown")
                self.tactical_knowledge_base["tactical_adaptations"][adj].append({
                    "opponent_type": opponent_type,
                    "minute": factor["minute"],
                    "causal_strength": factor["causal_strength"],
                })

        # --- Critical moment patterns ---
        for moment in critical_moments:
            pattern_key = moment.moment_type.value
            self.tactical_knowledge_base["critical_moment_patterns"][pattern_key].append({
                "minute": moment.minute,
                "learning_value": moment.learning_value,
                "optimal_action": moment.optimal_action,
                "impact_scores": moment.impact_scores,
            })

        # --- Decision tree entries ---
        for factor in result.causal_factors:
            if factor["causal_strength"] > 0.3 and factor.get("effect_consistency", 0) > 0.5:
                score = self._extract_match_context(match_data, factor["minute"]).get("score", {})
                diff = score.get("team1", 0) - score.get("team2", 0)
                state = "losing" if diff < 0 else ("winning" if diff > 0 else "drawing")
                minute_bucket = (
                    "early" if factor["minute"] < 30
                    else ("mid" if factor["minute"] < 60 else "late")
                )
                situation_key = f"{factor['type']}|{state}|{minute_bucket}|{opponent_type}"
                self.tactical_knowledge_base["decision_tree"][situation_key].append({
                    "optimal_action": factor.get("optimal_action"),
                    "causal_strength": factor["causal_strength"],
                    "consistency": factor.get("effect_consistency", 0.0),
                })

        # --- Success / failure patterns ---
        orig_gd = original_outcome["final_score"].get("team1", 0) - original_outcome[
            "final_score"
        ].get("team2", 0)
        cf_outcome = result.counterfactual_outcome
        cf_avg_score = cf_outcome.get("average_score", {})
        cf_gd = cf_avg_score.get("team1", 0) - cf_avg_score.get("team2", 0)

        if cf_gd > orig_gd:
            self.tactical_knowledge_base["success_factors"]["general"].append({
                "analysis_id": result.analysis_id,
                "improvement": cf_gd - orig_gd,
                "top_factor": result.causal_factors[0] if result.causal_factors else None,
            })
        elif cf_gd < orig_gd:
            self.tactical_knowledge_base["failure_patterns"]["general"].append({
                "analysis_id": result.analysis_id,
                "degradation": orig_gd - cf_gd,
                "top_factor": result.causal_factors[0] if result.causal_factors else None,
            })

    # ------------------------------------------------------------------
    # Knowledge base query helpers
    # ------------------------------------------------------------------

    def get_knowledge_base_summary(self) -> Dict[str, Any]:
        """Get summary of tactical knowledge base."""
        summary: Dict[str, Any] = {}

        for category, data in self.tactical_knowledge_base.items():
            if isinstance(data, dict):
                summary[category] = {
                    "patterns_count": len(data),
                    "total_insights": sum(
                        len(patterns) if isinstance(patterns, list) else 0
                        for patterns in data.values()
                    ),
                }
            elif isinstance(data, list):
                summary[category] = len(data)
            else:
                summary[category] = 0

        return summary

    def get_best_action_for_situation(
        self, situation_type: str, score_state: str, minute_bucket: str, opponent_type: str = "unknown"
    ) -> Optional[Dict[str, Any]]:
        """
        Query the decision tree for the historically optimal action given a
        situation.  Returns the action with the highest average causal strength
        and consistency, or None if no data is available.
        """
        key = f"{situation_type}|{score_state}|{minute_bucket}|{opponent_type}"
        records = self.tactical_knowledge_base.get("decision_tree", {}).get(key, [])
        if not records:
            # Try with unknown opponent
            key_fallback = f"{situation_type}|{score_state}|{minute_bucket}|unknown"
            records = self.tactical_knowledge_base.get("decision_tree", {}).get(key_fallback, [])

        if not records:
            return None

        # Pick the action with highest composite of causal_strength and consistency
        best = max(
            records,
            key=lambda r: r.get("causal_strength", 0) * 0.6 + r.get("consistency", 0) * 0.4,
        )
        return best.get("optimal_action")

    # ------------------------------------------------------------------
    # Export
    # ------------------------------------------------------------------

    def export_analysis_data(self, analysis_id: str, format: str = "json") -> str:
        """Export analysis data in specified format."""
        if analysis_id not in self.analysis_cache:
            raise ValueError("Analysis not found")

        result = self.analysis_cache[analysis_id]

        if format == "json":
            return json.dumps(result.__dict__, default=str, indent=2)
        else:
            raise ValueError("Unsupported format")


# Global instance
what_if_engine = WhatIfEngine()
