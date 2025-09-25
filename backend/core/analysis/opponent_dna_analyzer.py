"""
Opponent-Specific Tactical DNA Analysis
=======================================

This module implements sophisticated opponent-specific tactical DNA analysis,
analyzing how a team's tactical DNA adapts and evolves when facing different
opponents. It identifies opponent-specific patterns, adaptations, and strategic
responses.

Key Features:
1. Opponent DNA Profiling: Create detailed profiles of opponent tactical DNA
2. Adaptive Response Analysis: How teams adapt their DNA to specific opponents
3. Strategic Compatibility: Analyze tactical compatibility between teams
4. Predictive Opponent Analysis: Predict how teams will perform against specific opponents
5. Tactical Counter-Strategies: Generate counter-strategies based on opponent DNA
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
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.decomposition import PCA
from sklearn.cluster import KMeans
import networkx as nx

from .tactical_dna_analyzer import TacticalDNA, TacticalGene, TacticalDNAAnalyzer, tactical_dna_analyzer

@dataclass
class OpponentProfile:
    """Profile of an opponent's tactical DNA"""
    opponent_id: str
    opponent_name: str
    tactical_dna: TacticalDNA
    strengths: List[str]
    weaknesses: List[str]
    tactical_signature: Dict[str, Any]
    adaptation_patterns: List[Dict[str, Any]]
    vulnerability_matrix: np.ndarray
    created_at: datetime = field(default_factory=datetime.now)
    last_updated: datetime = field(default_factory=datetime.now)

@dataclass
class AdaptiveResponse:
    """How a team adapts its DNA when facing a specific opponent"""
    team_id: str
    opponent_id: str
    base_dna: TacticalDNA
    adapted_dna: TacticalDNA
    adaptation_strategy: str  # 'conservative', 'aggressive', 'innovative', 'reactive'
    adaptation_effectiveness: float
    key_changes: List[Dict[str, Any]]
    success_rate: float
    match_context: Dict[str, Any]

@dataclass
class TacticalCompatibility:
    """Compatibility analysis between two teams' tactical DNA"""
    team1_id: str
    team2_id: str
    compatibility_score: float
    dominant_matchups: List[Tuple[str, str]]  # (team1_gene, team2_gene)
    tactical_advantages: Dict[str, List[str]]  # team_id -> list of advantages
    predicted_outcome: str  # 'team1_advantage', 'team2_advantage', 'balanced'
    confidence: float

