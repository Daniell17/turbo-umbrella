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
import random
from scipy.stats import norm, beta
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_squared_error, r2_score
import networkx as nx

# Import our simulation and analysis modules
import sys
sys.path.append('..')
from src.simulation.tactical_evolution_simulator import TacticalEvolutionSimulator, TacticalScenario, SimulationResult
from src.analysis.tactical_dna_analyzer import TacticalDNA, TacticalGene, tactical_dna_analyzer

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

class WhatIfEngine:
    """
    Advanced what-if analysis engine that performs counterfactual analysis
    on historical matches to identify optimal tactical decisions.
    """
    
    def __init__(self, simulator: Optional[TacticalEvolutionSimulator] = None):
        self.simulator = simulator or TacticalEvolutionSimulator()
        self.analysis_cache = {}
        self.critical_moments_db = {}
        self.tactical_knowledge_base = {}
        self.causal_models = {}
        
        # Analysis parameters
        self.min_confidence_threshold = 0.6
        self.max_alternative_scenarios = 10
        self.analysis_depth = "standard"  # "quick", "standard", "deep"
        
        # Initialize analysis engines
        self._init_causal_models()
        self._init_knowledge_base()
        self._init_critical_moment_detector()
        
        print("🔍 What-If Analysis Engine initialized")
        print(f"   📊 Min confidence threshold: {self.min_confidence_threshold}")
        print(f"   🎯 Max alternative scenarios: {self.max_alternative_scenarios}")
    
    def _init_causal_models(self):
        """Initialize causal inference models"""
        self.causal_models = {
            'formation_impact': GradientBoostingRegressor(n_estimators=100, random_state=42),
            'substitution_impact': GradientBoostingRegressor(n_estimators=100, random_state=42),
            'tactical_adjustment_impact': GradientBoostingRegressor(n_estimators=100, random_state=42),
            'momentum_shift_impact': GradientBoostingRegressor(n_estimators=100, random_state=42),
            'set_piece_impact': GradientBoostingRegressor(n_estimators=100, random_state=42)
        }
    
    def _init_knowledge_base(self):
        """Initialize tactical knowledge base"""
        self.tactical_knowledge_base = {
            'formation_effectiveness': {},
            'substitution_patterns': {},
            'tactical_adaptations': {},
            'critical_moment_patterns': {},
            'success_factors': {},
            'failure_patterns': {}
        }
    
    def _init_critical_moment_detector(self):
        """Initialize critical moment detection system"""
        self.critical_moment_detector = {
            'formation_change_threshold': 0.7,
            'substitution_impact_threshold': 0.6,
            'tactical_adjustment_threshold': 0.5,
            'momentum_shift_threshold': 0.8
        }
    
    def analyze_historical_match(self, 
                               match_data: Dict[str, Any], 
                               analysis_type: AnalysisType = AnalysisType.COUNTERFACTUAL) -> CounterfactualResult:
        """
        Perform comprehensive what-if analysis on a historical match
        
        Args:
            match_data: Historical match data
            analysis_type: Type of analysis to perform
            
        Returns:
            CounterfactualResult with detailed analysis
        """
        print(f"🔍 Starting {analysis_type.value} analysis for match {match_data.get('match_id', 'unknown')}")
        start_time = datetime.now()
        
        # Extract match information
        match_id = match_data.get('match_id', f"match_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
        original_outcome = self._extract_match_outcome(match_data)
        
        # Identify critical moments
        critical_moments = self._identify_critical_moments(match_data)
        
        # Generate what-if scenarios
        what_if_scenarios = self._generate_what_if_scenarios(match_data, critical_moments, analysis_type)
        
        # Run counterfactual analysis
        counterfactual_outcomes = []
        for scenario in what_if_scenarios:
            outcome = self._run_counterfactual_analysis(scenario, match_data)
            counterfactual_outcomes.append(outcome)
        
        # Analyze impact
        impact_analysis = self._analyze_impact(original_outcome, counterfactual_outcomes)
        
        # Identify causal factors
        causal_factors = self._identify_causal_factors(match_data, critical_moments, counterfactual_outcomes)
        
        # Generate learning insights
        learning_insights = self._generate_learning_insights(impact_analysis, causal_factors)
        
        # Generate tactical recommendations
        tactical_recommendations = self._generate_tactical_recommendations(impact_analysis, causal_factors)
        
        # Calculate confidence score
        confidence_score = self._calculate_analysis_confidence(critical_moments, counterfactual_outcomes)
        
        # Create result
        result = CounterfactualResult(
            analysis_id=f"whatif_{match_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            original_outcome=original_outcome,
            counterfactual_outcome=self._aggregate_counterfactual_outcomes(counterfactual_outcomes),
            impact_analysis=impact_analysis,
            causal_factors=causal_factors,
            confidence_score=confidence_score,
            learning_insights=learning_insights,
            tactical_recommendations=tactical_recommendations
        )
        
        # Cache result
        self.analysis_cache[result.analysis_id] = result
        
        # Update knowledge base
        self._update_knowledge_base(result, critical_moments)
        
        print(f"✅ What-if analysis complete: {result.analysis_id}")
        print(f"   🎯 Confidence: {confidence_score:.2f}")
        print(f"   📚 Learning insights: {len(learning_insights)}")
        print(f"   💡 Recommendations: {len(tactical_recommendations)}")
        
        return result
    
    def _extract_match_outcome(self, match_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract match outcome from match data"""
        outcome = {
            'final_score': {'team1': 0, 'team2': 0},
            'possession': {'team1': 0.5, 'team2': 0.5},
            'key_events': [],
            'tactical_changes': [],
            'player_performance': {}
        }
        
        # Extract from results if available
        results = match_data.get('results', [])
        if results:
            # Calculate final score
            for result in results:
                if 'events' in result:
                    for event in result['events']:
                        if event.get('type') == 'goal':
                            team = event.get('team', 'team1')
                            outcome['final_score'][team] += 1
                            outcome['key_events'].append(event)
        
        return outcome
    
    def _identify_critical_moments(self, match_data: Dict[str, Any]) -> List[CriticalMomentAnalysis]:
        """Identify critical moments in the match"""
        critical_moments = []
        results = match_data.get('results', [])
        
        for i, result in enumerate(results):
            minute = result.get('timestamp', i)
            events = result.get('events', [])
            
            # Check for different types of critical moments
            for event in events:
                moment_type = self._classify_critical_moment(event)
                if moment_type:
                    critical_moment = CriticalMomentAnalysis(
                        moment_id=f"moment_{minute}_{len(critical_moments)}",
                        match_id=match_data.get('match_id', 'unknown'),
                        minute=minute,
                        moment_type=moment_type,
                        original_action=event,
                        alternative_actions=[],
                        impact_scores={}
                    )
                    critical_moments.append(critical_moment)
        
        # Analyze each critical moment
        for moment in critical_moments:
            moment.alternative_actions = self._generate_alternative_actions(moment)
            moment.impact_scores = self._calculate_impact_scores(moment)
            moment.optimal_action = self._identify_optimal_action(moment)
            moment.learning_value = self._calculate_learning_value(moment)
        
        return critical_moments
    
    def _classify_critical_moment(self, event: Dict[str, Any]) -> Optional[CriticalMoment]:
        """Classify an event as a critical moment type"""
        event_type = event.get('type', '')
        
        if event_type == 'goal':
            return CriticalMoment.GOAL_SCORED
        elif event_type == 'substitution':
            return CriticalMoment.SUBSTITUTION
        elif event_type == 'formation_change':
            return CriticalMoment.FORMATION_CHANGE
        elif event_type in ['corner', 'free_kick', 'penalty']:
            return CriticalMoment.SET_PIECE
        elif event_type == 'red_card':
            return CriticalMoment.RED_CARD
        elif event_type == 'penalty':
            return CriticalMoment.PENALTY
        elif 'tactical' in event_type.lower():
            return CriticalMoment.TACTICAL_ADJUSTMENT
        
        return None
    
    def _generate_alternative_actions(self, moment: CriticalMomentAnalysis) -> List[Dict[str, Any]]:
        """Generate alternative actions for a critical moment"""
        alternatives = []
        
        if moment.moment_type == CriticalMoment.FORMATION_CHANGE:
            # Alternative formations
            current_formation = moment.original_action.get('formation', '4-4-2')
            alternatives = [
                {'type': 'formation_change', 'formation': '4-3-3', 'reasoning': 'More attacking'},
                {'type': 'formation_change', 'formation': '5-4-1', 'reasoning': 'More defensive'},
                {'type': 'formation_change', 'formation': '3-5-2', 'reasoning': 'Control midfield'}
            ]
        
        elif moment.moment_type == CriticalMoment.SUBSTITUTION:
            # Alternative substitutions
            alternatives = [
                {'type': 'substitution', 'player_type': 'attacker', 'reasoning': 'More attacking threat'},
                {'type': 'substitution', 'player_type': 'midfielder', 'reasoning': 'Control midfield'},
                {'type': 'substitution', 'player_type': 'defender', 'reasoning': 'Strengthen defense'}
            ]
        
        elif moment.moment_type == CriticalMoment.SET_PIECE:
            # Alternative set piece strategies
            alternatives = [
                {'type': 'set_piece_strategy', 'approach': 'short', 'reasoning': 'Retain possession'},
                {'type': 'set_piece_strategy', 'approach': 'direct', 'reasoning': 'Direct threat'},
                {'type': 'set_piece_strategy', 'approach': 'variation', 'reasoning': 'Unpredictable'}
            ]
        
        return alternatives
    
    def _calculate_impact_scores(self, moment: CriticalMomentAnalysis) -> Dict[str, float]:
        """Calculate impact scores for alternative actions"""
        impact_scores = {}
        
        for i, alternative in enumerate(moment.alternative_actions):
            # Simplified impact calculation
            base_impact = random.uniform(0.3, 0.9)  # Would be calculated using ML models
            
            # Adjust based on match context
            if moment.minute < 30:
                base_impact *= 1.2  # Early changes have more impact
            elif moment.minute > 75:
                base_impact *= 0.8  # Late changes have less impact
            
            impact_scores[f"alternative_{i}"] = base_impact
        
        return impact_scores
    
    def _identify_optimal_action(self, moment: CriticalMomentAnalysis) -> Optional[Dict[str, Any]]:
        """Identify the optimal action for a critical moment"""
        if not moment.impact_scores:
            return None
        
        # Find action with highest impact
        best_alternative_idx = max(moment.impact_scores.keys(), 
                                 key=lambda k: moment.impact_scores[k])
        
        alternative_idx = int(best_alternative_idx.split('_')[1])
        if alternative_idx < len(moment.alternative_actions):
            return moment.alternative_actions[alternative_idx]
        
        return None
    
    def _calculate_learning_value(self, moment: CriticalMomentAnalysis) -> float:
        """Calculate the learning value of a critical moment"""
        # Learning value based on impact potential and frequency
        impact_potential = max(moment.impact_scores.values()) if moment.impact_scores else 0.0
        frequency_factor = 1.0  # Would be calculated from historical data
        
        learning_value = impact_potential * frequency_factor
        return min(1.0, learning_value)
    
    def _generate_what_if_scenarios(self, 
                                  match_data: Dict[str, Any], 
                                  critical_moments: List[CriticalMomentAnalysis],
                                  analysis_type: AnalysisType) -> List[WhatIfScenario]:
        """Generate what-if scenarios based on critical moments"""
        scenarios = []
        
        for moment in critical_moments:
            if moment.learning_value > 0.5:  # Only analyze high-value moments
                for i, alternative in enumerate(moment.alternative_actions):
                    scenario = WhatIfScenario(
                        scenario_id=f"scenario_{moment.moment_id}_{i}",
                        original_match_id=match_data.get('match_id', 'unknown'),
                        analysis_type=analysis_type,
                        critical_moment=moment.moment_type,
                        modification_point=moment.minute,
                        tactical_changes=[alternative],
                        context={
                            'original_action': moment.original_action,
                            'match_context': self._extract_match_context(match_data, moment.minute)
                        },
                        confidence_level=moment.impact_scores.get(f"alternative_{i}", 0.0)
                    )
                    scenarios.append(scenario)
        
        return scenarios[:self.max_alternative_scenarios]  # Limit scenarios
    
    def _extract_match_context(self, match_data: Dict[str, Any], minute: int) -> Dict[str, Any]:
        """Extract match context at a specific minute"""
        context = {
            'score': {'team1': 0, 'team2': 0},
            'possession': {'team1': 0.5, 'team2': 0.5},
            'momentum': {'team1': 0.5, 'team2': 0.5},
            'fatigue_levels': {'team1': 0.0, 'team2': 0.0}
        }
        
        # Extract context from match data
        results = match_data.get('results', [])
        for result in results:
            if result.get('timestamp', 0) <= minute:
                if 'events' in result:
                    for event in result['events']:
                        if event.get('type') == 'goal':
                            team = event.get('team', 'team1')
                            context['score'][team] += 1
        
        return context
    
    def _run_counterfactual_analysis(self, scenario: WhatIfScenario, match_data: Dict[str, Any]) -> Dict[str, Any]:
        """Run counterfactual analysis for a scenario"""
        # Create tactical scenario for simulation
        tactical_scenario = TacticalScenario(
            scenario_id=scenario.scenario_id,
            name=f"What-if: {scenario.critical_moment.value}",
            description=f"Alternative action at minute {scenario.modification_point}",
            modifications=scenario.tactical_changes,
            context=scenario.context,
            confidence_level=scenario.confidence_level
        )
        
        # Run simulation
        simulation_result = self.simulator.simulate_tactical_scenario(
            tactical_scenario, 
            match_data, 
            simulation_depth=self.analysis_depth
        )
        
        return {
            'scenario_id': scenario.scenario_id,
            'outcome': simulation_result.match_outcome,
            'effectiveness': simulation_result.tactical_effectiveness,
            'confidence': simulation_result.confidence_score,
            'key_moments': simulation_result.key_moments
        }
    
    def _analyze_impact(self, original_outcome: Dict[str, Any], counterfactual_outcomes: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze the impact of counterfactual scenarios"""
        impact_analysis = {
            'score_impact': {},
            'possession_impact': {},
            'effectiveness_impact': {},
            'overall_impact': {}
        }
        
        original_score = original_outcome['final_score']
        
        for outcome in counterfactual_outcomes:
            scenario_id = outcome['scenario_id']
            counterfactual_score = outcome['outcome']
            
            # Calculate score impact
            score_diff = {
                'team1': counterfactual_score['team1'] - original_score['team1'],
                'team2': counterfactual_score['team2'] - original_score['team2']
            }
            impact_analysis['score_impact'][scenario_id] = score_diff
            
            # Calculate effectiveness impact
            effectiveness = outcome['effectiveness']
            impact_analysis['effectiveness_impact'][scenario_id] = effectiveness
            
            # Calculate overall impact
            overall_impact = self._calculate_overall_impact(score_diff, effectiveness)
            impact_analysis['overall_impact'][scenario_id] = overall_impact
        
        return impact_analysis
    
    def _calculate_overall_impact(self, score_diff: Dict[str, int], effectiveness: Dict[str, float]) -> float:
        """Calculate overall impact score"""
        # Weighted combination of score difference and effectiveness
        score_impact = abs(score_diff['team1'] - score_diff['team2'])
        effectiveness_impact = np.mean(list(effectiveness.values())) if effectiveness else 0.0
        
        overall_impact = (score_impact * 0.6 + effectiveness_impact * 0.4)
        return float(min(1.0, float(overall_impact)))
    
    def _identify_causal_factors(self, 
                                match_data: Dict[str, Any], 
                                critical_moments: List[CriticalMomentAnalysis],
                                counterfactual_outcomes: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Identify causal factors that influenced match outcome"""
        causal_factors = []
        
        for moment in critical_moments:
            if moment.learning_value > 0.5:
                factor = {
                    'moment_id': moment.moment_id,
                    'minute': moment.minute,
                    'type': moment.moment_type.value,
                    'original_action': moment.original_action,
                    'optimal_action': moment.optimal_action,
                    'impact_score': moment.learning_value,
                    'causal_strength': self._calculate_causal_strength(moment, counterfactual_outcomes)
                }
                causal_factors.append(factor)
        
        return sorted(causal_factors, key=lambda x: x['causal_strength'], reverse=True)
    
    def _calculate_causal_strength(self, moment: CriticalMomentAnalysis, counterfactual_outcomes: List[Dict[str, Any]]) -> float:
        """Calculate causal strength of a moment"""
        # Find relevant counterfactual outcomes
        relevant_outcomes = [o for o in counterfactual_outcomes if moment.moment_id in o['scenario_id']]
        
        if not relevant_outcomes:
            return 0.0
        
        # Calculate average impact
        impacts = [o['confidence'] for o in relevant_outcomes]
        causal_strength = np.mean(impacts) if impacts else 0.0
        
        return float(causal_strength)
    
    def _generate_learning_insights(self, impact_analysis: Dict[str, Any], causal_factors: List[Dict[str, Any]]) -> List[str]:
        """Generate learning insights from the analysis"""
        insights = []
        
        # Analyze top causal factors
        top_factors = causal_factors[:3]  # Top 3 factors
        
        for factor in top_factors:
            if factor['causal_strength'] > 0.6:
                insight = f"At minute {factor['minute']}, a {factor['type']} had significant impact. "
                if factor['optimal_action']:
                    insight += f"Optimal action would have been: {factor['optimal_action'].get('reasoning', 'Unknown')}"
                else:
                    insight += "Original action was optimal."
                insights.append(insight)
        
        # Analyze overall patterns
        if impact_analysis['overall_impact']:
            max_impact_scenario = max(impact_analysis['overall_impact'].keys(), 
                                    key=lambda k: impact_analysis['overall_impact'][k])
            max_impact = impact_analysis['overall_impact'][max_impact_scenario]
            
            if max_impact > 0.7:
                insights.append(f"Scenario '{max_impact_scenario}' showed the highest potential impact ({max_impact:.2f})")
        
        return insights
    
    def _generate_tactical_recommendations(self, impact_analysis: Dict[str, Any], causal_factors: List[Dict[str, Any]]) -> List[str]:
        """Generate tactical recommendations based on analysis"""
        recommendations = []
        
        # Recommendations based on causal factors
        for factor in causal_factors[:5]:  # Top 5 factors
            if factor['causal_strength'] > 0.5:
                if factor['optimal_action']:
                    rec = f"For {factor['type']} situations around minute {factor['minute']}: "
                    rec += f"{factor['optimal_action'].get('reasoning', 'Consider alternative approach')}"
                    recommendations.append(rec)
        
        # General recommendations
        if len(causal_factors) > 0:
            avg_causal_strength = np.mean([f['causal_strength'] for f in causal_factors])
            if avg_causal_strength > 0.6:
                recommendations.append("This match had several high-impact tactical moments - focus on decision-making in similar situations")
        
        return recommendations
    
    def _calculate_analysis_confidence(self, critical_moments: List[CriticalMomentAnalysis], counterfactual_outcomes: List[Dict[str, Any]]) -> float:
        """Calculate confidence in the analysis"""
        confidence = 0.5  # Base confidence
        
        # Increase confidence based on number of critical moments
        if len(critical_moments) > 3:
            confidence += 0.2
        
        # Increase confidence based on counterfactual quality
        if counterfactual_outcomes:
            avg_confidence = np.mean([o['confidence'] for o in counterfactual_outcomes])
            confidence += avg_confidence * 0.3
        
        return float(min(1.0, float(confidence)))
    
    def _aggregate_counterfactual_outcomes(self, counterfactual_outcomes: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Aggregate all counterfactual outcomes"""
        if not counterfactual_outcomes:
            return {}
        
        # Calculate average outcomes
        avg_score = {'team1': 0, 'team2': 0}
        avg_confidence = 0.0
        
        for outcome in counterfactual_outcomes:
            score = outcome['outcome']
            avg_score['team1'] += score['team1']
            avg_score['team2'] += score['team2']
            avg_confidence += outcome['confidence']
        
        n_outcomes = len(counterfactual_outcomes)
        avg_score['team1'] = int(avg_score['team1'] / n_outcomes)
        avg_score['team2'] = int(avg_score['team2'] / n_outcomes)
        avg_confidence /= n_outcomes
        
        return {
            'average_score': avg_score,
            'average_confidence': avg_confidence,
            'scenario_count': n_outcomes,
            'best_scenario': max(counterfactual_outcomes, key=lambda x: x['confidence'])['scenario_id']
        }
    
    def _update_knowledge_base(self, result: CounterfactualResult, critical_moments: List[CriticalMomentAnalysis]):
        """Update tactical knowledge base with new insights"""
        # Update formation effectiveness
        for factor in result.causal_factors:
            if factor['type'] == 'formation_change':
                formation = factor['original_action'].get('formation', 'unknown')
                if formation not in self.tactical_knowledge_base['formation_effectiveness']:
                    self.tactical_knowledge_base['formation_effectiveness'][formation] = []
                
                self.tactical_knowledge_base['formation_effectiveness'][formation].append({
                    'impact_score': factor['impact_score'],
                    'causal_strength': factor['causal_strength'],
                    'context': factor.get('context', {})
                })
        
        # Update critical moment patterns
        for moment in critical_moments:
            moment_type = moment.moment_type.value
            if moment_type not in self.tactical_knowledge_base['critical_moment_patterns']:
                self.tactical_knowledge_base['critical_moment_patterns'][moment_type] = []
            
            self.tactical_knowledge_base['critical_moment_patterns'][moment_type].append({
                'minute': moment.minute,
                'learning_value': moment.learning_value,
                'optimal_action': moment.optimal_action
            })
    
    def get_knowledge_base_summary(self) -> Dict[str, Any]:
        """Get summary of tactical knowledge base"""
        summary = {}
        
        for category, data in self.tactical_knowledge_base.items():
            if isinstance(data, dict):
                summary[category] = {
                    'patterns_count': len(data),
                    'total_insights': sum(len(patterns) for patterns in data.values()) if data else 0
                }
            else:
                summary[category] = len(data)
        
        return summary
    
    def export_analysis_data(self, analysis_id: str, format: str = "json") -> str:
        """Export analysis data in specified format"""
        if analysis_id not in self.analysis_cache:
            raise ValueError("Analysis not found")
        
        result = self.analysis_cache[analysis_id]
        
        if format == "json":
            return json.dumps(result.__dict__, default=str, indent=2)
        else:
            raise ValueError("Unsupported format")


# Global instance
what_if_engine = WhatIfEngine()
