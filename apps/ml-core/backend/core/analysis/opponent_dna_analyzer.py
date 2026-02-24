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
        print(f"Creating opponent profile for {opponent_id}...")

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

        print(f"Opponent profile created for {opponent_id}")
        print(f"   {len(strengths)} strengths identified")
        print(f"   {len(weaknesses)} weaknesses identified")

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
        print(f"Analyzing adaptive response: {team_id} vs {opponent_id}")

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

        print(f"Adaptive response analysis complete")
        print(f"   Strategy: {adaptation_strategy}")
        print(f"   Effectiveness: {adaptation_effectiveness:.2f}")
        print(f"   Success rate: {success_rate:.2f}")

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
        print(f"Analyzing tactical compatibility: {team1_id} vs {team2_id}")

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

        print(f"Tactical compatibility analysis complete")
        print(f"   Compatibility score: {compatibility_score:.2f}")
        print(f"   Predicted outcome: {predicted_outcome}")
        print(f"   Confidence: {confidence:.2f}")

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
        print(f"Generating counter-strategies: {team_id} vs {opponent_id}")

        # Get team and opponent DNA
        team_dna = self.dna_analyzer.dna_storage.get(team_id)
        opponent_profile = self.opponent_profiles.get(opponent_id)

        if not team_dna or not opponent_profile:
            raise ValueError("DNA data or opponent profile not found")

        # Generate counter-strategies
        counter_strategies = self.counter_strategy_generator.generate_strategies(
            team_dna, opponent_profile
        )

        print(f"Generated counter-strategies across {len(counter_strategies)} categories")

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
        print(f"Predicting performance: {team_id} vs {opponent_id}")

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

        print(f"Performance prediction complete")
        print(f"   Predicted outcome: {prediction['predicted_outcome']}")
        print(f"   Confidence: {prediction['confidence']:.2f}")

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

    # -------------------------------------------------------------------------
    # Helper: collect genes by type
    # -------------------------------------------------------------------------
    def _get_genes_by_type(self, dna: TacticalDNA, gene_type: str) -> List[TacticalGene]:
        """Return all genes of a given type sorted by frequency descending."""
        genes = [g for g in dna.genes.values() if g.gene_type == gene_type]
        genes.sort(key=lambda g: g.frequency, reverse=True)
        return genes

    # -------------------------------------------------------------------------
    # Tactical Signature Methods
    # -------------------------------------------------------------------------
    def _identify_dominant_formation(self, opponent_dna: TacticalDNA) -> str:
        """
        Find the formation gene with the highest frequency in the opponent's DNA.
        Return the actual formation name extracted from pattern_data.
        """
        formation_genes = self._get_genes_by_type(opponent_dna, 'formation')
        if not formation_genes:
            return "unknown"

        # Pick the gene with the highest frequency
        dominant = max(formation_genes, key=lambda g: g.frequency)

        # Try to extract a human-readable formation name from pattern_data
        pattern_data = dominant.pattern_data
        if isinstance(pattern_data, dict):
            # Check for explicit formation name
            formation_name = pattern_data.get('formation_name', None)
            if formation_name:
                return str(formation_name)
            # Check patterns list for formation field
            patterns = pattern_data.get('patterns', [])
            for p in patterns:
                if isinstance(p, dict):
                    f = p.get('formation', None)
                    if f:
                        if isinstance(f, dict):
                            name = f.get('name', f.get('formation_name', None))
                            if name:
                                return str(name)
                        elif isinstance(f, str):
                            return f
            # Check average_properties
            avg_props = pattern_data.get('average_properties', {})
            if 'formation' in avg_props:
                return str(avg_props['formation'])

        # Fallback: use gene_id which typically encodes the cluster label
        return dominant.gene_id

    def _identify_pressing_style(self, opponent_dna: TacticalDNA) -> str:
        """
        Analyze pressing genes to determine the team's pressing style.

        Classification logic based on intensity and zone coverage:
        - High intensity (>0.7) + high zone coverage (>0.6) = "gegenpressing"
        - High intensity (>0.7) + moderate zone coverage (0.3-0.6) = "high_press"
        - Moderate intensity (0.4-0.7) + selective zones (<0.5) = "pressing_traps"
        - Moderate intensity + wide coverage = "mid_block_press"
        - Low intensity (<0.4) = "conservative_pressing"
        """
        pressing_genes = self._get_genes_by_type(opponent_dna, 'pressing')
        if not pressing_genes:
            return "no_pressing_data"

        # Compute weighted-average intensity and zone coverage across pressing genes
        total_weight = 0.0
        weighted_intensity = 0.0
        weighted_zone_coverage = 0.0
        weighted_trigger_freq = 0.0

        for gene in pressing_genes:
            weight = gene.frequency * gene.effectiveness if gene.effectiveness > 0 else gene.frequency
            if weight <= 0:
                weight = 0.01  # minimal weight so gene still contributes
            total_weight += weight

            pd_ = gene.pattern_data if isinstance(gene.pattern_data, dict) else {}
            avg_props = pd_.get('average_properties', {})

            intensity = avg_props.get('intensity', 0.0)
            zone_cov = avg_props.get('zone_coverage', 0.0)
            trigger = avg_props.get('trigger_frequency', 0.0)

            # Fallback: look in patterns list
            if intensity == 0.0:
                patterns = pd_.get('patterns', [])
                intensities = [p.get('intensity', 0) for p in patterns if isinstance(p, dict)]
                if intensities:
                    intensity = float(np.mean(intensities))
            if zone_cov == 0.0:
                patterns = pd_.get('patterns', [])
                coverages = [p.get('zone_coverage', 0) for p in patterns if isinstance(p, dict)]
                if coverages:
                    zone_cov = float(np.mean(coverages))

            weighted_intensity += intensity * weight
            weighted_zone_coverage += zone_cov * weight
            weighted_trigger_freq += trigger * weight

        if total_weight > 0:
            avg_intensity = weighted_intensity / total_weight
            avg_zone_cov = weighted_zone_coverage / total_weight
        else:
            avg_intensity = 0.0
            avg_zone_cov = 0.0

        # Classification
        if avg_intensity > 0.7 and avg_zone_cov > 0.6:
            return "gegenpressing"
        elif avg_intensity > 0.7 and avg_zone_cov > 0.3:
            return "high_press"
        elif 0.4 <= avg_intensity <= 0.7 and avg_zone_cov < 0.5:
            return "pressing_traps"
        elif 0.4 <= avg_intensity <= 0.7:
            return "mid_block_press"
        else:
            return "conservative_pressing"

    def _identify_attacking_preference(self, opponent_dna: TacticalDNA) -> str:
        """
        Analyze attacking genes to determine the team's preferred attacking style.

        Uses attack_speed and direction_bias plus creativity from pattern data:
        - High possession-proxy (slow speed + high creativity) = "possession_based"
        - Fast speed + low creativity = "counter_attacking"
        - High direction bias (wide) + moderate speed = "wing_play"
        - High creativity + varied = "creative_play"
        - Moderate all-round = "direct_play"
        """
        attacking_genes = self._get_genes_by_type(opponent_dna, 'attacking')
        if not attacking_genes:
            return "no_attacking_data"

        total_weight = 0.0
        weighted_speed = 0.0
        weighted_direction = 0.0
        weighted_creativity = 0.0
        weighted_finishing = 0.0

        for gene in attacking_genes:
            weight = gene.frequency * max(gene.effectiveness, 0.01)
            total_weight += weight

            pd_ = gene.pattern_data if isinstance(gene.pattern_data, dict) else {}
            avg_props = pd_.get('average_properties', {})

            speed = avg_props.get('attack_speed', 0.0)
            direction = avg_props.get('direction_bias', 0.0)
            creativity = avg_props.get('creativity_score', 0.0)
            finishing = avg_props.get('finishing_quality', 0.0)

            # Fallback from patterns
            if speed == 0.0 and creativity == 0.0:
                patterns = pd_.get('patterns', [])
                speeds = [p.get('attack_speed', 0) for p in patterns if isinstance(p, dict)]
                creativities = [p.get('creativity_score', 0) for p in patterns if isinstance(p, dict)]
                directions = [p.get('direction_bias', 0) for p in patterns if isinstance(p, dict)]
                if speeds:
                    speed = float(np.mean(speeds))
                if creativities:
                    creativity = float(np.mean(creativities))
                if directions:
                    direction = float(np.mean(directions))

            weighted_speed += speed * weight
            weighted_direction += direction * weight
            weighted_creativity += creativity * weight
            weighted_finishing += finishing * weight

        if total_weight > 0:
            avg_speed = weighted_speed / total_weight
            avg_direction = weighted_direction / total_weight
            avg_creativity = weighted_creativity / total_weight
        else:
            avg_speed = 0.0
            avg_direction = 0.0
            avg_creativity = 0.0

        # Classification
        if avg_speed < 0.35 and avg_creativity > 0.5:
            return "possession_based"
        elif avg_speed > 0.6 and avg_creativity < 0.4:
            return "counter_attacking"
        elif avg_direction > 0.4:
            return "wing_play"
        elif avg_creativity > 0.6:
            return "creative_play"
        elif avg_speed > 0.5:
            return "direct_play"
        else:
            return "balanced_attack"

    def _identify_defensive_approach(self, opponent_dna: TacticalDNA) -> str:
        """
        Analyze defensive genes to determine defensive approach.

        Uses defensive_solidity, pressure_resistance, and recovery_speed:
        - High solidity + high pressure_resistance + fast recovery = "high_line_press"
        - High solidity + low recovery = "low_block"
        - Low solidity + high pressure_resistance = "man_oriented"
        - Moderate all = "zonal_defense"
        """
        defensive_genes = self._get_genes_by_type(opponent_dna, 'defensive')
        if not defensive_genes:
            return "no_defensive_data"

        total_weight = 0.0
        weighted_solidity = 0.0
        weighted_resistance = 0.0
        weighted_recovery = 0.0

        for gene in defensive_genes:
            weight = gene.frequency * max(gene.effectiveness, 0.01)
            total_weight += weight

            pd_ = gene.pattern_data if isinstance(gene.pattern_data, dict) else {}
            avg_props = pd_.get('average_properties', {})

            solidity = avg_props.get('defensive_solidity', 0.0)
            resistance = avg_props.get('pressure_resistance', 0.0)
            recovery = avg_props.get('recovery_speed', 0.0)

            # Fallback from patterns
            if solidity == 0.0 and resistance == 0.0:
                patterns = pd_.get('patterns', [])
                solidities = [p.get('defensive_solidity', 0) for p in patterns if isinstance(p, dict)]
                resistances = [p.get('pressure_resistance', 0) for p in patterns if isinstance(p, dict)]
                recoveries = [p.get('recovery_speed', 0) for p in patterns if isinstance(p, dict)]
                if solidities:
                    solidity = float(np.mean(solidities))
                if resistances:
                    resistance = float(np.mean(resistances))
                if recoveries:
                    recovery = float(np.mean(recoveries))

            weighted_solidity += solidity * weight
            weighted_resistance += resistance * weight
            weighted_recovery += recovery * weight

        if total_weight > 0:
            avg_solidity = weighted_solidity / total_weight
            avg_resistance = weighted_resistance / total_weight
            avg_recovery = weighted_recovery / total_weight
        else:
            avg_solidity = 0.0
            avg_resistance = 0.0
            avg_recovery = 0.0

        # Also check pressing genes to see if there is a pressing component
        pressing_genes = self._get_genes_by_type(opponent_dna, 'pressing')
        has_high_press = False
        if pressing_genes:
            avg_press_intensity = np.mean([
                g.pattern_data.get('average_properties', {}).get('intensity', 0)
                if isinstance(g.pattern_data, dict) else 0
                for g in pressing_genes
            ])
            has_high_press = avg_press_intensity > 0.6

        # Classification
        if avg_solidity > 0.6 and avg_recovery > 0.6 and has_high_press:
            return "high_line_press"
        elif avg_solidity > 0.6 and avg_recovery < 0.4:
            return "low_block"
        elif avg_solidity < 0.5 and avg_resistance > 0.6:
            return "man_oriented"
        elif avg_solidity > 0.5 and avg_resistance > 0.5:
            return "zonal_defense"
        elif avg_recovery > 0.6:
            return "aggressive_recovery"
        else:
            return "balanced_defense"

    def _identify_transition_style(self, opponent_dna: TacticalDNA) -> str:
        """
        Analyze transition genes to determine transition style.

        Uses transition_speed and transition_efficiency:
        - Fast speed + high efficiency = "quick_vertical"
        - Fast speed + low efficiency = "fast_but_wasteful"
        - Slow speed + high efficiency = "controlled_transition"
        - Slow speed + low efficiency = "slow_buildup"
        """
        transition_genes = self._get_genes_by_type(opponent_dna, 'transition')
        if not transition_genes:
            return "no_transition_data"

        total_weight = 0.0
        weighted_speed = 0.0
        weighted_efficiency = 0.0
        weighted_counter_freq = 0.0

        for gene in transition_genes:
            weight = gene.frequency * max(gene.effectiveness, 0.01)
            total_weight += weight

            pd_ = gene.pattern_data if isinstance(gene.pattern_data, dict) else {}
            avg_props = pd_.get('average_properties', {})

            speed = avg_props.get('transition_speed', 0.0)
            efficiency = avg_props.get('transition_efficiency', 0.0)
            counter_freq = avg_props.get('counter_attack_frequency', 0.0)

            # Fallback from patterns
            if speed == 0.0 and efficiency == 0.0:
                patterns = pd_.get('patterns', [])
                speeds = [p.get('transition_speed', 0) for p in patterns if isinstance(p, dict)]
                efficiencies = [p.get('transition_efficiency', 0) for p in patterns if isinstance(p, dict)]
                if speeds:
                    speed = float(np.mean(speeds))
                if efficiencies:
                    efficiency = float(np.mean(efficiencies))

            weighted_speed += speed * weight
            weighted_efficiency += efficiency * weight
            weighted_counter_freq += counter_freq * weight

        if total_weight > 0:
            avg_speed = weighted_speed / total_weight
            avg_efficiency = weighted_efficiency / total_weight
        else:
            avg_speed = 0.0
            avg_efficiency = 0.0

        # Classification
        if avg_speed > 0.6 and avg_efficiency > 0.5:
            return "quick_vertical"
        elif avg_speed > 0.6 and avg_efficiency <= 0.5:
            return "fast_but_wasteful"
        elif avg_speed <= 0.4 and avg_efficiency > 0.5:
            return "controlled_transition"
        elif avg_speed <= 0.4:
            return "slow_buildup"
        else:
            return "balanced_transition"

    def _identify_set_piece_specialty(self, opponent_dna: TacticalDNA) -> str:
        """
        Analyze set piece genes and identify the type with the highest effectiveness.

        Looks at each set piece gene's patterns to determine the dominant set piece
        type (corners, free kicks, penalties, throw-ins) by effectiveness.
        """
        set_piece_genes = self._get_genes_by_type(opponent_dna, 'set_piece')
        if not set_piece_genes:
            return "no_set_piece_data"

        # Accumulate effectiveness by set piece sub-type
        type_effectiveness = defaultdict(list)

        for gene in set_piece_genes:
            pd_ = gene.pattern_data if isinstance(gene.pattern_data, dict) else {}
            patterns = pd_.get('patterns', [])

            for p in patterns:
                if not isinstance(p, dict):
                    continue
                # Try to identify the specific set piece type from each pattern's events
                # or directly from a type/sub_type field
                sp_type = p.get('set_piece_type', p.get('sub_type', None))
                if sp_type is None:
                    # Infer from the type field or other clues
                    sp_type = p.get('type', 'set_piece')

                effectiveness = p.get('set_piece_effectiveness',
                                      p.get('success_rate',
                                             p.get('conversion_rate', 0.0)))
                type_effectiveness[sp_type].append(effectiveness)

        if not type_effectiveness:
            # Fall back to overall gene effectiveness
            best_gene = max(set_piece_genes, key=lambda g: g.effectiveness)
            return best_gene.gene_id

        # Find the type with the highest average effectiveness
        best_type = None
        best_avg = -1.0
        for sp_type, effs in type_effectiveness.items():
            avg = float(np.mean(effs))
            if avg > best_avg:
                best_avg = avg
                best_type = sp_type

        # Map common identifiers to readable names
        type_map = {
            'corner': 'corner_kicks',
            'corner_kick': 'corner_kicks',
            'free_kick': 'free_kicks',
            'penalty': 'penalties',
            'throw_in': 'throw_ins',
            'set_piece': 'general_set_pieces',
        }
        return type_map.get(best_type, best_type if best_type else "general_set_pieces")

    # -------------------------------------------------------------------------
    # Opponent Adaptation Analysis
    # -------------------------------------------------------------------------
    def _analyze_opponent_adaptations(self, opponent_dna: TacticalDNA, match_history: List[Dict]) -> List[Dict[str, Any]]:
        """
        Analyze how the opponent adapts across different match contexts.

        Groups matches by context (home/away, winning/losing states, competition type)
        and identifies how the opponent's DNA expression changes across these contexts.
        """
        adaptations = []

        if len(match_history) < 2:
            return adaptations

        # Group matches by context dimensions
        context_groups = {
            'home_away': defaultdict(list),
            'match_state': defaultdict(list),
            'competition': defaultdict(list),
        }

        for match in match_history:
            # Home/away grouping
            if match.get('home', False):
                context_groups['home_away']['home'].append(match)
            else:
                context_groups['home_away']['away'].append(match)

            # Match state: determine from result
            result = match.get('result', '').lower()
            if result == 'win':
                context_groups['match_state']['winning'].append(match)
            elif result == 'loss':
                context_groups['match_state']['losing'].append(match)
            elif result == 'draw':
                context_groups['match_state']['drawing'].append(match)
            else:
                # Try to infer from goals
                gf = match.get('goals_scored', match.get('score_for', None))
                ga = match.get('goals_conceded', match.get('score_against', None))
                if gf is not None and ga is not None:
                    if gf > ga:
                        context_groups['match_state']['winning'].append(match)
                    elif gf < ga:
                        context_groups['match_state']['losing'].append(match)
                    else:
                        context_groups['match_state']['drawing'].append(match)

            # Competition type
            comp = match.get('competition', match.get('competition_type', 'unknown'))
            context_groups['competition'][comp].append(match)

        # For each context dimension, analyze how gene expression changes
        for dimension, groups in context_groups.items():
            if len(groups) < 2:
                continue

            # Compare groups pairwise
            group_names = list(groups.keys())
            for i in range(len(group_names)):
                for j in range(i + 1, len(group_names)):
                    name_a = group_names[i]
                    name_b = group_names[j]
                    matches_a = groups[name_a]
                    matches_b = groups[name_b]

                    if not matches_a or not matches_b:
                        continue

                    # Calculate average match quality for each group
                    quality_a = np.mean([self.dna_analyzer._get_match_result_quality(m) for m in matches_a])
                    quality_b = np.mean([self.dna_analyzer._get_match_result_quality(m) for m in matches_b])

                    # Analyze gene expression differences between contexts
                    gene_changes = self._compare_match_groups_gene_expression(
                        opponent_dna, matches_a, matches_b
                    )

                    if gene_changes:
                        adaptations.append({
                            'dimension': dimension,
                            'context_a': name_a,
                            'context_b': name_b,
                            'matches_a_count': len(matches_a),
                            'matches_b_count': len(matches_b),
                            'quality_a': float(quality_a),
                            'quality_b': float(quality_b),
                            'gene_expression_changes': gene_changes,
                            'adaptation_magnitude': float(np.mean([
                                abs(c['delta']) for c in gene_changes
                            ])) if gene_changes else 0.0,
                        })

        # Sort by adaptation magnitude descending
        adaptations.sort(key=lambda x: x.get('adaptation_magnitude', 0), reverse=True)
        return adaptations

    def _compare_match_groups_gene_expression(
        self,
        dna: TacticalDNA,
        matches_a: List[Dict],
        matches_b: List[Dict]
    ) -> List[Dict[str, Any]]:
        """
        Compare how genes are expressed (present/effective) across two groups of matches.
        Returns a list of genes with significant expression differences.
        """
        changes = []

        for gene_id, gene in dna.genes.items():
            # Check gene presence/effectiveness in each group
            presence_a = sum(1 for m in matches_a if self.dna_analyzer._gene_present_in_match(gene, m))
            presence_b = sum(1 for m in matches_b if self.dna_analyzer._gene_present_in_match(gene, m))

            freq_a = presence_a / len(matches_a) if matches_a else 0
            freq_b = presence_b / len(matches_b) if matches_b else 0

            delta = freq_b - freq_a
            if abs(delta) > 0.15:  # Significant difference threshold
                changes.append({
                    'gene_id': gene_id,
                    'gene_type': gene.gene_type,
                    'frequency_a': round(freq_a, 3),
                    'frequency_b': round(freq_b, 3),
                    'delta': round(delta, 3),
                    'direction': 'increased' if delta > 0 else 'decreased',
                })

        return changes

    # -------------------------------------------------------------------------
    # Vulnerability Matrix
    # -------------------------------------------------------------------------
    def _create_vulnerability_matrix(self, opponent_dna: TacticalDNA, match_history: List[Dict]) -> np.ndarray:
        """
        Create a vulnerability matrix for the opponent.

        For each gene, calculate a vulnerability score based on:
        - Low effectiveness = vulnerable
        - Low stability = exploitable (inconsistent)
        - High evolution rate = unpredictable (can be exploited before adaptation)

        The matrix is (n_genes x 3) where columns are:
        [vulnerability_score, exploitability_score, unpredictability_score]
        """
        gene_ids = list(opponent_dna.genes.keys())
        n_genes = len(gene_ids)
        if n_genes == 0:
            return np.array([])

        # Build matrix: rows = genes, cols = [vulnerability, exploitability, unpredictability]
        vulnerability_matrix = np.zeros((n_genes, 3))

        for i, gene_id in enumerate(gene_ids):
            gene = opponent_dna.genes[gene_id]

            # Vulnerability: inverse of effectiveness (low effectiveness = high vulnerability)
            vulnerability = 1.0 - gene.effectiveness
            vulnerability = float(np.clip(vulnerability, 0.0, 1.0))

            # Exploitability: inverse of stability (low stability = easy to exploit)
            exploitability = 1.0 - gene.stability
            exploitability = float(np.clip(exploitability, 0.0, 1.0))

            # Unpredictability: based on evolution rate (high evolution = hard to predict)
            # Normalize evolution rate to [0, 1] range
            unpredictability = min(1.0, gene.evolution_rate / 0.5) if gene.evolution_rate > 0 else 0.0

            # Boost vulnerability if the gene performs poorly in recent matches
            recent_matches = sorted(match_history, key=lambda m: m.get('date', ''), reverse=True)
            recent_subset = recent_matches[:min(5, len(recent_matches))]
            if recent_subset:
                recent_presence = sum(
                    1 for m in recent_subset
                    if self.dna_analyzer._gene_present_in_match(gene, m)
                )
                recent_freq = recent_presence / len(recent_subset)
                # If gene is used frequently but has low effectiveness, extra vulnerable
                if recent_freq > 0.5 and gene.effectiveness < 0.5:
                    vulnerability = min(1.0, vulnerability + 0.15)

            vulnerability_matrix[i] = [vulnerability, exploitability, unpredictability]

        return vulnerability_matrix

    # -------------------------------------------------------------------------
    # Opponent-Specific DNA
    # -------------------------------------------------------------------------
    def _analyze_opponent_specific_dna(self, team_id: str, opponent_id: str, match_data: List[Dict]) -> TacticalDNA:
        """
        Create a filtered version of the team's DNA using only matches against
        this specific opponent. Re-analyze gene frequencies and effectiveness
        from the opponent-specific match data.
        """
        base_dna = self.dna_analyzer.dna_storage.get(team_id)
        if not base_dna:
            raise ValueError(f"No base DNA found for team {team_id}")

        if not match_data:
            return base_dna

        # Re-analyze the team's DNA using only opponent-specific matches
        opponent_specific_dna = self.dna_analyzer.analyze_team_dna(
            f"{team_id}_vs_{opponent_id}", match_data
        )

        # Merge: keep the structure from base_dna but update frequencies and
        # effectiveness based on opponent-specific data
        adapted_genes = {}
        for gene_id, base_gene in base_dna.genes.items():
            # Check if this gene type appears in opponent-specific DNA
            matching_opp_genes = [
                g for g in opponent_specific_dna.genes.values()
                if g.gene_type == base_gene.gene_type
            ]

            if matching_opp_genes:
                # Find the closest matching gene by pattern similarity
                best_match = max(matching_opp_genes, key=lambda g: g.effectiveness)
                # Create adapted gene with blended properties
                adapted_gene = TacticalGene(
                    gene_id=gene_id,
                    gene_type=base_gene.gene_type,
                    pattern_data=best_match.pattern_data,
                    frequency=best_match.frequency,
                    effectiveness=best_match.effectiveness,
                    stability=best_match.stability,
                    evolution_rate=best_match.evolution_rate,
                    dependencies=base_gene.dependencies,
                    mutations=base_gene.mutations,
                    created_at=base_gene.created_at,
                    last_seen=best_match.last_seen,
                )
                adapted_genes[gene_id] = adapted_gene
            else:
                # Gene not expressed against this opponent -- mark with reduced frequency
                adapted_gene = TacticalGene(
                    gene_id=gene_id,
                    gene_type=base_gene.gene_type,
                    pattern_data=base_gene.pattern_data,
                    frequency=max(0, base_gene.frequency * 0.3),
                    effectiveness=base_gene.effectiveness * 0.5,
                    stability=base_gene.stability,
                    evolution_rate=base_gene.evolution_rate,
                    dependencies=base_gene.dependencies,
                    mutations=base_gene.mutations,
                    created_at=base_gene.created_at,
                    last_seen=base_gene.last_seen,
                )
                adapted_genes[gene_id] = adapted_gene

        # Also add any NEW genes that appear only in opponent-specific matches
        for gene_id, opp_gene in opponent_specific_dna.genes.items():
            existing_types = {g.gene_type for g in adapted_genes.values()}
            if opp_gene.gene_type not in existing_types or gene_id not in adapted_genes:
                adapted_genes[f"opp_specific_{gene_id}"] = opp_gene

        adapted_dna = TacticalDNA(
            team_id=team_id,
            team_name=base_dna.team_name,
            dna_version=f"{base_dna.dna_version}_vs_{opponent_id}",
            genes=adapted_genes,
            gene_interactions=base_dna.gene_interactions,
            evolutionary_timeline=opponent_specific_dna.evolutionary_timeline,
            dominant_traits=[gid for gid in adapted_genes if adapted_genes[gid].effectiveness > 0.6 and adapted_genes[gid].frequency > 0.5],
            recessive_traits=[gid for gid in adapted_genes if adapted_genes[gid].effectiveness < 0.4 or adapted_genes[gid].frequency < 0.3],
            mutation_history=opponent_specific_dna.mutation_history,
            compatibility_matrix=base_dna.compatibility_matrix,
        )

        return adapted_dna

    # -------------------------------------------------------------------------
    # Adaptation Strategy
    # -------------------------------------------------------------------------
    def _determine_adaptation_strategy(self, base_dna: TacticalDNA, adapted_dna: TacticalDNA) -> str:
        """
        Compare base vs adapted DNA to determine the adaptation strategy.

        - If more defensive genes activated/boosted -> "conservative"
        - If more pressing/attacking genes boosted -> "aggressive"
        - If new genes appear that weren't in base -> "innovative"
        - If changes are reactive (following opponent events) -> "reactive"
        """
        defensive_delta = 0.0
        attacking_delta = 0.0
        pressing_delta = 0.0
        new_gene_count = 0
        reactive_signals = 0
        total_changes = 0

        # Count new genes not present in base
        base_gene_ids = set(base_dna.genes.keys())
        adapted_gene_ids = set(adapted_dna.genes.keys())
        new_genes = adapted_gene_ids - base_gene_ids
        new_gene_count = len(new_genes)

        # Compare shared genes
        shared_genes = base_gene_ids & adapted_gene_ids
        for gene_id in shared_genes:
            base_gene = base_dna.genes[gene_id]
            adapted_gene = adapted_dna.genes[gene_id]

            eff_delta = adapted_gene.effectiveness - base_gene.effectiveness
            freq_delta = adapted_gene.frequency - base_gene.frequency

            if abs(eff_delta) > 0.05 or abs(freq_delta) > 0.1:
                total_changes += 1

            if base_gene.gene_type == 'defensive':
                defensive_delta += eff_delta + (freq_delta * 0.5)
            elif base_gene.gene_type == 'attacking':
                attacking_delta += eff_delta + (freq_delta * 0.5)
            elif base_gene.gene_type == 'pressing':
                pressing_delta += eff_delta + (freq_delta * 0.5)

            # Check for reactive signals: rapid evolution rate increase
            if adapted_gene.evolution_rate > base_gene.evolution_rate * 1.5:
                reactive_signals += 1

        # Decision logic
        if new_gene_count >= 2 and new_gene_count > total_changes * 0.3:
            return "innovative"

        if reactive_signals > total_changes * 0.4 and total_changes > 0:
            return "reactive"

        # Compare defensive vs attacking/pressing deltas
        aggressive_delta = attacking_delta + pressing_delta

        if defensive_delta > 0.3 and defensive_delta > aggressive_delta:
            return "conservative"
        elif aggressive_delta > 0.3 and aggressive_delta > defensive_delta:
            return "aggressive"
        elif defensive_delta > 0 and aggressive_delta > 0:
            return "reactive"  # Mixed changes suggest reactivity
        elif new_gene_count > 0:
            return "innovative"
        else:
            return "conservative"  # Default when changes are minimal

    # -------------------------------------------------------------------------
    # Adaptation Effectiveness
    # -------------------------------------------------------------------------
    def _calculate_adaptation_effectiveness(self, base_dna: TacticalDNA, adapted_dna: TacticalDNA, match_data: List[Dict]) -> float:
        """
        Calculate effectiveness of the adaptation by comparing match results
        with adaptation to the team's baseline performance.

        Looks at win rate improvement, goal difference improvement, and
        gene effectiveness improvement in adapted matches.
        """
        if not match_data:
            return 0.0

        # Calculate match quality in adapted matches (against this opponent)
        adapted_qualities = [self.dna_analyzer._get_match_result_quality(m) for m in match_data]
        avg_adapted_quality = float(np.mean(adapted_qualities))

        # Calculate baseline quality from base DNA's evolutionary timeline
        baseline_qualities = []
        for window in base_dna.evolutionary_timeline:
            adaptation_score = window.get('adaptation_score', 0.5)
            baseline_qualities.append(adaptation_score)

        avg_baseline_quality = float(np.mean(baseline_qualities)) if baseline_qualities else 0.5

        # Compare gene effectiveness between base and adapted
        shared_genes = set(base_dna.genes.keys()) & set(adapted_dna.genes.keys())
        if shared_genes:
            base_avg_eff = np.mean([base_dna.genes[gid].effectiveness for gid in shared_genes])
            adapted_avg_eff = np.mean([adapted_dna.genes[gid].effectiveness for gid in shared_genes])
            effectiveness_improvement = adapted_avg_eff - base_avg_eff
        else:
            effectiveness_improvement = 0.0

        # Calculate goal difference improvement from match data
        goal_diffs = []
        for match in match_data:
            gf = match.get('goals_scored', match.get('score_for', 0))
            ga = match.get('goals_conceded', match.get('score_against', 0))
            if gf is not None and ga is not None:
                goal_diffs.append(gf - ga)
        avg_goal_diff = float(np.mean(goal_diffs)) if goal_diffs else 0.0

        # Combine signals into overall effectiveness
        # Match quality improvement (weighted 40%)
        quality_improvement = avg_adapted_quality - avg_baseline_quality

        # Gene effectiveness improvement (weighted 30%)
        gene_improvement = float(effectiveness_improvement)

        # Goal difference factor (weighted 30%) - normalize to [-1, 1]
        goal_diff_factor = float(np.clip(avg_goal_diff / 3.0, -1.0, 1.0))

        # Overall effectiveness normalized to [0, 1]
        raw_effectiveness = (
            quality_improvement * 0.4 +
            gene_improvement * 0.3 +
            goal_diff_factor * 0.3
        )

        # Map from [-1, 1] to [0, 1]
        effectiveness = float(np.clip((raw_effectiveness + 1.0) / 2.0, 0.0, 1.0))

        return effectiveness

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

                if abs(base_gene.frequency - adapted_gene.frequency) > 0.15:
                    changes.append({
                        'gene_id': gene_id,
                        'change_type': 'frequency',
                        'base_value': base_gene.frequency,
                        'adapted_value': adapted_gene.frequency,
                        'change_magnitude': abs(base_gene.frequency - adapted_gene.frequency)
                    })

                if abs(base_gene.stability - adapted_gene.stability) > 0.2:
                    changes.append({
                        'gene_id': gene_id,
                        'change_type': 'stability',
                        'base_value': base_gene.stability,
                        'adapted_value': adapted_gene.stability,
                        'change_magnitude': abs(base_gene.stability - adapted_gene.stability)
                    })

        # Identify genes present in adapted but not in base (new patterns)
        for gene_id in adapted_dna.genes:
            if gene_id not in base_dna.genes:
                adapted_gene = adapted_dna.genes[gene_id]
                changes.append({
                    'gene_id': gene_id,
                    'change_type': 'new_gene',
                    'base_value': 0.0,
                    'adapted_value': adapted_gene.effectiveness,
                    'change_magnitude': adapted_gene.effectiveness,
                    'gene_type': adapted_gene.gene_type,
                })

        # Sort by magnitude
        changes.sort(key=lambda c: c['change_magnitude'], reverse=True)
        return changes

    def _calculate_success_rate(self, match_data: List[Dict]) -> float:
        """Calculate success rate in matches against this opponent"""
        if not match_data:
            return 0.0

        successful_matches = 0
        total_matches = len(match_data)

        for match in match_data:
            # Check explicit success flag
            if match.get('success', False):
                successful_matches += 1
                continue
            # Check result
            result = match.get('result', '').lower()
            if result == 'win':
                successful_matches += 1
            elif result == 'draw':
                successful_matches += 0.5
            else:
                # Try goals
                gf = match.get('goals_scored', match.get('score_for', None))
                ga = match.get('goals_conceded', match.get('score_against', None))
                if gf is not None and ga is not None:
                    if gf > ga:
                        successful_matches += 1
                    elif gf == ga:
                        successful_matches += 0.5

        return successful_matches / total_matches if total_matches > 0 else 0.0

    def _extract_match_context(self, match_data: List[Dict]) -> Dict[str, Any]:
        """Extract context from match data"""
        if not match_data:
            return {'total_matches': 0}

        context = {
            'total_matches': len(match_data),
            'home_advantage': sum(1 for m in match_data if m.get('home', False)) / len(match_data),
            'average_match_duration': float(np.mean([m.get('duration', 90) for m in match_data])),
            'competition_level': match_data[0].get('competition', 'unknown') if match_data else 'unknown'
        }

        return context

    # -------------------------------------------------------------------------
    # Compatibility Score
    # -------------------------------------------------------------------------
    def _calculate_compatibility_score(self, team1_dna: TacticalDNA, team2_dna: TacticalDNA) -> float:
        """
        Calculate compatibility score between two teams using cosine similarity
        between their gene effectiveness vectors.

        High similarity means teams are evenly matched (similar tactical profiles).
        Low similarity means one team may dominate.
        """
        # Build effectiveness vectors for each gene type
        gene_types = set()
        for g in team1_dna.genes.values():
            gene_types.add(g.gene_type)
        for g in team2_dna.genes.values():
            gene_types.add(g.gene_type)

        if not gene_types:
            return 0.5

        # For each gene type, compute a representative effectiveness and frequency
        team1_vector = []
        team2_vector = []

        for gt in sorted(gene_types):
            # Team 1: best gene of this type
            t1_genes = [g for g in team1_dna.genes.values() if g.gene_type == gt]
            t2_genes = [g for g in team2_dna.genes.values() if g.gene_type == gt]

            t1_eff = max([g.effectiveness for g in t1_genes]) if t1_genes else 0.0
            t1_freq = max([g.frequency for g in t1_genes]) if t1_genes else 0.0
            t2_eff = max([g.effectiveness for g in t2_genes]) if t2_genes else 0.0
            t2_freq = max([g.frequency for g in t2_genes]) if t2_genes else 0.0

            # Combine effectiveness and frequency into a single strength metric
            team1_vector.extend([t1_eff, t1_freq])
            team2_vector.extend([t2_eff, t2_freq])

        v1 = np.array(team1_vector, dtype=float).reshape(1, -1)
        v2 = np.array(team2_vector, dtype=float).reshape(1, -1)

        norm1 = np.linalg.norm(v1)
        norm2 = np.linalg.norm(v2)

        if norm1 == 0 or norm2 == 0:
            return 0.5

        similarity = cosine_similarity(v1, v2)[0][0]

        # Compatibility score: 1.0 = identical profiles, 0.0 = completely different
        return float(np.clip(similarity, 0.0, 1.0))

    # -------------------------------------------------------------------------
    # Dominant Matchups
    # -------------------------------------------------------------------------
    def _identify_dominant_matchups(self, team1_dna: TacticalDNA, team2_dna: TacticalDNA) -> List[Tuple[str, str]]:
        """
        For each gene pair (one from each team), calculate which dominates
        based on effectiveness * frequency. Return top matchups sorted by
        dominance strength.
        """
        matchups = []

        for g1_id, g1 in team1_dna.genes.items():
            for g2_id, g2 in team2_dna.genes.items():
                # Only compare genes that would interact in a match
                # (e.g., attacking vs defensive, pressing vs transition)
                if not self._genes_interact(g1, g2):
                    continue

                g1_strength = g1.effectiveness * (g1.frequency if g1.frequency <= 1.0 else min(g1.frequency / 10.0, 1.0))
                g2_strength = g2.effectiveness * (g2.frequency if g2.frequency <= 1.0 else min(g2.frequency / 10.0, 1.0))

                dominance = abs(g1_strength - g2_strength)
                if dominance > 0.1:  # Significant dominance threshold
                    if g1_strength > g2_strength:
                        matchups.append((g1_id, g2_id, dominance, 'team1'))
                    else:
                        matchups.append((g1_id, g2_id, dominance, 'team2'))

        # Sort by dominance strength descending
        matchups.sort(key=lambda x: x[2], reverse=True)

        # Return top matchups as (team1_gene, team2_gene) tuples
        return [(m[0], m[1]) for m in matchups[:10]]

    def _genes_interact(self, gene1: TacticalGene, gene2: TacticalGene) -> bool:
        """
        Determine if two genes from opposing teams would interact during a match.
        Interaction pairs: attacking vs defensive, pressing vs transition,
        formation vs formation, set_piece vs defensive, etc.
        """
        interaction_pairs = {
            ('attacking', 'defensive'),
            ('defensive', 'attacking'),
            ('pressing', 'transition'),
            ('transition', 'pressing'),
            ('formation', 'formation'),
            ('set_piece', 'defensive'),
            ('defensive', 'set_piece'),
            ('pressing', 'attacking'),
            ('attacking', 'pressing'),
            ('set_piece', 'set_piece'),
        }
        return (gene1.gene_type, gene2.gene_type) in interaction_pairs

    # -------------------------------------------------------------------------
    # Tactical Advantages
    # -------------------------------------------------------------------------
    def _analyze_tactical_advantages(self, team1_dna: TacticalDNA, team2_dna: TacticalDNA) -> Dict[str, List[str]]:
        """
        For each gene type, compare the teams' best genes. The team with
        stronger genes in that type has an advantage in that tactical area.
        """
        advantages = {
            team1_dna.team_id: [],
            team2_dna.team_id: []
        }

        # Collect all gene types
        all_types = set()
        for g in team1_dna.genes.values():
            all_types.add(g.gene_type)
        for g in team2_dna.genes.values():
            all_types.add(g.gene_type)

        for gene_type in sorted(all_types):
            t1_genes = [g for g in team1_dna.genes.values() if g.gene_type == gene_type]
            t2_genes = [g for g in team2_dna.genes.values() if g.gene_type == gene_type]

            # Calculate aggregate strength for each team in this gene type
            t1_strength = self._calculate_type_strength(t1_genes)
            t2_strength = self._calculate_type_strength(t2_genes)

            diff = t1_strength - t2_strength

            if diff > 0.1:
                advantages[team1_dna.team_id].append(
                    f"{gene_type} (strength: {t1_strength:.2f} vs {t2_strength:.2f})"
                )
            elif diff < -0.1:
                advantages[team2_dna.team_id].append(
                    f"{gene_type} (strength: {t2_strength:.2f} vs {t1_strength:.2f})"
                )

        return advantages

    def _calculate_type_strength(self, genes: List[TacticalGene]) -> float:
        """Calculate aggregate tactical strength for a list of genes of the same type."""
        if not genes:
            return 0.0

        # Weighted average: weight by frequency (normalized)
        total_weight = 0.0
        weighted_effectiveness = 0.0

        for gene in genes:
            freq = gene.frequency if gene.frequency <= 1.0 else min(gene.frequency / 10.0, 1.0)
            weight = freq * gene.stability  # Stable, frequently used genes matter more
            total_weight += weight
            weighted_effectiveness += gene.effectiveness * weight

        if total_weight == 0:
            return float(np.mean([g.effectiveness for g in genes]))

        return weighted_effectiveness / total_weight

    # -------------------------------------------------------------------------
    # Predict Matchup Outcome
    # -------------------------------------------------------------------------
    def _predict_matchup_outcome(self, team1_dna: TacticalDNA, team2_dna: TacticalDNA, tactical_advantages: Dict[str, List[str]]) -> Tuple[str, float]:
        """
        Predict matchup outcome based on gene-by-gene comparison.

        If team1 has dominant attacking genes AND team2 has weak defensive genes,
        team1 has an advantage. Confidence is calculated from the strength of
        the mismatch.
        """
        t1_id = team1_dna.team_id
        t2_id = team2_dna.team_id

        t1_advantages = len(tactical_advantages.get(t1_id, []))
        t2_advantages = len(tactical_advantages.get(t2_id, []))

        # Also do a gene-by-gene strength comparison
        t1_total_strength = 0.0
        t2_total_strength = 0.0
        comparison_count = 0

        # Compare interacting gene types
        interaction_map = {
            'attacking': 'defensive',
            'pressing': 'transition',
            'set_piece': 'defensive',
        }

        for t1_type, t2_counter_type in interaction_map.items():
            t1_genes = [g for g in team1_dna.genes.values() if g.gene_type == t1_type]
            t2_counter_genes = [g for g in team2_dna.genes.values() if g.gene_type == t2_counter_type]

            if t1_genes and t2_counter_genes:
                t1_eff = self._calculate_type_strength(t1_genes)
                t2_eff = self._calculate_type_strength(t2_counter_genes)
                t1_total_strength += t1_eff
                t2_total_strength += t2_eff
                comparison_count += 1

            # Reverse: team2 attacking vs team1 defending
            t2_genes = [g for g in team2_dna.genes.values() if g.gene_type == t1_type]
            t1_counter_genes = [g for g in team1_dna.genes.values() if g.gene_type == t2_counter_type]

            if t2_genes and t1_counter_genes:
                t2_eff = self._calculate_type_strength(t2_genes)
                t1_eff = self._calculate_type_strength(t1_counter_genes)
                t2_total_strength += t2_eff
                t1_total_strength += t1_eff
                comparison_count += 1

        # Combine advantage count and strength comparison
        if comparison_count > 0:
            strength_diff = (t1_total_strength - t2_total_strength) / comparison_count
        else:
            strength_diff = 0.0

        advantage_diff = t1_advantages - t2_advantages

        # Combined score: positive = team1 advantage, negative = team2 advantage
        combined = strength_diff * 0.6 + (advantage_diff * 0.1) * 0.4

        # Calculate confidence based on how strong the mismatch is
        confidence = min(0.95, abs(combined) * 2 + 0.3)

        if combined > 0.05:
            return "team1_advantage", confidence
        elif combined < -0.05:
            return "team2_advantage", confidence
        else:
            # Very close -- low confidence
            return "balanced", max(0.3, confidence * 0.7)

    # -------------------------------------------------------------------------
    # Performance Prediction
    # -------------------------------------------------------------------------
    def _generate_performance_prediction(self, team_id: str, opponent_id: str, compatibility: TacticalCompatibility, adaptive_response: Optional[AdaptiveResponse], match_context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate a detailed performance prediction combining compatibility score,
        adaptive response analysis, and tactical advantages.
        """
        # Base prediction from compatibility
        predicted_outcome = compatibility.predicted_outcome
        base_confidence = compatibility.confidence

        # Gather team and opponent DNA
        team_dna = self.dna_analyzer.dna_storage.get(team_id)
        opponent_dna = self.dna_analyzer.dna_storage.get(opponent_id)

        # --- Key Factors ---
        key_factors = []

        # From dominant matchups: which gene matchups matter most
        for g1_id, g2_id in compatibility.dominant_matchups[:5]:
            g1 = team_dna.genes.get(g1_id) if team_dna else None
            g2 = opponent_dna.genes.get(g2_id) if opponent_dna else None
            if g1 and g2:
                key_factors.append({
                    'matchup': f"{g1.gene_type}({g1_id}) vs {g2.gene_type}({g2_id})",
                    'team_strength': round(g1.effectiveness, 3),
                    'opponent_strength': round(g2.effectiveness, 3),
                    'impact': 'high' if abs(g1.effectiveness - g2.effectiveness) > 0.3 else 'moderate',
                })

        # From tactical advantages
        team_advantages = compatibility.tactical_advantages.get(team_id, [])
        opponent_advantages = compatibility.tactical_advantages.get(opponent_id, [])

        for adv in team_advantages:
            key_factors.append({
                'factor': f"Team advantage in {adv}",
                'type': 'team_strength',
                'impact': 'positive',
            })

        # --- Recommendations ---
        recommendations = []

        # If we have adaptive response, factor that in
        adaptation_bonus = 0.0
        if adaptive_response:
            if adaptive_response.adaptation_effectiveness > 0.6:
                recommendations.append({
                    'type': 'continue_adaptation',
                    'description': f"Continue with '{adaptive_response.adaptation_strategy}' strategy (effectiveness: {adaptive_response.adaptation_effectiveness:.2f})",
                    'priority': 'high',
                })
                adaptation_bonus = (adaptive_response.adaptation_effectiveness - 0.5) * 0.2
            elif adaptive_response.adaptation_effectiveness < 0.4:
                recommendations.append({
                    'type': 'change_adaptation',
                    'description': f"Current '{adaptive_response.adaptation_strategy}' strategy is underperforming ({adaptive_response.adaptation_effectiveness:.2f}). Consider a different approach.",
                    'priority': 'high',
                })
                adaptation_bonus = -0.1

            # Recommend based on key changes
            for change in adaptive_response.key_changes[:3]:
                if change.get('change_type') == 'new_gene':
                    recommendations.append({
                        'type': 'exploit_new_pattern',
                        'description': f"New {change.get('gene_type', 'tactical')} pattern emerged (gene: {change['gene_id']}). Consider leveraging this.",
                        'priority': 'medium',
                    })

        # Recommend exploiting opponent weaknesses
        opponent_profile = self.opponent_profiles.get(opponent_id)
        if opponent_profile:
            for weakness in opponent_profile.weaknesses[:3]:
                recommendations.append({
                    'type': 'exploit_weakness',
                    'description': f"Target opponent weakness: {weakness}",
                    'priority': 'high',
                })

        # Recommend formation/pressing adjustments based on advantages
        if team_advantages:
            for adv in team_advantages[:2]:
                recommendations.append({
                    'type': 'leverage_advantage',
                    'description': f"Emphasize tactical advantage in {adv}",
                    'priority': 'medium',
                })

        if opponent_advantages:
            for adv in opponent_advantages[:2]:
                recommendations.append({
                    'type': 'mitigate_disadvantage',
                    'description': f"Prepare to counter opponent strength in {adv}",
                    'priority': 'medium',
                })

        # --- Risk Factors ---
        risk_factors = []

        for adv in opponent_advantages:
            risk_factors.append({
                'risk': f"Opponent strong in {adv}",
                'severity': 'high',
            })

        # If the opponent adapts well historically
        if opponent_profile and opponent_profile.adaptation_patterns:
            high_adaptation = [a for a in opponent_profile.adaptation_patterns if a.get('adaptation_magnitude', 0) > 0.3]
            if high_adaptation:
                risk_factors.append({
                    'risk': f"Opponent shows high tactical adaptability ({len(high_adaptation)} significant adaptation patterns detected)",
                    'severity': 'medium',
                })

        # Context-based risks
        home_advantage = match_context.get('home', match_context.get('home_advantage', None))
        if home_advantage is False or home_advantage == 0:
            risk_factors.append({
                'risk': "Playing away from home",
                'severity': 'low',
            })

        # --- Adjust confidence based on adaptive response and context ---
        adjusted_confidence = base_confidence + adaptation_bonus
        adjusted_confidence = float(np.clip(adjusted_confidence, 0.1, 0.95))

        prediction = {
            'team_id': team_id,
            'opponent_id': opponent_id,
            'predicted_outcome': predicted_outcome,
            'confidence': adjusted_confidence,
            'compatibility_score': compatibility.compatibility_score,
            'key_factors': key_factors,
            'recommendations': recommendations,
            'risk_factors': risk_factors,
            'adaptation_impact': {
                'strategy': adaptive_response.adaptation_strategy if adaptive_response else 'none',
                'effectiveness': adaptive_response.adaptation_effectiveness if adaptive_response else 0.0,
                'success_rate': adaptive_response.success_rate if adaptive_response else 0.0,
            },
        }

        return prediction

    def _get_opponent_name(self, opponent_id: str) -> str:
        """Get opponent name from ID"""
        return f"Opponent_{opponent_id}"


# =============================================================================
# Helper Classes
# =============================================================================

class AdaptationAnalyzer:
    """
    Analyzes tactical adaptations across multiple adaptive responses to find
    patterns in which strategies work best, how often teams adapt, and the
    correlation between adaptation and success.
    """

    def analyze_adaptation_patterns(self, adaptive_responses: List[AdaptiveResponse]) -> Dict[str, Any]:
        """
        Analyze patterns in tactical adaptations.

        Examines which adaptation strategies are most effective historically,
        the correlation between adaptation and match success, and adaptation frequency.
        """
        if not adaptive_responses:
            return {
                'most_effective_strategy': 'unknown',
                'adaptation_frequency': 0.0,
                'success_correlation': 0.0,
                'strategy_breakdown': {},
                'effectiveness_trend': [],
            }

        # Group by adaptation strategy
        strategy_groups = defaultdict(list)
        for resp in adaptive_responses:
            strategy_groups[resp.adaptation_strategy].append(resp)

        # Calculate effectiveness per strategy
        strategy_effectiveness = {}
        for strategy, responses in strategy_groups.items():
            avg_effectiveness = float(np.mean([r.adaptation_effectiveness for r in responses]))
            avg_success_rate = float(np.mean([r.success_rate for r in responses]))
            strategy_effectiveness[strategy] = {
                'count': len(responses),
                'avg_effectiveness': round(avg_effectiveness, 3),
                'avg_success_rate': round(avg_success_rate, 3),
                'combined_score': round((avg_effectiveness * 0.5 + avg_success_rate * 0.5), 3),
            }

        # Find most effective strategy
        best_strategy = max(
            strategy_effectiveness.items(),
            key=lambda x: x[1]['combined_score']
        )

        # Calculate adaptation frequency: how often the team adapts at all
        # (non-trivial changes from base DNA)
        adapted_count = sum(
            1 for r in adaptive_responses
            if len(r.key_changes) > 0
        )
        adaptation_frequency = adapted_count / len(adaptive_responses) if adaptive_responses else 0.0

        # Calculate correlation between adaptation effectiveness and success rate
        if len(adaptive_responses) >= 2:
            effectivenesses = [r.adaptation_effectiveness for r in adaptive_responses]
            success_rates = [r.success_rate for r in adaptive_responses]
            # Use numpy corrcoef for correlation
            if np.std(effectivenesses) > 0 and np.std(success_rates) > 0:
                correlation = float(np.corrcoef(effectivenesses, success_rates)[0, 1])
            else:
                correlation = 0.0
        else:
            correlation = 0.0

        # Effectiveness trend over time (chronological order)
        sorted_responses = sorted(
            adaptive_responses,
            key=lambda r: r.match_context.get('total_matches', 0)
        )
        effectiveness_trend = [
            {
                'opponent_id': r.opponent_id,
                'strategy': r.adaptation_strategy,
                'effectiveness': round(r.adaptation_effectiveness, 3),
                'success_rate': round(r.success_rate, 3),
            }
            for r in sorted_responses
        ]

        return {
            'most_effective_strategy': best_strategy[0],
            'adaptation_frequency': round(adaptation_frequency, 3),
            'success_correlation': round(correlation, 3),
            'strategy_breakdown': strategy_effectiveness,
            'effectiveness_trend': effectiveness_trend,
            'total_adaptations_analyzed': len(adaptive_responses),
        }


class CompatibilityAnalyzer:
    """
    Analyzes tactical compatibility patterns across multiple matchups to
    identify which types of teams are most/least compatible with each other.
    """

    def analyze_compatibility_patterns(self, compatibility_data: List[TacticalCompatibility]) -> Dict[str, Any]:
        """
        Analyze patterns in tactical compatibility across multiple team pairings.

        Finds average compatibility, distribution shape, correlation between
        compatibility and actual outcomes, and identifies archetypal matchup patterns.
        """
        if not compatibility_data:
            return {
                'average_compatibility': 0.0,
                'compatibility_distribution': 'insufficient_data',
                'outcome_correlation': 0.0,
                'high_compatibility_pairs': [],
                'low_compatibility_pairs': [],
            }

        scores = [c.compatibility_score for c in compatibility_data]
        avg_compatibility = float(np.mean(scores))
        std_compatibility = float(np.std(scores))

        # Determine distribution shape
        if len(scores) >= 5:
            skewness = float(np.mean(((np.array(scores) - avg_compatibility) / max(std_compatibility, 0.001)) ** 3))
            if abs(skewness) < 0.5:
                distribution = 'normal'
            elif skewness > 0.5:
                distribution = 'right_skewed'  # Most matchups are low-compatibility
            else:
                distribution = 'left_skewed'  # Most matchups are high-compatibility
        else:
            distribution = 'insufficient_data'

        # Correlation between compatibility score and outcome
        # Map outcomes to numeric: team1_advantage=1, balanced=0.5, team2_advantage=0
        outcome_map = {'team1_advantage': 1.0, 'balanced': 0.5, 'team2_advantage': 0.0}
        outcome_scores = [outcome_map.get(c.predicted_outcome, 0.5) for c in compatibility_data]

        if len(scores) >= 2 and np.std(scores) > 0 and np.std(outcome_scores) > 0:
            outcome_correlation = float(np.corrcoef(scores, outcome_scores)[0, 1])
        else:
            outcome_correlation = 0.0

        # Find high and low compatibility pairs
        sorted_by_compat = sorted(compatibility_data, key=lambda c: c.compatibility_score, reverse=True)

        high_pairs = [
            {
                'team1': c.team1_id,
                'team2': c.team2_id,
                'score': round(c.compatibility_score, 3),
                'outcome': c.predicted_outcome,
            }
            for c in sorted_by_compat[:5]
        ]
        low_pairs = [
            {
                'team1': c.team1_id,
                'team2': c.team2_id,
                'score': round(c.compatibility_score, 3),
                'outcome': c.predicted_outcome,
            }
            for c in sorted_by_compat[-5:]
        ]

        # Identify which tactical advantage types appear most often
        advantage_type_counts = defaultdict(int)
        for c in compatibility_data:
            for team_id, advs in c.tactical_advantages.items():
                for adv in advs:
                    # Extract the gene type from the advantage string
                    gene_type = adv.split('(')[0].strip() if '(' in adv else adv
                    advantage_type_counts[gene_type] += 1

        most_decisive_types = sorted(
            advantage_type_counts.items(),
            key=lambda x: x[1], reverse=True
        )[:5]

        return {
            'average_compatibility': round(avg_compatibility, 3),
            'std_compatibility': round(std_compatibility, 3),
            'compatibility_distribution': distribution,
            'outcome_correlation': round(outcome_correlation, 3),
            'high_compatibility_pairs': high_pairs,
            'low_compatibility_pairs': low_pairs,
            'most_decisive_tactical_types': [
                {'type': t, 'count': c} for t, c in most_decisive_types
            ],
            'total_matchups_analyzed': len(compatibility_data),
        }


class CounterStrategyGenerator:
    """
    Generates counter-strategies based on opponent analysis.

    For each opponent weakness, generates specific tactical counters.
    """

    def generate_strategies(self, team_dna: TacticalDNA, opponent_profile: OpponentProfile) -> Dict[str, Any]:
        """
        Generate counter-strategies based on the team's DNA and the opponent's profile.

        Analyzes opponent weaknesses and vulnerability matrix to recommend
        formation adjustments, pressing modifications, attacking variations,
        defensive adaptations, and set piece strategies.
        """
        strategies = {
            'formation_adjustments': [],
            'pressing_modifications': [],
            'attacking_variations': [],
            'defensive_adaptations': [],
            'set_piece_strategies': [],
            'priority_targets': [],
        }

        opponent_dna = opponent_profile.tactical_dna
        opponent_signature = opponent_profile.tactical_signature
        vulnerability_matrix = opponent_profile.vulnerability_matrix

        # Build a quick lookup of opponent gene vulnerabilities
        gene_ids = list(opponent_dna.genes.keys())
        gene_vulnerabilities = {}
        if vulnerability_matrix.size > 0 and len(vulnerability_matrix.shape) == 2:
            for i, gene_id in enumerate(gene_ids):
                if i < vulnerability_matrix.shape[0]:
                    vuln_score = float(vulnerability_matrix[i, 0])  # vulnerability column
                    exploit_score = float(vulnerability_matrix[i, 1]) if vulnerability_matrix.shape[1] > 1 else 0.0
                    gene_vulnerabilities[gene_id] = {
                        'vulnerability': vuln_score,
                        'exploitability': exploit_score,
                        'gene': opponent_dna.genes[gene_id],
                    }

        # --- Formation Adjustments ---
        opp_formation = opponent_signature.get('dominant_formation', 'unknown')
        opp_defensive = opponent_signature.get('defensive_approach', 'unknown')

        # If opponent plays low block, recommend formations with wing play
        if opp_defensive == 'low_block':
            strategies['formation_adjustments'].append({
                'recommendation': 'Use wide formations (e.g., 4-3-3, 3-4-3) to stretch the low block',
                'reason': f"Opponent uses low_block defense with formation {opp_formation}",
                'priority': 'high',
            })
            strategies['formation_adjustments'].append({
                'recommendation': 'Deploy attacking full-backs to create overloads on the flanks',
                'reason': 'Width is key to breaking down compact defensive blocks',
                'priority': 'medium',
            })
        elif opp_defensive == 'high_line_press':
            strategies['formation_adjustments'].append({
                'recommendation': 'Use formations with fast forwards and direct passing options (e.g., 4-4-2 or 4-2-3-1)',
                'reason': f"Opponent presses high, leaving space behind the defensive line",
                'priority': 'high',
            })
        elif opp_defensive == 'man_oriented':
            strategies['formation_adjustments'].append({
                'recommendation': 'Use positional rotations and false 9 to disrupt man-marking assignments',
                'reason': 'Man-oriented defense is vulnerable to positional interchanges',
                'priority': 'high',
            })

        # Check team's own formation genes for adjustments
        team_formation_genes = [g for g in team_dna.genes.values() if g.gene_type == 'formation']
        if team_formation_genes:
            best_formation = max(team_formation_genes, key=lambda g: g.effectiveness)
            strategies['formation_adjustments'].append({
                'recommendation': f"Start with your strongest formation pattern ({best_formation.gene_id}, effectiveness: {best_formation.effectiveness:.2f})",
                'reason': 'Maximize base tactical effectiveness',
                'priority': 'medium',
            })

        # --- Pressing Modifications ---
        opp_transition = opponent_signature.get('transition_style', 'unknown')
        opp_pressing = opponent_signature.get('pressing_style', 'unknown')

        if opp_transition in ('slow_buildup', 'controlled_transition'):
            strategies['pressing_modifications'].append({
                'recommendation': 'Apply high press immediately after losing possession',
                'reason': f"Opponent's transition style is '{opp_transition}', making them vulnerable to immediate pressure",
                'priority': 'high',
            })
        elif opp_transition in ('quick_vertical', 'fast_but_wasteful'):
            strategies['pressing_modifications'].append({
                'recommendation': 'Use mid-block pressing traps rather than high press',
                'reason': f"Opponent transitions quickly ({opp_transition}); high pressing could be bypassed",
                'priority': 'high',
            })
            strategies['pressing_modifications'].append({
                'recommendation': 'Focus pressing on cutting passing lanes rather than pressing the ball carrier',
                'reason': 'Prevent quick vertical passes that bypass the press',
                'priority': 'medium',
            })

        # If opponent has weak pressing genes, recommend keeping possession
        opp_pressing_genes = [g for g in opponent_dna.genes.values() if g.gene_type == 'pressing']
        if opp_pressing_genes:
            avg_opp_press_eff = np.mean([g.effectiveness for g in opp_pressing_genes])
            if avg_opp_press_eff < 0.4:
                strategies['pressing_modifications'].append({
                    'recommendation': 'Maintain high possession to exploit opponent weak pressing',
                    'reason': f"Opponent pressing effectiveness is low ({avg_opp_press_eff:.2f})",
                    'priority': 'medium',
                })

        # --- Attacking Variations ---
        opp_attack_pref = opponent_signature.get('attacking_preference', 'unknown')

        # Target opponent's defensive weaknesses
        opp_defensive_genes = [g for g in opponent_dna.genes.values() if g.gene_type == 'defensive']
        if opp_defensive_genes:
            weakest_defensive = min(opp_defensive_genes, key=lambda g: g.effectiveness)
            if weakest_defensive.effectiveness < 0.5:
                strategies['attacking_variations'].append({
                    'recommendation': f"Target opponent's weakest defensive pattern ({weakest_defensive.gene_id}, effectiveness: {weakest_defensive.effectiveness:.2f})",
                    'reason': 'Low defensive effectiveness indicates exploitable weakness',
                    'priority': 'high',
                })

        # If opponent has wide defensive weakness
        for weakness in opponent_profile.weaknesses:
            if 'defensive' in weakness.lower():
                strategies['attacking_variations'].append({
                    'recommendation': f"Exploit identified weakness: {weakness}",
                    'reason': 'Directly target known opponent vulnerability',
                    'priority': 'high',
                })

        # Use team's strongest attacking patterns
        team_attacking_genes = [g for g in team_dna.genes.values() if g.gene_type == 'attacking']
        if team_attacking_genes:
            best_attack = max(team_attacking_genes, key=lambda g: g.effectiveness)
            strategies['attacking_variations'].append({
                'recommendation': f"Emphasize strongest attacking pattern ({best_attack.gene_id}, effectiveness: {best_attack.effectiveness:.2f})",
                'reason': 'Play to your tactical strengths',
                'priority': 'medium',
            })

        # Check vulnerability matrix for highly vulnerable genes
        for gene_id, vuln_info in gene_vulnerabilities.items():
            if vuln_info['vulnerability'] > 0.6 and vuln_info['gene'].gene_type == 'defensive':
                strategies['attacking_variations'].append({
                    'recommendation': f"Attack through area covered by vulnerable gene {gene_id} (vulnerability: {vuln_info['vulnerability']:.2f})",
                    'reason': f"Gene has low effectiveness ({vuln_info['gene'].effectiveness:.2f}) and is exploitable",
                    'priority': 'high',
                })
                break  # Limit to most vulnerable

        # --- Defensive Adaptations ---
        # If opponent has strong attacking genes, prepare defensively
        opp_attacking_genes = [g for g in opponent_dna.genes.values() if g.gene_type == 'attacking']
        if opp_attacking_genes:
            strongest_attack = max(opp_attacking_genes, key=lambda g: g.effectiveness)
            if strongest_attack.effectiveness > 0.6:
                strategies['defensive_adaptations'].append({
                    'recommendation': f"Prepare for opponent's strongest attack pattern ({strongest_attack.gene_id}, effectiveness: {strongest_attack.effectiveness:.2f})",
                    'reason': 'Neutralize primary attacking threat',
                    'priority': 'high',
                })

        if opp_attack_pref == 'wing_play':
            strategies['defensive_adaptations'].append({
                'recommendation': 'Ensure compact wide defense with disciplined full-backs',
                'reason': "Opponent favors wing play; restrict wide areas",
                'priority': 'high',
            })
        elif opp_attack_pref == 'counter_attacking':
            strategies['defensive_adaptations'].append({
                'recommendation': 'Maintain a higher defensive line but with cover defender to prevent through-balls',
                'reason': 'Counter opponent counter-attacks by limiting space behind the defense',
                'priority': 'high',
            })
        elif opp_attack_pref == 'possession_based':
            strategies['defensive_adaptations'].append({
                'recommendation': 'Use coordinated pressing triggers and compact shape to limit passing options',
                'reason': 'Disrupt possession-based play by reducing time on ball',
                'priority': 'medium',
            })

        # Protect against opponent's set piece strength
        opp_set_piece = opponent_signature.get('set_piece_specialty', 'unknown')
        if opp_set_piece != 'no_set_piece_data':
            strategies['defensive_adaptations'].append({
                'recommendation': f"Prepare set piece defense specifically for opponent's {opp_set_piece}",
                'reason': f"Opponent's set piece specialty is {opp_set_piece}",
                'priority': 'medium',
            })

        # --- Set Piece Strategies ---
        # Use our strongest set piece patterns against their weaknesses
        team_set_piece_genes = [g for g in team_dna.genes.values() if g.gene_type == 'set_piece']
        if team_set_piece_genes:
            best_sp = max(team_set_piece_genes, key=lambda g: g.effectiveness)
            strategies['set_piece_strategies'].append({
                'recommendation': f"Emphasize your strongest set piece pattern ({best_sp.gene_id}, effectiveness: {best_sp.effectiveness:.2f})",
                'reason': 'Maximize goal-scoring opportunities from set pieces',
                'priority': 'medium',
            })

        # If opponent has vulnerable defensive set piece genes
        for gene_id, vuln_info in gene_vulnerabilities.items():
            gene = vuln_info['gene']
            if gene.gene_type == 'defensive' and vuln_info['exploitability'] > 0.5:
                strategies['set_piece_strategies'].append({
                    'recommendation': f"Target set pieces at zones covered by exploitable defensive gene {gene_id}",
                    'reason': f"Low defensive stability (exploitability: {vuln_info['exploitability']:.2f}) suggests set piece vulnerability",
                    'priority': 'high',
                })
                break

        # --- Priority Targets ---
        # Identify the top opponent vulnerabilities to target
        sorted_vulns = sorted(
            gene_vulnerabilities.items(),
            key=lambda x: x[1]['vulnerability'] + x[1]['exploitability'],
            reverse=True
        )
        for gene_id, vuln_info in sorted_vulns[:3]:
            strategies['priority_targets'].append({
                'gene_id': gene_id,
                'gene_type': vuln_info['gene'].gene_type,
                'vulnerability': round(vuln_info['vulnerability'], 3),
                'exploitability': round(vuln_info['exploitability'], 3),
                'effectiveness': round(vuln_info['gene'].effectiveness, 3),
                'recommendation': f"High-priority target: {vuln_info['gene'].gene_type} pattern with combined vulnerability score {vuln_info['vulnerability'] + vuln_info['exploitability']:.2f}",
            })

        return strategies


# Global instance
opponent_dna_analyzer = OpponentDNAAnalyzer(tactical_dna_analyzer)