class OpponentDNAAnalyzer:
    """
    Advanced opponent-specific tactical DNA analysis system that analyzes
    how teams adapt their tactical DNA when facing different opponents.
    """
    
    def __init__(self, dna_analyzer: TacticalDNAAnalyzer):
        self.dna_analyzer = dna_analyzer
        self.opponent_profiles = {}
        self.adaptive_responses = {}
        self.compatibility_matrix = {}
        self.matchup_history = defaultdict(list)
        
        # Analysis parameters
        self.min_matches_for_profile = 3
        self.adaptation_threshold = 0.3
        self.compatibility_threshold = 0.5
        
        # Initialize analysis engines
        self._init_adaptation_analyzer()
        self._init_compatibility_analyzer()
        self._init_counter_strategy_generator()
    
    def _init_adaptation_analyzer(self):
        """Initialize adaptation analysis engine"""
        self.adaptation_analyzer = AdaptationAnalyzer()
    
    def _init_compatibility_analyzer(self):
        """Initialize compatibility analysis engine"""
        self.compatibility_analyzer = CompatibilityAnalyzer()
    
    def _init_counter_strategy_generator(self):
        """Initialize counter-strategy generator"""
        self.counter_strategy_generator = CounterStrategyGenerator()
    
    def create_opponent_profile(self, opponent_id: str, match_history: List[Dict]) -> OpponentProfile:
        """
        Create a comprehensive profile of an opponent's tactical DNA
        
        Args:
            opponent_id: Unique opponent identifier
            match_history: Historical match data against this opponent
            
        Returns:
            OpponentProfile object
        """
        print(f"🔍 Creating opponent profile for {opponent_id}...")
        
        if len(match_history) < self.min_matches_for_profile:
            raise ValueError(f"Insufficient match data for {opponent_id}. Need at least {self.min_matches_for_profile} matches.")
        
        # Analyze opponent's tactical DNA
        opponent_dna = self.dna_analyzer.analyze_team_dna(opponent_id, match_history)
        
        # Identify strengths and weaknesses
        strengths, weaknesses = self._identify_opponent_strengths_weaknesses(opponent_dna, match_history)
        
        # Extract tactical signature
        tactical_signature = self._extract_tactical_signature(opponent_dna, match_history)
        
        # Analyze adaptation patterns
        adaptation_patterns = self._analyze_opponent_adaptations(opponent_dna, match_history)
        
        # Create vulnerability matrix
        vulnerability_matrix = self._create_vulnerability_matrix(opponent_dna, match_history)
        
        # Create opponent profile
        profile = OpponentProfile(
            opponent_id=opponent_id,
            opponent_name=self._get_opponent_name(opponent_id),
            tactical_dna=opponent_dna,
            strengths=strengths,
            weaknesses=weaknesses,
            tactical_signature=tactical_signature,
            adaptation_patterns=adaptation_patterns,
            vulnerability_matrix=vulnerability_matrix
        )
        
        # Store profile
        self.opponent_profiles[opponent_id] = profile
        
        print(f"✅ Opponent profile created for {opponent_id}")
        print(f"   💪 {len(strengths)} strengths identified")
        print(f"   ⚠️ {len(weaknesses)} weaknesses identified")
        
        return profile
    
    def analyze_adaptive_response(self, team_id: str, opponent_id: str, match_data: List[Dict]) -> AdaptiveResponse:
        """
        Analyze how a team adapts its tactical DNA when facing a specific opponent
        
        Args:
            team_id: Team identifier
            opponent_id: Opponent identifier
            match_data: Match data against this opponent
            
        Returns:
            AdaptiveResponse object
        """
        print(f"🔄 Analyzing adaptive response: {team_id} vs {opponent_id}")
        
        # Get team's base DNA
        base_dna = self.dna_analyzer.dna_storage.get(team_id)
        if not base_dna:
            raise ValueError(f"No DNA data found for team {team_id}")
        
        # Analyze adapted DNA for this opponent
        adapted_dna = self._analyze_opponent_specific_dna(team_id, opponent_id, match_data)
        
        # Determine adaptation strategy
        adaptation_strategy = self._determine_adaptation_strategy(base_dna, adapted_dna)
        
        # Calculate adaptation effectiveness
        adaptation_effectiveness = self._calculate_adaptation_effectiveness(base_dna, adapted_dna, match_data)
        
        # Identify key changes
        key_changes = self._identify_key_changes(base_dna, adapted_dna)
        
        # Calculate success rate
        success_rate = self._calculate_success_rate(match_data)
        
        # Extract match context
        match_context = self._extract_match_context(match_data)
        
        # Create adaptive response
        adaptive_response = AdaptiveResponse(
            team_id=team_id,
            opponent_id=opponent_id,
            base_dna=base_dna,
            adapted_dna=adapted_dna,
            adaptation_strategy=adaptation_strategy,
            adaptation_effectiveness=adaptation_effectiveness,
            key_changes=key_changes,
            success_rate=success_rate,
            match_context=match_context
        )
        
        # Store response
        response_key = f"{team_id}_{opponent_id}"
        self.adaptive_responses[response_key] = adaptive_response
        
        print(f"✅ Adaptive response analysis complete")
        print(f"   📊 Strategy: {adaptation_strategy}")
        print(f"   🎯 Effectiveness: {adaptation_effectiveness:.2f}")
        print(f"   📈 Success rate: {success_rate:.2f}")
        
        return adaptive_response
    
    def analyze_tactical_compatibility(self, team1_id: str, team2_id: str) -> TacticalCompatibility:
        """
        Analyze tactical compatibility between two teams
        
        Args:
            team1_id: First team identifier
            team2_id: Second team identifier
            
        Returns:
            TacticalCompatibility object
        """
        print(f"⚖️ Analyzing tactical compatibility: {team1_id} vs {team2_id}")
        
        # Get both teams' DNA
        team1_dna = self.dna_analyzer.dna_storage.get(team1_id)
        team2_dna = self.dna_analyzer.dna_storage.get(team2_id)
        
        if not team1_dna or not team2_dna:
            raise ValueError("DNA data not found for one or both teams")
        
        # Calculate compatibility score
        compatibility_score = self._calculate_compatibility_score(team1_dna, team2_dna)
        
        # Identify dominant matchups
        dominant_matchups = self._identify_dominant_matchups(team1_dna, team2_dna)
        
        # Analyze tactical advantages
        tactical_advantages = self._analyze_tactical_advantages(team1_dna, team2_dna)
        
        # Predict outcome
        predicted_outcome, confidence = self._predict_matchup_outcome(team1_dna, team2_dna, tactical_advantages)
        
        # Create compatibility analysis
        compatibility = TacticalCompatibility(
            team1_id=team1_id,
            team2_id=team2_id,
            compatibility_score=compatibility_score,
            dominant_matchups=dominant_matchups,
            tactical_advantages=tactical_advantages,
            predicted_outcome=predicted_outcome,
            confidence=confidence
        )
        
        # Store compatibility
        compatibility_key = f"{team1_id}_{team2_id}"
        self.compatibility_matrix[compatibility_key] = compatibility
        
        print(f"✅ Tactical compatibility analysis complete")
        print(f"   📊 Compatibility score: {compatibility_score:.2f}")
        print(f"   🎯 Predicted outcome: {predicted_outcome}")
        print(f"   🔍 Confidence: {confidence:.2f}")
        
        return compatibility
    
    def generate_counter_strategies(self, team_id: str, opponent_id: str) -> Dict[str, Any]:
        """
        Generate counter-strategies based on opponent's tactical DNA
        
        Args:
            team_id: Team identifier
            opponent_id: Opponent identifier
            
        Returns:
            Dictionary containing counter-strategies
        """
        print(f"🎯 Generating counter-strategies: {team_id} vs {opponent_id}")
        
        # Get team and opponent DNA
        team_dna = self.dna_analyzer.dna_storage.get(team_id)
        opponent_profile = self.opponent_profiles.get(opponent_id)
        
        if not team_dna or not opponent_profile:
            raise ValueError("DNA data or opponent profile not found")
        
        # Generate counter-strategies
        counter_strategies = self.counter_strategy_generator.generate_strategies(
            team_dna, opponent_profile
        )
        
        print(f"✅ Generated {len(counter_strategies)} counter-strategies")
        
        return counter_strategies
    
    def predict_opponent_performance(self, team_id: str, opponent_id: str, match_context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Predict how a team will perform against a specific opponent
        
        Args:
            team_id: Team identifier
            opponent_id: Opponent identifier
            match_context: Context of the upcoming match
            
        Returns:
            Performance prediction
        """
        print(f"🔮 Predicting performance: {team_id} vs {opponent_id}")
        
        # Get compatibility analysis
        compatibility_key = f"{team_id}_{opponent_id}"
        compatibility = self.compatibility_matrix.get(compatibility_key)
        
        if not compatibility:
            # Analyze compatibility if not already done
            compatibility = self.analyze_tactical_compatibility(team_id, opponent_id)
        
        # Get adaptive response if available
        response_key = f"{team_id}_{opponent_id}"
        adaptive_response = self.adaptive_responses.get(response_key)
        
        # Generate prediction
        prediction = self._generate_performance_prediction(
            team_id, opponent_id, compatibility, adaptive_response, match_context
        )
        
        print(f"✅ Performance prediction complete")
        print(f"   🎯 Predicted outcome: {prediction['predicted_outcome']}")
        print(f"   📊 Confidence: {prediction['confidence']:.2f}")
        
        return prediction
    
    def _identify_opponent_strengths_weaknesses(self, opponent_dna: TacticalDNA, match_history: List[Dict]) -> Tuple[List[str], List[str]]:
        """Identify opponent's strengths and weaknesses"""
        strengths = []
        weaknesses = []
        
        for gene_id, gene in opponent_dna.genes.items():
            if gene.effectiveness > 0.7 and gene.frequency > 0.6:
                strengths.append(f"{gene.gene_type}_{gene_id}")
            elif gene.effectiveness < 0.4 or gene.frequency < 0.3:
                weaknesses.append(f"{gene.gene_type}_{gene_id}")
        
        return strengths, weaknesses
    
    def _extract_tactical_signature(self, opponent_dna: TacticalDNA, match_history: List[Dict]) -> Dict[str, Any]:
        """Extract opponent's tactical signature"""
        signature = {
            'dominant_formation': self._identify_dominant_formation(opponent_dna),
            'pressing_style': self._identify_pressing_style(opponent_dna),
            'attacking_preference': self._identify_attacking_preference(opponent_dna),
            'defensive_approach': self._identify_defensive_approach(opponent_dna),
            'transition_style': self._identify_transition_style(opponent_dna),
            'set_piece_specialty': self._identify_set_piece_specialty(opponent_dna)
        }
        
        return signature
    
    def _analyze_opponent_adaptations(self, opponent_dna: TacticalDNA, match_history: List[Dict]) -> List[Dict[str, Any]]:
        """Analyze how opponent adapts to different situations"""
        adaptations = []
        
        # This would analyze how the opponent adapts to different match situations
        # For now, return placeholder data
        
        return adaptations
    
    def _create_vulnerability_matrix(self, opponent_dna: TacticalDNA, match_history: List[Dict]) -> np.ndarray:
        """Create vulnerability matrix for the opponent"""
        # This would create a matrix showing opponent vulnerabilities
        # For now, return a placeholder matrix
        
        n_genes = len(opponent_dna.genes)
        if n_genes == 0:
            return np.array([])
        
        vulnerability_matrix = np.random.rand(n_genes, n_genes)
        return vulnerability_matrix
    
    def _analyze_opponent_specific_dna(self, team_id: str, opponent_id: str, match_data: List[Dict]) -> TacticalDNA:
        """Analyze team's DNA specifically for this opponent"""
        # This would analyze how the team's DNA changes when facing this opponent
        # For now, return the base DNA
        
        base_dna = self.dna_analyzer.dna_storage.get(team_id)
        return base_dna
    
    def _determine_adaptation_strategy(self, base_dna: TacticalDNA, adapted_dna: TacticalDNA) -> str:
        """Determine the adaptation strategy used"""
        # This would analyze the type of adaptation strategy
        # For now, return a placeholder
        
        return "conservative"
    
    def _calculate_adaptation_effectiveness(self, base_dna: TacticalDNA, adapted_dna: TacticalDNA, match_data: List[Dict]) -> float:
        """Calculate effectiveness of the adaptation"""
        # This would calculate how effective the adaptation was
        # For now, return a placeholder
        
        return 0.6
    
    def _identify_key_changes(self, base_dna: TacticalDNA, adapted_dna: TacticalDNA) -> List[Dict[str, Any]]:
        """Identify key changes in the adapted DNA"""
        changes = []
        
        # Compare genes between base and adapted DNA
        for gene_id, base_gene in base_dna.genes.items():
            if gene_id in adapted_dna.genes:
                adapted_gene = adapted_dna.genes[gene_id]
                
                # Check for significant changes
                if abs(base_gene.effectiveness - adapted_gene.effectiveness) > 0.2:
                    changes.append({
                        'gene_id': gene_id,
                        'change_type': 'effectiveness',
                        'base_value': base_gene.effectiveness,
                        'adapted_value': adapted_gene.effectiveness,
                        'change_magnitude': abs(base_gene.effectiveness - adapted_gene.effectiveness)
                    })
        
        return changes
    
    def _calculate_success_rate(self, match_data: List[Dict]) -> float:
        """Calculate success rate in matches against this opponent"""
        if not match_data:
            return 0.0
        
        successful_matches = 0
        total_matches = len(match_data)
        
        for match in match_data:
            # This would determine if the match was successful
            # For now, use a placeholder
            if match.get('success', False):
                successful_matches += 1
        
        return successful_matches / total_matches if total_matches > 0 else 0.0
    
    def _extract_match_context(self, match_data: List[Dict]) -> Dict[str, Any]:
        """Extract context from match data"""
        context = {
            'total_matches': len(match_data),
            'home_advantage': sum(1 for m in match_data if m.get('home', False)) / len(match_data),
            'average_match_duration': np.mean([m.get('duration', 90) for m in match_data]),
            'competition_level': match_data[0].get('competition', 'unknown') if match_data else 'unknown'
        }
        
        return context
    
    def _calculate_compatibility_score(self, team1_dna: TacticalDNA, team2_dna: TacticalDNA) -> float:
        """Calculate compatibility score between two teams"""
        # Use the compatibility matrix from team1's DNA
        if team1_dna.compatibility_matrix.size == 0:
            return 0.5
        
        # This would calculate compatibility based on DNA matrices
        # For now, return a placeholder
        
        return 0.6
    
    def _identify_dominant_matchups(self, team1_dna: TacticalDNA, team2_dna: TacticalDNA) -> List[Tuple[str, str]]:
        """Identify dominant matchups between teams"""
        matchups = []
        
        # This would identify which genes from each team dominate
        # For now, return placeholder data
        
        return matchups
    
    def _analyze_tactical_advantages(self, team1_dna: TacticalDNA, team2_dna: TacticalDNA) -> Dict[str, List[str]]:
        """Analyze tactical advantages for each team"""
        advantages = {
            team1_dna.team_id: [],
            team2_dna.team_id: []
        }
        
        # This would analyze tactical advantages
        # For now, return placeholder data
        
        return advantages
    
    def _predict_matchup_outcome(self, team1_dna: TacticalDNA, team2_dna: TacticalDNA, tactical_advantages: Dict[str, List[str]]) -> Tuple[str, float]:
        """Predict matchup outcome"""
        # This would predict the outcome based on DNA analysis
        # For now, return placeholder data
        
        return "balanced", 0.5
    
    def _generate_performance_prediction(self, team_id: str, opponent_id: str, compatibility: TacticalCompatibility, adaptive_response: Optional[AdaptiveResponse], match_context: Dict[str, Any]) -> Dict[str, Any]:
        """Generate performance prediction"""
        prediction = {
            'team_id': team_id,
            'opponent_id': opponent_id,
            'predicted_outcome': compatibility.predicted_outcome,
            'confidence': compatibility.confidence,
            'key_factors': [],
            'recommendations': [],
            'risk_factors': []
        }
        
        # This would generate detailed predictions
        # For now, return basic structure
        
        return prediction
    
    def _get_opponent_name(self, opponent_id: str) -> str:
        """Get opponent name from ID"""
        return f"Opponent_{opponent_id}"
    
    # Placeholder methods for tactical signature analysis
    def _identify_dominant_formation(self, opponent_dna: TacticalDNA) -> str:
        return "4-4-2"
    
    def _identify_pressing_style(self, opponent_dna: TacticalDNA) -> str:
        return "high_pressure"
    
    def _identify_attacking_preference(self, opponent_dna: TacticalDNA) -> str:
        return "possession_based"
    
    def _identify_defensive_approach(self, opponent_dna: TacticalDNA) -> str:
        return "compact_defense"
    
    def _identify_transition_style(self, opponent_dna: TacticalDNA) -> str:
        return "quick_transitions"
    
    def _identify_set_piece_specialty(self, opponent_dna: TacticalDNA) -> str:
        return "corner_kicks"


class AdaptationAnalyzer:
    """Analyzes tactical adaptations"""
    
    def analyze_adaptation_patterns(self, adaptive_responses: List[AdaptiveResponse]) -> Dict[str, Any]:
        """Analyze patterns in tactical adaptations"""
        return {
            'most_effective_strategy': 'conservative',
            'adaptation_frequency': 0.6,
            'success_correlation': 0.7
        }


class CompatibilityAnalyzer:
    """Analyzes tactical compatibility"""
    
    def analyze_compatibility_patterns(self, compatibility_data: List[TacticalCompatibility]) -> Dict[str, Any]:
        """Analyze patterns in tactical compatibility"""
        return {
            'average_compatibility': 0.6,
            'compatibility_distribution': 'normal',
            'outcome_correlation': 0.8
        }


class CounterStrategyGenerator:
    """Generates counter-strategies based on opponent analysis"""
    
    def generate_strategies(self, team_dna: TacticalDNA, opponent_profile: OpponentProfile) -> Dict[str, Any]:
        """Generate counter-strategies"""
        strategies = {
            'formation_adjustments': [],
            'pressing_modifications': [],
            'attacking_variations': [],
            'defensive_adaptations': [],
            'set_piece_strategies': []
        }
        
        # This would generate specific counter-strategies
        # For now, return placeholder data
        
        return strategies


# Global instance
opponent_dna_analyzer = OpponentDNAAnalyzer(tactical_dna_analyzer)
