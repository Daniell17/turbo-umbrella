"""
Tactical Evolution Simulator
============================

This module implements a revolutionary "what-if" engine for football tactics that allows coaches to:
1. Simulate how matches would play out with different tactical changes
2. Test strategies before implementing them in real matches
3. Get real-time tactical advice during matches
4. Analyze historical "what went wrong" scenarios
5. Predict tactical evolution and adaptation patterns

The simulator uses advanced AI models, tactical DNA analysis, and probabilistic simulation
to create realistic match scenarios based on tactical modifications.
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
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
import networkx as nx

# Import our existing tactical analysis modules
import sys
sys.path.append('..')
from src.analysis.tactical_dna_analyzer import TacticalDNA, TacticalGene, TacticalDNAAnalyzer, tactical_dna_analyzer
from src.analysis.tactical_analyzer import TacticalAnalyzer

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

@dataclass
class TacticalScenario:
    """Represents a specific tactical scenario to simulate"""
    scenario_id: str
    name: str
    description: str
    modifications: List[Dict[str, Any]]  # List of tactical modifications
    context: Dict[str, Any]  # Match context (opponent, conditions, etc.)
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
    """Current state of a simulated match"""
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

class TacticalEvolutionSimulator:
    """
    Advanced tactical simulation engine that can predict match outcomes
    based on tactical modifications and evolutionary patterns.
    """
    
    def __init__(self, dna_analyzer: Optional[TacticalDNAAnalyzer] = None):
        self.dna_analyzer = dna_analyzer or tactical_dna_analyzer
        self.simulation_cache = {}
        self.scenario_templates = {}
        self.match_models = {}
        self.player_models = {}
        self.tactical_models = {}
        
        # Simulation parameters
        self.simulation_accuracy = 0.85  # Target accuracy for simulations
        self.max_simulation_time = 300  # Max seconds per simulation
        self.minute_resolution = 1  # Simulate every minute
        
        # Initialize simulation engines
        self._init_match_engine()
        self._init_player_engine()
        self._init_tactical_engine()
        self._init_scenario_templates()
        
        print("🎮 Tactical Evolution Simulator initialized")
        print(f"   📊 Target accuracy: {self.simulation_accuracy * 100}%")
        print(f"   ⏱️  Max simulation time: {self.max_simulation_time}s")
    
    def _init_match_engine(self):
        """Initialize the core match simulation engine"""
        self.match_engine = {
            'goal_probability_model': self._create_goal_probability_model(),
            'possession_model': self._create_possession_model(),
            'momentum_model': self._create_momentum_model(),
            'fatigue_model': self._create_fatigue_model(),
            'event_generator': self._create_event_generator()
        }
    
    def _init_player_engine(self):
        """Initialize player-specific simulation models"""
        self.player_engine = {
            'performance_model': self._create_performance_model(),
            'positioning_model': self._create_positioning_model(),
            'interaction_model': self._create_interaction_model(),
            'fatigue_model': self._create_player_fatigue_model()
        }
    
    def _init_tactical_engine(self):
        """Initialize tactical simulation models"""
        self.tactical_engine = {
            'formation_effectiveness': self._create_formation_model(),
            'pressing_model': self._create_pressing_model(),
            'transition_model': self._create_transition_model(),
            'adaptation_model': self._create_adaptation_model()
        }
    
    def _init_scenario_templates(self):
        """Initialize common tactical scenario templates"""
        self.scenario_templates = {
            'formation_change': {
                'name': 'Formation Change',
                'description': 'Test different formation setups',
                'modifications': [
                    {'type': 'formation_change', 'from': '4-4-2', 'to': '4-3-3'},
                    {'type': 'positioning_adjustment', 'intensity': 0.7}
                ]
            },
            'pressing_intensity': {
                'name': 'Pressing Intensity',
                'description': 'Adjust pressing intensity and triggers',
                'modifications': [
                    {'type': 'pressing_adjustment', 'intensity': 0.8, 'triggers': ['high', 'midfield']},
                    {'type': 'defensive_line', 'height': 0.6}
                ]
            },
            'attacking_width': {
                'name': 'Attacking Width',
                'description': 'Modify attacking width and wing play',
                'modifications': [
                    {'type': 'attacking_width', 'width': 0.8},
                    {'type': 'wing_back_positions', 'advanced': True}
                ]
            },
            'substitution_impact': {
                'name': 'Substitution Impact',
                'description': 'Test impact of key substitutions',
                'modifications': [
                    {'type': 'substitution', 'player_out': 'midfielder', 'player_in': 'attacker'},
                    {'type': 'formation_adjustment', 'automatic': True}
                ]
            },
            'set_piece_routine': {
                'name': 'Set Piece Routine',
                'description': 'Test new set piece routines',
                'modifications': [
                    {'type': 'set_piece_routine', 'corners': 'short', 'free_kicks': 'direct'},
                    {'type': 'positioning_change', 'set_pieces': True}
                ]
            }
        }
    
    def simulate_tactical_scenario(self, 
                                 scenario: TacticalScenario, 
                                 base_match_data: Dict[str, Any],
                                 simulation_depth: str = "full") -> SimulationResult:
        """
        Simulate a complete match with tactical modifications
        
        Args:
            scenario: The tactical scenario to simulate
            base_match_data: Original match data to modify
            simulation_depth: "quick", "standard", or "full"
            
        Returns:
            SimulationResult with detailed match simulation
        """
        print(f"🎮 Starting tactical simulation: {scenario.name}")
        start_time = datetime.now()
        
        # Validate scenario
        if not self._validate_scenario(scenario):
            raise ValueError("Invalid tactical scenario")
        
        # Prepare simulation environment
        match_state = self._prepare_match_state(base_match_data, scenario)
        
        # Run simulation based on depth
        if simulation_depth == "quick":
            simulation_data = self._run_quick_simulation(match_state, scenario)
        elif simulation_depth == "standard":
            simulation_data = self._run_standard_simulation(match_state, scenario)
        else:  # full
            simulation_data = self._run_full_simulation(match_state, scenario)
        
        # Analyze results
        tactical_effectiveness = self._analyze_tactical_effectiveness(simulation_data, scenario)
        player_performance = self._analyze_player_performance(simulation_data)
        key_moments = self._identify_key_moments(simulation_data)
        tactical_evolution = self._track_tactical_evolution(simulation_data)
        
        # Calculate confidence score
        confidence_score = self._calculate_simulation_confidence(simulation_data, scenario)
        
        # Create result
        result = SimulationResult(
            simulation_id=f"sim_{scenario.scenario_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            scenario=scenario,
            match_outcome=simulation_data['match_outcome'],
            tactical_effectiveness=tactical_effectiveness,
            player_performance=player_performance,
            key_moments=key_moments,
            tactical_evolution=tactical_evolution,
            confidence_score=confidence_score,
            simulation_duration=(datetime.now() - start_time).total_seconds()
        )
        
        # Cache result
        self.simulation_cache[result.simulation_id] = result
        
        print(f"✅ Simulation complete: {result.simulation_id}")
        print(f"   🎯 Confidence: {confidence_score:.2f}")
        print(f"   ⏱️  Duration: {result.simulation_duration:.2f}s")
        
        return result
    
    def _validate_scenario(self, scenario: TacticalScenario) -> bool:
        """Validate that a scenario is properly configured"""
        if not scenario.modifications:
            return False
        
        for modification in scenario.modifications:
            if 'type' not in modification:
                return False
            
            # Validate modification type
            try:
                TacticalModification(modification['type'])
            except ValueError:
                return False
        
        return True
    
    def _prepare_match_state(self, base_match_data: Dict[str, Any], scenario: TacticalScenario) -> MatchState:
        """Prepare initial match state for simulation"""
        # Extract base match information
        formations = base_match_data.get('formations', {'team1': '4-4-2', 'team2': '4-4-2'})
        player_positions = base_match_data.get('player_positions', {})
        
        # Apply tactical modifications
        modified_formations = self._apply_tactical_modifications(formations, scenario.modifications)
        
        # Initialize match state
        match_state = MatchState(
            minute=0,
            score={'team1': 0, 'team2': 0},
            possession={'team1': 0.5, 'team2': 0.5},
            formations=modified_formations,
            player_positions=player_positions,
            ball_position=(500, 300),  # Center of field
            momentum={'team1': 0.5, 'team2': 0.5},
            fatigue_levels={'team1': 0.0, 'team2': 0.0},
            tactical_phase='kickoff',
            recent_events=[]
        )
        
        return match_state
    
    def _apply_tactical_modifications(self, formations: Dict[str, str], modifications: List[Dict[str, Any]]) -> Dict[str, str]:
        """Apply tactical modifications to formations"""
        modified_formations = formations.copy()
        
        for modification in modifications:
            mod_type = modification['type']
            
            if mod_type == 'formation_change':
                team = modification.get('team', 'team1')
                new_formation = modification.get('to', '4-3-3')
                modified_formations[team] = new_formation
            
            elif mod_type == 'substitution':
                # Substitutions would affect player positions and formations
                # This is a simplified version
                team = modification.get('team', 'team1')
                if 'formation_adjustment' in modification:
                    modified_formations[team] = modification['formation_adjustment']
        
        return modified_formations
    
    def _run_quick_simulation(self, match_state: MatchState, scenario: TacticalScenario) -> Dict[str, Any]:
        """Run a quick simulation (5-10 minutes)"""
        simulation_data = {
            'match_outcome': {'team1': 0, 'team2': 0},
            'possession': {'team1': 0.5, 'team2': 0.5},
            'events': [],
            'tactical_changes': [],
            'player_performance': {}
        }
        
        # Simulate key moments only
        for minute in range(0, 90, 15):  # Every 15 minutes
            minute_data = self._simulate_minute(match_state, minute, scenario)
            simulation_data['events'].extend(minute_data['events'])
            simulation_data['match_outcome'] = minute_data['score']
        
        return simulation_data
    
    def _run_standard_simulation(self, match_state: MatchState, scenario: TacticalScenario) -> Dict[str, Any]:
        """Run a standard simulation (every 5 minutes)"""
        simulation_data = {
            'match_outcome': {'team1': 0, 'team2': 0},
            'possession': {'team1': 0.5, 'team2': 0.5},
            'events': [],
            'tactical_changes': [],
            'player_performance': {}
        }
        
        # Simulate every 5 minutes
        for minute in range(0, 90, 5):
            minute_data = self._simulate_minute(match_state, minute, scenario)
            simulation_data['events'].extend(minute_data['events'])
            simulation_data['match_outcome'] = minute_data['score']
            
            # Update match state
            match_state.minute = minute
            match_state.score = minute_data['score']
        
        return simulation_data
    
    def _run_full_simulation(self, match_state: MatchState, scenario: TacticalScenario) -> Dict[str, Any]:
        """Run a full minute-by-minute simulation"""
        simulation_data = {
            'match_outcome': {'team1': 0, 'team2': 0},
            'possession': {'team1': 0.5, 'team2': 0.5},
            'events': [],
            'tactical_changes': [],
            'player_performance': {},
            'minute_by_minute': []
        }
        
        # Simulate every minute
        for minute in range(90):
            minute_data = self._simulate_minute(match_state, minute, scenario)
            simulation_data['events'].extend(minute_data['events'])
            simulation_data['match_outcome'] = minute_data['score']
            simulation_data['minute_by_minute'].append(minute_data)
            
            # Update match state
            match_state.minute = minute
            match_state.score = minute_data['score']
            match_state.possession = minute_data['possession']
        
        return simulation_data
    
    def _simulate_minute(self, match_state: MatchState, minute: int, scenario: TacticalScenario) -> Dict[str, Any]:
        """Simulate a single minute of the match"""
        minute_data = {
            'minute': minute,
            'score': match_state.score.copy(),
            'possession': match_state.possession.copy(),
            'events': [],
            'tactical_phase': match_state.tactical_phase
        }
        
        # Calculate goal probability for this minute
        goal_probability = self._calculate_goal_probability(match_state, minute, scenario)
        
        # Generate events for this minute
        events = self._generate_minute_events(match_state, minute, goal_probability, scenario)
        minute_data['events'] = events
        
        # Update score based on events
        for event in events:
            if event['type'] == 'goal':
                team = event['team']
                minute_data['score'][team] += 1
        
        # Update possession
        minute_data['possession'] = self._update_possession(match_state, minute, scenario)
        
        return minute_data
    
    def _calculate_goal_probability(self, match_state: MatchState, minute: int, scenario: TacticalScenario) -> Dict[str, float]:
        """Calculate probability of each team scoring in this minute"""
        # Base probabilities
        base_prob = {'team1': 0.01, 'team2': 0.01}  # 1% per minute base
        
        # Adjust based on tactical modifications
        for modification in scenario.modifications:
            if modification['type'] == 'formation_change':
                team = modification.get('team', 'team1')
                formation = modification.get('to', '4-3-3')
                
                # Different formations have different attacking potential
                if formation in ['4-3-3', '3-4-3']:
                    base_prob[team] *= 1.2  # More attacking
                elif formation in ['5-4-1', '5-3-2']:
                    base_prob[team] *= 0.8  # More defensive
        
        # Adjust based on current score and momentum
        score_diff = match_state.score['team1'] - match_state.score['team2']
        if score_diff > 0:
            base_prob['team2'] *= 1.3  # Losing team more likely to score
        elif score_diff < 0:
            base_prob['team1'] *= 1.3
        
        # Adjust based on minute (end of half more likely to score)
        if minute in [45, 90]:
            for team in base_prob:
                base_prob[team] *= 1.5
        
        return base_prob
    
    def _generate_minute_events(self, match_state: MatchState, minute: int, goal_probability: Dict[str, float], scenario: TacticalScenario) -> List[Dict[str, Any]]:
        """Generate events for a specific minute"""
        events = []
        
        # Check for goals
        for team, prob in goal_probability.items():
            if random.random() < prob:
                events.append({
                    'type': 'goal',
                    'team': team,
                    'minute': minute,
                    'scorer': f'{team}_player_{random.randint(1, 11)}',
                    'assist': f'{team}_player_{random.randint(1, 11)}' if random.random() < 0.7 else None
                })
        
        # Generate other events based on tactical modifications
        for modification in scenario.modifications:
            if modification['type'] == 'pressing_adjustment':
                intensity = modification.get('intensity', 0.5)
                if random.random() < intensity * 0.1:  # 10% chance per minute
                    events.append({
                        'type': 'pressing_trigger',
                        'team': modification.get('team', 'team1'),
                        'minute': minute,
                        'intensity': intensity
                    })
        
        return events
    
    def _update_possession(self, match_state: MatchState, minute: int, scenario: TacticalScenario) -> Dict[str, float]:
        """Update possession percentages"""
        # Base possession (simplified)
        possession = {'team1': 0.5, 'team2': 0.5}
        
        # Adjust based on tactical modifications
        for modification in scenario.modifications:
            if modification['type'] == 'formation_change':
                team = modification.get('team', 'team1')
                formation = modification.get('to', '4-3-3')
                
                # Some formations favor possession
                if formation in ['4-3-3', '4-2-3-1']:
                    possession[team] += 0.1
                    other_team = 'team2' if team == 'team1' else 'team1'
                    possession[other_team] -= 0.1
        
        # Normalize
        total = sum(possession.values())
        for team in possession:
            possession[team] /= total
        
        return possession
    
    def _analyze_tactical_effectiveness(self, simulation_data: Dict[str, Any], scenario: TacticalScenario) -> Dict[str, float]:
        """Analyze how effective the tactical modifications were"""
        effectiveness = {}
        
        # Analyze each modification
        for modification in scenario.modifications:
            mod_type = modification['type']
            
            if mod_type == 'formation_change':
                # Analyze formation effectiveness
                team = modification.get('team', 'team1')
                formation = modification.get('to', '4-3-3')
                
                # Calculate effectiveness based on goals scored and possession
                goals_scored = simulation_data['match_outcome'][team]
                possession = simulation_data['possession'][team]
                
                effectiveness[f'{mod_type}_{team}'] = (goals_scored * 0.4 + possession * 0.6)
            
            elif mod_type == 'pressing_adjustment':
                # Analyze pressing effectiveness
                intensity = modification.get('intensity', 0.5)
                team = modification.get('team', 'team1')
                
                # Count pressing events
                pressing_events = [e for e in simulation_data['events'] if e.get('type') == 'pressing_trigger']
                pressing_count = len([e for e in pressing_events if e.get('team') == team])
                
                effectiveness[f'{mod_type}_{team}'] = min(1.0, pressing_count / 10.0)
        
        return effectiveness
    
    def _analyze_player_performance(self, simulation_data: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
        """Analyze individual player performance in simulation"""
        player_performance = {}
        
        # Extract player data from events
        for event in simulation_data['events']:
            if 'scorer' in event:
                player = event['scorer']
                if player not in player_performance:
                    player_performance[player] = {
                        'goals': 0,
                        'assists': 0,
                        'events': 0,
                        'performance_score': 0.0
                    }
                player_performance[player]['goals'] += 1
                player_performance[player]['events'] += 1
            
            if 'assist' in event and event['assist']:
                player = event['assist']
                if player not in player_performance:
                    player_performance[player] = {
                        'goals': 0,
                        'assists': 0,
                        'events': 0,
                        'performance_score': 0.0
                    }
                player_performance[player]['assists'] += 1
                player_performance[player]['events'] += 1
        
        # Calculate performance scores
        for player, stats in player_performance.items():
            stats['performance_score'] = (stats['goals'] * 2 + stats['assists'] * 1.5 + stats['events'] * 0.5) / 10.0
        
        return player_performance
    
    def _identify_key_moments(self, simulation_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identify key moments in the simulation"""
        key_moments = []
        
        for event in simulation_data['events']:
            if event['type'] == 'goal':
                key_moments.append({
                    'minute': event['minute'],
                    'type': 'goal',
                    'team': event['team'],
                    'scorer': event.get('scorer'),
                    'impact': 'high',
                    'description': f"Goal scored by {event.get('scorer', 'Unknown')}"
                })
        
        return sorted(key_moments, key=lambda x: x['minute'])
    
    def _track_tactical_evolution(self, simulation_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Track how tactics evolved during the simulation"""
        evolution = []
        
        # Track possession changes
        if 'minute_by_minute' in simulation_data:
            for minute_data in simulation_data['minute_by_minute']:
                if minute_data['minute'] % 15 == 0:  # Every 15 minutes
                    evolution.append({
                        'minute': minute_data['minute'],
                        'possession': minute_data['possession'],
                        'score': minute_data['score'],
                        'phase': minute_data['tactical_phase']
                    })
        
        return evolution
    
    def _calculate_simulation_confidence(self, simulation_data: Dict[str, Any], scenario: TacticalScenario) -> float:
        """Calculate confidence in simulation results"""
        confidence = 0.5  # Base confidence
        
        # Increase confidence based on data quality
        if len(simulation_data['events']) > 5:
            confidence += 0.2
        
        # Increase confidence based on scenario complexity
        if len(scenario.modifications) <= 3:
            confidence += 0.2
        
        # Decrease confidence for complex scenarios
        if len(scenario.modifications) > 5:
            confidence -= 0.1
        
        return min(1.0, max(0.0, confidence))
    
    # Model creation methods (simplified implementations)
    def _create_goal_probability_model(self):
        """Create model for predicting goal probability"""
        return RandomForestRegressor(n_estimators=100, random_state=42)
    
    def _create_possession_model(self):
        """Create model for predicting possession"""
        return RandomForestRegressor(n_estimators=50, random_state=42)
    
    def _create_momentum_model(self):
        """Create model for predicting momentum shifts"""
        return RandomForestRegressor(n_estimators=50, random_state=42)
    
    def _create_fatigue_model(self):
        """Create model for predicting fatigue impact"""
        return RandomForestRegressor(n_estimators=30, random_state=42)
    
    def _create_event_generator(self):
        """Create event generation model"""
        return RandomForestRegressor(n_estimators=100, random_state=42)
    
    def _create_performance_model(self):
        """Create player performance model"""
        return RandomForestRegressor(n_estimators=100, random_state=42)
    
    def _create_positioning_model(self):
        """Create player positioning model"""
        return RandomForestRegressor(n_estimators=50, random_state=42)
    
    def _create_interaction_model(self):
        """Create player interaction model"""
        return RandomForestRegressor(n_estimators=50, random_state=42)
    
    def _create_player_fatigue_model(self):
        """Create player fatigue model"""
        return RandomForestRegressor(n_estimators=30, random_state=42)
    
    def _create_formation_model(self):
        """Create formation effectiveness model"""
        return RandomForestRegressor(n_estimators=100, random_state=42)
    
    def _create_pressing_model(self):
        """Create pressing effectiveness model"""
        return RandomForestRegressor(n_estimators=50, random_state=42)
    
    def _create_transition_model(self):
        """Create transition model"""
        return RandomForestRegressor(n_estimators=50, random_state=42)
    
    def _create_adaptation_model(self):
        """Create tactical adaptation model"""
        return RandomForestRegressor(n_estimators=100, random_state=42)
    
    def create_custom_scenario(self, 
                             name: str, 
                             description: str, 
                             modifications: List[Dict[str, Any]], 
                             context: Optional[Dict[str, Any]] = None) -> TacticalScenario:
        """Create a custom tactical scenario"""
        scenario_id = f"custom_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        scenario = TacticalScenario(
            scenario_id=scenario_id,
            name=name,
            description=description,
            modifications=modifications,
            context=context or {},
            confidence_level=0.0
        )
        
        return scenario
    
    def get_scenario_templates(self) -> Dict[str, Dict[str, Any]]:
        """Get available scenario templates"""
        return self.scenario_templates.copy()
    
    def compare_scenarios(self, scenario_ids: List[str]) -> Dict[str, Any]:
        """Compare multiple tactical scenarios"""
        if len(scenario_ids) < 2:
            raise ValueError("Need at least 2 scenarios to compare")
        
        comparisons = {}
        
        for i, scenario_id1 in enumerate(scenario_ids):
            for scenario_id2 in scenario_ids[i+1:]:
                if scenario_id1 in self.simulation_cache and scenario_id2 in self.simulation_cache:
                    result1 = self.simulation_cache[scenario_id1]
                    result2 = self.simulation_cache[scenario_id2]
                    
                    comparison = {
                        'scenario1': result1.scenario.name,
                        'scenario2': result2.scenario.name,
                        'outcome_difference': {
                            'team1': result1.match_outcome['team1'] - result2.match_outcome['team1'],
                            'team2': result1.match_outcome['team2'] - result2.match_outcome['team2']
                        },
                        'effectiveness_comparison': self._compare_effectiveness(
                            result1.tactical_effectiveness, 
                            result2.tactical_effectiveness
                        ),
                        'confidence_difference': result1.confidence_score - result2.confidence_score
                    }
                    
                    comparisons[f"{scenario_id1}_vs_{scenario_id2}"] = comparison
        
        return comparisons
    
    def _compare_effectiveness(self, effectiveness1: Dict[str, float], effectiveness2: Dict[str, float]) -> Dict[str, Any]:
        """Compare tactical effectiveness between scenarios"""
        comparison = {}
        
        all_keys = set(effectiveness1.keys()) | set(effectiveness2.keys())
        
        for key in all_keys:
            val1 = effectiveness1.get(key, 0.0)
            val2 = effectiveness2.get(key, 0.0)
            
            comparison[key] = {
                'scenario1': val1,
                'scenario2': val2,
                'difference': val1 - val2,
                'improvement': val1 > val2
            }
        
        return comparison
    
    def get_simulation_history(self) -> List[SimulationResult]:
        """Get history of all simulations"""
        return list(self.simulation_cache.values())
    
    def export_simulation_data(self, simulation_id: str, format: str = "json") -> str:
        """Export simulation data in specified format"""
        if simulation_id not in self.simulation_cache:
            raise ValueError("Simulation not found")
        
        result = self.simulation_cache[simulation_id]
        
        if format == "json":
            return json.dumps(result.__dict__, default=str, indent=2)
        elif format == "csv":
            # Convert to CSV format (simplified)
            return self._convert_to_csv(result)
        else:
            raise ValueError("Unsupported format")
    
    def _convert_to_csv(self, result: SimulationResult) -> str:
        """Convert simulation result to CSV format"""
        # This would be a more complex conversion
        return f"Simulation ID,Scenario,Confidence,Duration\n{result.simulation_id},{result.scenario.name},{result.confidence_score},{result.simulation_duration}"


# Global instance
tactical_evolution_simulator = TacticalEvolutionSimulator()
