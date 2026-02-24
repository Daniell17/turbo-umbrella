"""
Tactical DNA Analysis System
===========================

This module implements a sophisticated system for analyzing a team's unique tactical "genetic code" -
their signature playing patterns, decision-making tendencies, and tactical evolution over time.

The system identifies:
1. Tactical Genes: Core playing patterns that define a team's identity
2. DNA Evolution: How tactics change and adapt over time
3. Opponent-Specific DNA: How a team's DNA adapts to different opponents
4. Tactical Mutations: Sudden tactical changes and their effectiveness
5. Genetic Compatibility: How well different tactical genes work together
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
from sklearn.cluster import DBSCAN, KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score
from scipy.spatial.distance import pdist, squareform
from scipy.stats import entropy
import networkx as nx

@dataclass
class TacticalGene:
    """Represents a single tactical pattern or behavior"""
    gene_id: str
    gene_type: str  # 'formation', 'pressing', 'attacking', 'defensive', 'transition'
    pattern_data: Dict[str, Any]
    frequency: float
    effectiveness: float
    stability: float  # How consistent this pattern is
    evolution_rate: float  # How much this pattern changes over time
    dependencies: List[str] = field(default_factory=list)  # Other genes this depends on
    mutations: List[str] = field(default_factory=list)  # Variations of this gene
    created_at: datetime = field(default_factory=datetime.now)
    last_seen: datetime = field(default_factory=datetime.now)

@dataclass
class TacticalDNA:
    """Represents a team's complete tactical genetic code"""
    team_id: str
    team_name: str
    dna_version: str
    genes: Dict[str, TacticalGene]
    gene_interactions: Dict[Tuple[str, str], float]  # Gene interaction strength
    evolutionary_timeline: List[Dict[str, Any]]
    dominant_traits: List[str]
    recessive_traits: List[str]
    mutation_history: List[Dict[str, Any]]
    compatibility_matrix: np.ndarray
    created_at: datetime = field(default_factory=datetime.now)
    last_updated: datetime = field(default_factory=datetime.now)

@dataclass
class DNASequence:
    """Represents a sequence of tactical events that form a pattern"""
    sequence_id: str
    event_sequence: List[Dict[str, Any]]
    frequency: int
    success_rate: float
    context: Dict[str, Any]  # Match context when this sequence occurs
    variations: List[str]  # Different ways this sequence can play out

class TacticalDNAAnalyzer:
    """
    Advanced tactical DNA analysis system that identifies and analyzes
    a team's unique tactical patterns and evolutionary traits.
    """

    def __init__(self, analysis_window: int = 10, min_pattern_frequency: int = 3):
        self.analysis_window = analysis_window  # Number of matches to analyze
        self.min_pattern_frequency = min_pattern_frequency
        self.dna_storage = {}
        self.pattern_cache = {}
        self.evolution_tracker = {}

        # Pattern recognition parameters
        self.similarity_threshold = 0.7
        self.evolution_threshold = 0.3
        self.mutation_threshold = 0.5

        # Initialize analysis engines
        self._init_pattern_recognizers()
        self._init_evolution_tracker()

    def _init_pattern_recognizers(self):
        """Initialize specialized pattern recognition engines"""
        self.pattern_recognizers = {
            'formation': FormationPatternRecognizer(),
            'pressing': PressingPatternRecognizer(),
            'attacking': AttackingPatternRecognizer(),
            'defensive': DefensivePatternRecognizer(),
            'transition': TransitionPatternRecognizer(),
            'set_piece': SetPiecePatternRecognizer()
        }

    def _init_evolution_tracker(self):
        """Initialize evolution tracking system"""
        self.evolution_tracker = {
            'adaptation_rate': deque(maxlen=50),
            'mutation_frequency': deque(maxlen=50),
            'selection_pressure': deque(maxlen=50),
            'genetic_drift': deque(maxlen=50)
        }

    def analyze_team_dna(self, team_id: str, match_history: List[Dict]) -> TacticalDNA:
        """
        Perform comprehensive tactical DNA analysis for a team

        Args:
            team_id: Unique team identifier
            match_history: List of match analysis data

        Returns:
            TacticalDNA object containing the team's genetic code
        """
        print(f"Analyzing tactical DNA for team {team_id}...")

        # Extract tactical patterns from match history
        tactical_patterns = self._extract_tactical_patterns(match_history)

        # Identify tactical genes
        tactical_genes = self._identify_tactical_genes(tactical_patterns)

        # Analyze gene interactions
        gene_interactions = self._analyze_gene_interactions(tactical_genes, match_history)

        # Track evolutionary changes
        evolutionary_timeline = self._track_evolution(tactical_genes, match_history)

        # Identify dominant and recessive traits
        dominant_traits, recessive_traits = self._classify_traits(tactical_genes)

        # Analyze mutation history
        mutation_history = self._analyze_mutations(tactical_genes, match_history)

        # Calculate compatibility matrix
        compatibility_matrix = self._calculate_compatibility_matrix(tactical_genes)

        # Create tactical DNA
        tactical_dna = TacticalDNA(
            team_id=team_id,
            team_name=self._get_team_name(team_id),
            dna_version="1.0",
            genes=tactical_genes,
            gene_interactions=gene_interactions,
            evolutionary_timeline=evolutionary_timeline,
            dominant_traits=dominant_traits,
            recessive_traits=recessive_traits,
            mutation_history=mutation_history,
            compatibility_matrix=compatibility_matrix
        )

        # Store DNA for future analysis
        self.dna_storage[team_id] = tactical_dna

        print(f"Tactical DNA analysis complete for {team_id}")
        print(f"   Identified {len(tactical_genes)} tactical genes")
        print(f"   {len(dominant_traits)} dominant traits, {len(recessive_traits)} recessive traits")

        return tactical_dna

    def _extract_tactical_patterns(self, match_history: List[Dict]) -> Dict[str, List]:
        """Extract tactical patterns from match history"""
        patterns = defaultdict(list)

        for match in match_history:
            match_id = match.get('match_id', 'unknown')
            results = match.get('results', [])

            # Extract different types of patterns
            for pattern_type, recognizer in self.pattern_recognizers.items():
                pattern_data = recognizer.extract_patterns(results, match_id)
                patterns[pattern_type].extend(pattern_data)

        return dict(patterns)

    def _identify_tactical_genes(self, patterns: Dict[str, List]) -> Dict[str, TacticalGene]:
        """Identify tactical genes from patterns"""
        genes = {}

        for pattern_type, pattern_list in patterns.items():
            # Cluster similar patterns to identify genes
            gene_clusters = self._cluster_patterns(pattern_list, pattern_type)

            for cluster_id, cluster_patterns in gene_clusters.items():
                gene = self._create_tactical_gene(
                    pattern_type, cluster_id, cluster_patterns
                )
                genes[gene.gene_id] = gene

        return genes

    def _cluster_patterns(self, patterns: List[Dict], pattern_type: str) -> Dict[str, List]:
        """Cluster similar patterns to identify tactical genes"""
        if len(patterns) < self.min_pattern_frequency:
            return {}

        # Convert patterns to feature vectors
        feature_vectors = self._patterns_to_features(patterns, pattern_type)

        if len(feature_vectors) < 2:
            return {}

        # Use DBSCAN for clustering (handles noise well)
        clustering = DBSCAN(eps=0.3, min_samples=self.min_pattern_frequency)
        cluster_labels = clustering.fit_predict(feature_vectors)

        # Group patterns by cluster
        clusters = defaultdict(list)
        for i, label in enumerate(cluster_labels):
            if label != -1:  # Ignore noise points
                clusters[f"{pattern_type}_gene_{label}"].append(patterns[i])

        return dict(clusters)

    def _patterns_to_features(self, patterns: List[Dict], pattern_type: str) -> np.ndarray:
        """Convert patterns to numerical feature vectors"""
        features = []

        for pattern in patterns:
            feature_vector = self._extract_pattern_features(pattern, pattern_type)
            features.append(feature_vector)

        return np.array(features)

    def _extract_pattern_features(self, pattern: Dict, pattern_type: str) -> List[float]:
        """Extract numerical features from a single pattern"""
        features = []

        if pattern_type == 'formation':
            # Formation features: positions, compactness, width, depth
            positions = pattern.get('positions', [])
            if positions:
                features.extend([
                    np.mean([p['x'] for p in positions]),
                    np.mean([p['y'] for p in positions]),
                    np.std([p['x'] for p in positions]),
                    np.std([p['y'] for p in positions]),
                    len(positions)
                ])
            else:
                features.extend([0, 0, 0, 0, 0])

        elif pattern_type == 'pressing':
            # Pressing features: intensity, zones, triggers
            features.extend([
                pattern.get('intensity', 0),
                pattern.get('zone_coverage', 0),
                pattern.get('trigger_frequency', 0),
                pattern.get('success_rate', 0)
            ])

        elif pattern_type == 'attacking':
            # Attacking features: speed, direction, creativity
            features.extend([
                pattern.get('attack_speed', 0),
                pattern.get('direction_bias', 0),
                pattern.get('creativity_score', 0),
                pattern.get('finishing_quality', 0)
            ])

        elif pattern_type == 'defensive':
            # Defensive features: solidity, pressure resistance, recovery
            features.extend([
                pattern.get('defensive_solidity', 0),
                pattern.get('pressure_resistance', 0),
                pattern.get('recovery_speed', 0)
            ])

        elif pattern_type == 'transition':
            # Transition features: speed, efficiency, frequency
            features.extend([
                pattern.get('transition_speed', 0),
                pattern.get('transition_efficiency', 0),
                pattern.get('counter_attack_frequency', 0)
            ])

        elif pattern_type == 'set_piece':
            # Set piece features: effectiveness, variation, conversion
            features.extend([
                pattern.get('set_piece_effectiveness', 0),
                pattern.get('variation_frequency', 0),
                pattern.get('conversion_rate', 0)
            ])

        return features

    def _create_tactical_gene(self, pattern_type: str, gene_id: str, patterns: List[Dict]) -> TacticalGene:
        """Create a tactical gene from clustered patterns"""
        # Calculate gene properties
        frequency = len(patterns)
        effectiveness = np.mean([p.get('success_rate', 0) for p in patterns])
        stability = self._calculate_pattern_stability(patterns)
        evolution_rate = self._calculate_evolution_rate(patterns)

        # Extract pattern data
        pattern_data = {
            'type': pattern_type,
            'patterns': patterns,
            'average_properties': self._calculate_average_properties(patterns),
            'variations': self._identify_pattern_variations(patterns)
        }

        return TacticalGene(
            gene_id=gene_id,
            gene_type=pattern_type,
            pattern_data=pattern_data,
            frequency=frequency,
            effectiveness=effectiveness,
            stability=stability,
            evolution_rate=evolution_rate
        )

    def _calculate_pattern_stability(self, patterns: List[Dict]) -> float:
        """Calculate how stable a pattern is across different contexts"""
        if len(patterns) < 2:
            return 1.0

        # Calculate variance in pattern properties
        properties = ['success_rate', 'intensity', 'frequency']
        variances = []

        for prop in properties:
            values = [p.get(prop, 0) for p in patterns]
            if values:
                variances.append(np.var(values))

        # Stability is inverse of average variance
        avg_variance = np.mean(variances) if variances else 0
        stability = max(0, 1 - avg_variance)

        return stability

    def _calculate_evolution_rate(self, patterns: List[Dict]) -> float:
        """Calculate how much a pattern has evolved over time"""
        if len(patterns) < 2:
            return 0.0

        # Sort patterns by timestamp
        sorted_patterns = sorted(patterns, key=lambda x: x.get('timestamp', 0))

        # Calculate change over time
        evolution_scores = []
        for i in range(1, len(sorted_patterns)):
            prev_pattern = sorted_patterns[i-1]
            curr_pattern = sorted_patterns[i]

            # Calculate similarity between consecutive patterns
            similarity = self._calculate_pattern_similarity(prev_pattern, curr_pattern)
            evolution_scores.append(1 - similarity)

        return np.mean(evolution_scores) if evolution_scores else 0.0

    def _calculate_pattern_similarity(self, pattern1: Dict, pattern2: Dict) -> float:
        """Calculate similarity between two patterns"""
        # Extract comparable features
        features1 = self._extract_pattern_features(pattern1, pattern1.get('type', 'unknown'))
        features2 = self._extract_pattern_features(pattern2, pattern2.get('type', 'unknown'))

        if len(features1) != len(features2) or len(features1) == 0:
            return 0.0

        # Calculate cosine similarity
        f1 = np.array(features1, dtype=float)
        f2 = np.array(features2, dtype=float)
        dot_product = np.dot(f1, f2)
        norm1 = np.linalg.norm(f1)
        norm2 = np.linalg.norm(f2)

        if norm1 == 0 or norm2 == 0:
            return 0.0

        similarity = dot_product / (norm1 * norm2)
        return max(0.0, float(similarity))

    def _analyze_gene_interactions(self, genes: Dict[str, TacticalGene], match_history: List[Dict]) -> Dict[Tuple[str, str], float]:
        """Analyze how different tactical genes interact"""
        interactions = {}

        gene_ids = list(genes.keys())

        for i, gene1_id in enumerate(gene_ids):
            for j, gene2_id in enumerate(gene_ids[i+1:], i+1):
                # Calculate interaction strength
                interaction_strength = self._calculate_gene_interaction(
                    genes[gene1_id], genes[gene2_id], match_history
                )

                if interaction_strength > 0.1:  # Only store significant interactions
                    interactions[(gene1_id, gene2_id)] = interaction_strength

        return interactions

    def _calculate_gene_interaction(self, gene1: TacticalGene, gene2: TacticalGene, match_history: List[Dict]) -> float:
        """Calculate interaction strength between two genes"""
        # Look for co-occurrence patterns
        co_occurrence_score = self._calculate_co_occurrence(gene1, gene2, match_history)

        # Calculate mutual influence
        influence_score = self._calculate_mutual_influence(gene1, gene2, match_history)

        # Calculate synergy effect
        synergy_score = self._calculate_synergy_effect(gene1, gene2, match_history)

        # Combine scores
        interaction_strength = (co_occurrence_score + influence_score + synergy_score) / 3

        return interaction_strength

    def _calculate_co_occurrence(self, gene1: TacticalGene, gene2: TacticalGene, match_history: List[Dict]) -> float:
        """Calculate how often two genes occur together"""
        co_occurrences = 0
        total_occurrences = 0

        for match in match_history:
            gene1_present = self._gene_present_in_match(gene1, match)
            gene2_present = self._gene_present_in_match(gene2, match)

            if gene1_present or gene2_present:
                total_occurrences += 1
                if gene1_present and gene2_present:
                    co_occurrences += 1

        return co_occurrences / total_occurrences if total_occurrences > 0 else 0

    def _gene_present_in_match(self, gene: TacticalGene, match: Dict) -> bool:
        """Check if a gene is present in a match"""
        results = match.get('results', [])

        for result in results:
            if self._gene_matches_result(gene, result):
                return True

        return False

    def _gene_matches_result(self, gene: TacticalGene, result: Dict) -> bool:
        """Check if a gene matches a specific result"""
        # Check if the gene type appears in the result's events
        events = result.get('events', [])
        if isinstance(events, list):
            for event in events:
                if isinstance(event, dict):
                    if event.get('type', '') == gene.gene_type:
                        return True
                elif isinstance(event, str):
                    if event == gene.gene_type:
                        return True
        return gene.gene_type in result.get('events', [])

    def _calculate_mutual_influence(self, gene1: TacticalGene, gene2: TacticalGene, match_history: List[Dict]) -> float:
        """
        Calculate how much one gene influences the effectiveness of the other.

        Compares gene1's effectiveness in matches where gene2 is present versus
        matches where gene2 is absent. The delta represents the mutual influence.
        """
        gene1_eff_with_gene2 = []
        gene1_eff_without_gene2 = []

        for match in match_history:
            gene1_present = self._gene_present_in_match(gene1, match)
            gene2_present = self._gene_present_in_match(gene2, match)

            if not gene1_present:
                continue

            # Estimate gene1 effectiveness in this match from match result
            match_effectiveness = self._estimate_gene_effectiveness_in_match(gene1, match)

            if gene2_present:
                gene1_eff_with_gene2.append(match_effectiveness)
            else:
                gene1_eff_without_gene2.append(match_effectiveness)

        if not gene1_eff_with_gene2 or not gene1_eff_without_gene2:
            # Not enough data to compare; return neutral score
            return 0.0

        avg_with = np.mean(gene1_eff_with_gene2)
        avg_without = np.mean(gene1_eff_without_gene2)

        # Delta clamped to [0, 1] -- positive delta means gene2 helps gene1
        delta = avg_with - avg_without
        return float(np.clip((delta + 1.0) / 2.0, 0.0, 1.0))

    def _estimate_gene_effectiveness_in_match(self, gene: TacticalGene, match: Dict) -> float:
        """
        Estimate how effective a specific gene was in a given match by looking at
        relevant result metrics.
        """
        results = match.get('results', [])
        effectiveness_signals = []

        for result in results:
            # Check outcome-based signals
            score_for = result.get('goals_scored', result.get('score_for', 0))
            score_against = result.get('goals_conceded', result.get('score_against', 0))

            if score_for + score_against > 0:
                effectiveness_signals.append(score_for / (score_for + score_against))

            # Check possession and pass success as proxy
            possession = result.get('possession', None)
            if possession is not None:
                effectiveness_signals.append(float(possession) / 100.0 if possession > 1 else float(possession))

            pass_success = result.get('pass_success_rate', result.get('pass_accuracy', None))
            if pass_success is not None:
                effectiveness_signals.append(float(pass_success) / 100.0 if pass_success > 1 else float(pass_success))

        if not effectiveness_signals:
            return gene.effectiveness  # fallback to the gene's overall effectiveness

        return float(np.mean(effectiveness_signals))

    def _calculate_synergy_effect(self, gene1: TacticalGene, gene2: TacticalGene, match_history: List[Dict]) -> float:
        """
        Calculate whether the combined presence of both genes produces better
        match results than either gene alone.

        Compares average match quality when both genes are present vs when
        only one is present.
        """
        results_both = []
        results_only_one = []

        for match in match_history:
            gene1_present = self._gene_present_in_match(gene1, match)
            gene2_present = self._gene_present_in_match(gene2, match)

            match_quality = self._get_match_result_quality(match)

            if gene1_present and gene2_present:
                results_both.append(match_quality)
            elif gene1_present or gene2_present:
                results_only_one.append(match_quality)

        if not results_both or not results_only_one:
            return 0.0

        avg_both = np.mean(results_both)
        avg_single = np.mean(results_only_one)

        # Synergy: positive if combined presence outperforms individual presence
        # Normalize to [0, 1]
        synergy_delta = avg_both - avg_single
        return float(np.clip((synergy_delta + 1.0) / 2.0, 0.0, 1.0))

    def _get_match_result_quality(self, match: Dict) -> float:
        """
        Derive a quality score from a match result.
        Uses goals scored/conceded, result string, or points.
        Returns a float in roughly [0, 1].
        """
        # Try explicit result field
        result_str = match.get('result', '').lower()
        if result_str == 'win':
            return 1.0
        elif result_str == 'draw':
            return 0.5
        elif result_str == 'loss':
            return 0.0

        # Try points
        points = match.get('points', None)
        if points is not None:
            return float(np.clip(points / 3.0, 0.0, 1.0))

        # Try score
        goals_for = match.get('goals_scored', match.get('score_for', None))
        goals_against = match.get('goals_conceded', match.get('score_against', None))
        if goals_for is not None and goals_against is not None:
            total = goals_for + goals_against
            if total > 0:
                return float(goals_for / total)
            return 0.5

        # Fallback: look inside results list
        results = match.get('results', [])
        for r in results:
            gf = r.get('goals_scored', r.get('score_for', None))
            ga = r.get('goals_conceded', r.get('score_against', None))
            if gf is not None and ga is not None:
                total = gf + ga
                if total > 0:
                    return float(gf / total)

        return 0.5  # neutral fallback

    def _track_evolution(self, genes: Dict[str, TacticalGene], match_history: List[Dict]) -> List[Dict[str, Any]]:
        """Track how tactical DNA evolves over time"""
        timeline = []

        # Sort matches by date
        sorted_matches = sorted(match_history, key=lambda x: x.get('date', ''))

        # Analyze evolution in windows
        window_size = min(5, len(sorted_matches))

        for i in range(0, len(sorted_matches), window_size):
            window_matches = sorted_matches[i:i+window_size]

            # Analyze DNA in this window
            window_analysis = self._analyze_dna_window(genes, window_matches)
            timeline.append(window_analysis)

        return timeline

    def _analyze_dna_window(self, genes: Dict[str, TacticalGene], matches: List[Dict]) -> Dict[str, Any]:
        """Analyze tactical DNA in a specific time window"""
        return {
            'window_start': matches[0].get('date', '') if matches else '',
            'window_end': matches[-1].get('date', '') if matches else '',
            'active_genes': len(genes),
            'evolution_rate': np.mean([g.evolution_rate for g in genes.values()]) if genes else 0.0,
            'mutation_count': self._count_mutations_in_window(genes, matches),
            'adaptation_score': self._calculate_adaptation_score(genes, matches)
        }

    def _count_mutations_in_window(self, genes: Dict[str, TacticalGene], matches: List[Dict]) -> int:
        """
        Count tactical mutations in a time window by comparing consecutive matches
        for formation changes, tactical style shifts, or significant metric changes.
        """
        if len(matches) < 2:
            return 0

        mutation_count = 0
        sorted_matches = sorted(matches, key=lambda x: x.get('date', ''))

        for i in range(1, len(sorted_matches)):
            prev_match = sorted_matches[i - 1]
            curr_match = sorted_matches[i]

            # Check for formation changes
            prev_formations = self._extract_formations_from_match(prev_match)
            curr_formations = self._extract_formations_from_match(curr_match)
            if prev_formations and curr_formations and prev_formations != curr_formations:
                mutation_count += 1

            # Check for tactical style shifts by comparing event type distributions
            prev_dist = self._get_event_type_distribution(prev_match)
            curr_dist = self._get_event_type_distribution(curr_match)

            if prev_dist and curr_dist:
                # Compute the absolute difference between distributions
                all_types = set(prev_dist.keys()) | set(curr_dist.keys())
                total_shift = 0.0
                for etype in all_types:
                    total_shift += abs(prev_dist.get(etype, 0.0) - curr_dist.get(etype, 0.0))

                # If distribution shift exceeds threshold, count as a mutation
                if total_shift > self.mutation_threshold:
                    mutation_count += 1

            # Check for significant metric changes (e.g., possession, pass accuracy)
            prev_metrics = self._extract_match_metrics(prev_match)
            curr_metrics = self._extract_match_metrics(curr_match)

            if prev_metrics and curr_metrics:
                common_keys = set(prev_metrics.keys()) & set(curr_metrics.keys())
                for key in common_keys:
                    if abs(prev_metrics[key] - curr_metrics[key]) > 0.25:
                        mutation_count += 1
                        break  # Count once per match pair for metric shifts

        return mutation_count

    def _extract_formations_from_match(self, match: Dict) -> List[str]:
        """Extract formation identifiers from a match"""
        formations = []
        for result in match.get('results', []):
            formation_data = result.get('formations', result.get('formation', None))
            if formation_data:
                if isinstance(formation_data, str):
                    formations.append(formation_data)
                elif isinstance(formation_data, dict):
                    formations.append(formation_data.get('name', str(formation_data)))
                elif isinstance(formation_data, list):
                    formations.extend([str(f) for f in formation_data])
        return formations

    def _get_event_type_distribution(self, match: Dict) -> Dict[str, float]:
        """Get the distribution of event types in a match"""
        type_counts = defaultdict(int)
        total = 0

        for result in match.get('results', []):
            events = result.get('events', [])
            for event in events:
                if isinstance(event, dict):
                    etype = event.get('type', 'unknown')
                elif isinstance(event, str):
                    etype = event
                else:
                    continue
                type_counts[etype] += 1
                total += 1

        if total == 0:
            return {}

        return {k: v / total for k, v in type_counts.items()}

    def _extract_match_metrics(self, match: Dict) -> Dict[str, float]:
        """Extract key match metrics for comparison"""
        metrics = {}

        # Check top-level match keys
        for key in ['possession', 'pass_accuracy', 'pass_success_rate', 'shots', 'shots_on_target']:
            val = match.get(key, None)
            if val is not None:
                metrics[key] = float(val) / 100.0 if float(val) > 1.0 and key in ('possession', 'pass_accuracy', 'pass_success_rate') else float(val)

        # Also look inside results
        for result in match.get('results', []):
            for key in ['possession', 'pass_accuracy', 'pass_success_rate']:
                val = result.get(key, None)
                if val is not None and key not in metrics:
                    metrics[key] = float(val) / 100.0 if float(val) > 1.0 else float(val)

        return metrics

    def _calculate_adaptation_score(self, genes: Dict[str, TacticalGene], matches: List[Dict]) -> float:
        """
        Calculate how well the team adapted in this window by comparing results
        across the window. Improvement over the window = positive adaptation.
        """
        if len(matches) < 2:
            return 0.5

        sorted_matches = sorted(matches, key=lambda x: x.get('date', ''))

        # Calculate quality for each match in the window
        qualities = [self._get_match_result_quality(m) for m in sorted_matches]

        if len(qualities) < 2:
            return 0.5

        # Split into first half and second half
        midpoint = len(qualities) // 2
        first_half_avg = np.mean(qualities[:midpoint]) if midpoint > 0 else 0.5
        second_half_avg = np.mean(qualities[midpoint:])

        # Positive adaptation means improvement from first half to second half
        adaptation_delta = second_half_avg - first_half_avg

        # Normalize to [0, 1]: -1 maps to 0, 0 maps to 0.5, +1 maps to 1
        return float(np.clip((adaptation_delta + 1.0) / 2.0, 0.0, 1.0))

    def _classify_traits(self, genes: Dict[str, TacticalGene]) -> Tuple[List[str], List[str]]:
        """Classify genes as dominant or recessive traits"""
        dominant_traits = []
        recessive_traits = []

        for gene_id, gene in genes.items():
            # Dominant traits: high frequency, high effectiveness, high stability
            if (gene.frequency > 0.7 and
                gene.effectiveness > 0.6 and
                gene.stability > 0.8):
                dominant_traits.append(gene_id)
            # Recessive traits: low frequency or low effectiveness
            elif (gene.frequency < 0.3 or
                  gene.effectiveness < 0.4):
                recessive_traits.append(gene_id)

        return dominant_traits, recessive_traits

    def _analyze_mutations(self, genes: Dict[str, TacticalGene], match_history: List[Dict]) -> List[Dict[str, Any]]:
        """
        Analyze tactical mutations by finding matches where tactical patterns
        changed significantly from the previous match. Record what changed and
        the result.
        """
        mutations = []

        if len(match_history) < 2:
            return mutations

        sorted_matches = sorted(match_history, key=lambda x: x.get('date', ''))

        for i in range(1, len(sorted_matches)):
            prev_match = sorted_matches[i - 1]
            curr_match = sorted_matches[i]

            changes = []

            # Detect formation mutations
            prev_formations = self._extract_formations_from_match(prev_match)
            curr_formations = self._extract_formations_from_match(curr_match)
            if prev_formations and curr_formations and prev_formations != curr_formations:
                changes.append({
                    'type': 'formation_change',
                    'from': prev_formations,
                    'to': curr_formations
                })

            # Detect event distribution shifts
            prev_dist = self._get_event_type_distribution(prev_match)
            curr_dist = self._get_event_type_distribution(curr_match)

            if prev_dist and curr_dist:
                all_types = set(prev_dist.keys()) | set(curr_dist.keys())
                shifted_types = []
                for etype in all_types:
                    delta = abs(prev_dist.get(etype, 0.0) - curr_dist.get(etype, 0.0))
                    if delta > 0.15:
                        shifted_types.append({
                            'event_type': etype,
                            'prev_ratio': round(prev_dist.get(etype, 0.0), 3),
                            'curr_ratio': round(curr_dist.get(etype, 0.0), 3),
                            'delta': round(delta, 3)
                        })
                if shifted_types:
                    changes.append({
                        'type': 'tactical_style_shift',
                        'shifted_event_types': shifted_types
                    })

            # Detect significant metric changes
            prev_metrics = self._extract_match_metrics(prev_match)
            curr_metrics = self._extract_match_metrics(curr_match)
            if prev_metrics and curr_metrics:
                metric_changes = {}
                common_keys = set(prev_metrics.keys()) & set(curr_metrics.keys())
                for key in common_keys:
                    delta = curr_metrics[key] - prev_metrics[key]
                    if abs(delta) > 0.15:
                        metric_changes[key] = {
                            'prev': round(prev_metrics[key], 3),
                            'curr': round(curr_metrics[key], 3),
                            'delta': round(delta, 3)
                        }
                if metric_changes:
                    changes.append({
                        'type': 'metric_shift',
                        'metrics': metric_changes
                    })

            if changes:
                mutation_record = {
                    'match_index': i,
                    'match_id': curr_match.get('match_id', f'match_{i}'),
                    'date': curr_match.get('date', ''),
                    'previous_match_id': prev_match.get('match_id', f'match_{i-1}'),
                    'changes': changes,
                    'result_quality': self._get_match_result_quality(curr_match),
                    'previous_result_quality': self._get_match_result_quality(prev_match),
                    'mutation_beneficial': self._get_match_result_quality(curr_match) > self._get_match_result_quality(prev_match)
                }
                mutations.append(mutation_record)

        return mutations

    def _calculate_compatibility_matrix(self, genes: Dict[str, TacticalGene]) -> np.ndarray:
        """Calculate compatibility matrix between all genes"""
        gene_ids = list(genes.keys())
        n_genes = len(gene_ids)

        if n_genes == 0:
            return np.array([])

        compatibility_matrix = np.zeros((n_genes, n_genes))

        for i, gene1_id in enumerate(gene_ids):
            for j, gene2_id in enumerate(gene_ids):
                if i == j:
                    compatibility_matrix[i, j] = 1.0
                else:
                    # Calculate compatibility based on gene properties
                    compatibility = self._calculate_gene_compatibility(
                        genes[gene1_id], genes[gene2_id]
                    )
                    compatibility_matrix[i, j] = compatibility

        return compatibility_matrix

    def _calculate_gene_compatibility(self, gene1: TacticalGene, gene2: TacticalGene) -> float:
        """Calculate compatibility between two genes"""
        # Genes are more compatible if they have similar effectiveness and stability
        effectiveness_diff = abs(gene1.effectiveness - gene2.effectiveness)
        stability_diff = abs(gene1.stability - gene2.stability)

        compatibility = 1 - (effectiveness_diff + stability_diff) / 2
        return max(0, compatibility)

    def _get_team_name(self, team_id: str) -> str:
        """Get team name from team ID"""
        # This would look up team name from a database
        return f"Team_{team_id}"

    def _calculate_average_properties(self, patterns: List[Dict]) -> Dict[str, float]:
        """Calculate average properties of a group of patterns"""
        if not patterns:
            return {}

        properties = defaultdict(list)

        for pattern in patterns:
            for key, value in pattern.items():
                if isinstance(value, (int, float)):
                    properties[key].append(value)

        avg_properties = {}
        for key, values in properties.items():
            avg_properties[key] = np.mean(values)

        return avg_properties

    def _identify_pattern_variations(self, patterns: List[Dict]) -> List[str]:
        """
        Identify variations within a pattern cluster using sub-clustering.
        Extracts feature vectors from patterns and applies KMeans to find
        sub-groups (variations) within the cluster.
        """
        if len(patterns) < 3:
            return [f"base_variation_{i}" for i in range(len(patterns))]

        # Determine pattern type from the first pattern
        pattern_type = patterns[0].get('type', 'unknown')

        # Extract feature vectors for sub-clustering
        feature_vectors = []
        for p in patterns:
            fv = self._extract_pattern_features(p, pattern_type)
            feature_vectors.append(fv)

        features_array = np.array(feature_vectors)

        if features_array.size == 0 or features_array.shape[1] == 0:
            return [f"variation_0"]

        # Determine optimal number of sub-clusters (2 to min(5, n_patterns//2))
        max_clusters = min(5, max(2, len(patterns) // 2))

        if max_clusters < 2:
            return [f"variation_0"]

        # Scale features
        scaler = StandardScaler()
        try:
            scaled_features = scaler.fit_transform(features_array)
        except ValueError:
            return [f"variation_0"]

        best_k = 2
        best_score = -1.0

        for k in range(2, max_clusters + 1):
            if k >= len(patterns):
                break
            try:
                kmeans = KMeans(n_clusters=k, random_state=42, n_init=10)
                labels = kmeans.fit_predict(scaled_features)
                if len(set(labels)) > 1:
                    score = silhouette_score(scaled_features, labels)
                    if score > best_score:
                        best_score = score
                        best_k = k
            except Exception:
                continue

        # Apply best clustering
        try:
            kmeans = KMeans(n_clusters=best_k, random_state=42, n_init=10)
            labels = kmeans.fit_predict(scaled_features)
        except Exception:
            return [f"variation_0"]

        # Build variation descriptions
        variations = []
        unique_labels = set(labels)
        for label in sorted(unique_labels):
            cluster_indices = [i for i, l in enumerate(labels) if l == label]
            cluster_patterns = [patterns[idx] for idx in cluster_indices]

            # Summarize this variation
            avg_props = self._calculate_average_properties(cluster_patterns)
            prop_summary = ", ".join([f"{k}={v:.2f}" for k, v in sorted(avg_props.items()) if isinstance(v, (int, float))])
            variation_desc = f"variation_{label} (n={len(cluster_patterns)}, {prop_summary})" if prop_summary else f"variation_{label} (n={len(cluster_patterns)})"
            variations.append(variation_desc)

        return variations

    def predict_tactical_evolution(self, team_id: str, future_matches: List[Dict]) -> Dict[str, Any]:
        """Predict how a team's tactical DNA will evolve"""
        if team_id not in self.dna_storage:
            raise ValueError(f"No DNA data found for team {team_id}")

        current_dna = self.dna_storage[team_id]

        # Analyze evolutionary trends
        evolution_trends = self._analyze_evolution_trends(current_dna)

        # Predict future adaptations
        predicted_adaptations = self._predict_adaptations(current_dna, future_matches)

        # Identify potential mutations
        potential_mutations = self._identify_potential_mutations(current_dna, future_matches)

        return {
            'team_id': team_id,
            'current_dna_version': current_dna.dna_version,
            'evolution_trends': evolution_trends,
            'predicted_adaptations': predicted_adaptations,
            'potential_mutations': potential_mutations,
            'confidence_score': self._calculate_prediction_confidence(current_dna)
        }

    def _analyze_evolution_trends(self, dna: TacticalDNA) -> Dict[str, Any]:
        """Analyze trends in tactical DNA evolution"""
        adaptation_rates = list(self.evolution_tracker['adaptation_rate'])
        mutation_freqs = list(self.evolution_tracker['mutation_frequency'])
        selection_pressures = list(self.evolution_tracker['selection_pressure'])
        genetic_drifts = list(self.evolution_tracker['genetic_drift'])

        return {
            'adaptation_rate': float(np.mean(adaptation_rates)) if adaptation_rates else 0.0,
            'mutation_frequency': float(np.mean(mutation_freqs)) if mutation_freqs else 0.0,
            'selection_pressure': float(np.mean(selection_pressures)) if selection_pressures else 0.0,
            'genetic_drift': float(np.mean(genetic_drifts)) if genetic_drifts else 0.0
        }

    def _predict_adaptations(self, dna: TacticalDNA, future_matches: List[Dict]) -> List[Dict[str, Any]]:
        """
        Predict tactical adaptations for future matches based on opponent DNA.

        For each future match, compares the opponent's expected DNA profile against
        the team's current genes. Predicts which genes will be activated or suppressed.
        """
        adaptations = []

        for match in future_matches:
            opponent_id = match.get('opponent_id', match.get('opponent', 'unknown'))
            opponent_style = match.get('opponent_style', match.get('opponent_dna', {}))

            # Determine which genes are likely to be activated or suppressed
            activated_genes = []
            suppressed_genes = []

            opponent_strengths = set()
            opponent_weaknesses = set()

            # Extract opponent characteristics
            if isinstance(opponent_style, dict):
                opponent_strengths = set(opponent_style.get('strengths', []))
                opponent_weaknesses = set(opponent_style.get('weaknesses', []))

            # Check if we have DNA data for the opponent
            opponent_dna = self.dna_storage.get(opponent_id)
            if opponent_dna:
                for gid, gene in opponent_dna.genes.items():
                    if gene.effectiveness > 0.6:
                        opponent_strengths.add(gene.gene_type)
                    if gene.effectiveness < 0.4:
                        opponent_weaknesses.add(gene.gene_type)

            for gene_id, gene in dna.genes.items():
                # Genes that counter opponent weaknesses get activated
                gene_counters_weakness = False
                if gene.gene_type == 'attacking' and 'defensive' in opponent_weaknesses:
                    gene_counters_weakness = True
                elif gene.gene_type == 'pressing' and 'transition' in opponent_weaknesses:
                    gene_counters_weakness = True
                elif gene.gene_type == 'defensive' and 'attacking' in opponent_strengths:
                    gene_counters_weakness = True
                elif gene.gene_type == 'transition' and 'pressing' in opponent_weaknesses:
                    gene_counters_weakness = True
                elif gene.gene_type == 'set_piece' and 'defensive' in opponent_weaknesses:
                    gene_counters_weakness = True

                # Genes that are weak against opponent strengths get suppressed
                gene_weak_against = False
                if gene.gene_type == 'attacking' and 'defensive' in opponent_strengths:
                    gene_weak_against = True
                elif gene.gene_type == 'pressing' and 'transition' in opponent_strengths:
                    gene_weak_against = True

                if gene_counters_weakness and gene.effectiveness > 0.4:
                    activated_genes.append({
                        'gene_id': gene_id,
                        'gene_type': gene.gene_type,
                        'reason': f"Counters opponent weakness",
                        'predicted_effectiveness': min(1.0, gene.effectiveness * 1.2)
                    })
                elif gene_weak_against and gene.effectiveness < 0.6:
                    suppressed_genes.append({
                        'gene_id': gene_id,
                        'gene_type': gene.gene_type,
                        'reason': f"Weak against opponent strength",
                        'predicted_effectiveness': max(0.0, gene.effectiveness * 0.8)
                    })

            adaptation = {
                'match': match.get('match_id', opponent_id),
                'opponent_id': opponent_id,
                'activated_genes': activated_genes,
                'suppressed_genes': suppressed_genes,
                'predicted_style_shift': 'aggressive' if len(activated_genes) > len(suppressed_genes) else 'conservative',
                'confidence': min(1.0, len(dna.evolutionary_timeline) / 5.0)
            }
            adaptations.append(adaptation)

        return adaptations

    def _identify_potential_mutations(self, dna: TacticalDNA, future_matches: List[Dict]) -> List[Dict[str, Any]]:
        """
        Identify potential tactical mutations by looking for genes with high
        evolution rates. Genes evolving rapidly are likely to mutate.
        """
        mutations = []

        if not dna.genes:
            return mutations

        # Calculate average evolution rate as a baseline
        avg_evolution_rate = np.mean([g.evolution_rate for g in dna.genes.values()])

        for gene_id, gene in dna.genes.items():
            mutation_likelihood = 0.0
            mutation_reasons = []

            # High evolution rate indicates upcoming mutation
            if gene.evolution_rate > avg_evolution_rate * 1.5 and gene.evolution_rate > 0.1:
                mutation_likelihood += 0.3
                mutation_reasons.append(f"High evolution rate ({gene.evolution_rate:.2f} vs avg {avg_evolution_rate:.2f})")

            # Low stability means the gene is already unstable
            if gene.stability < 0.5:
                mutation_likelihood += 0.3
                mutation_reasons.append(f"Low stability ({gene.stability:.2f})")

            # Low effectiveness with high frequency suggests pressure to mutate
            if gene.effectiveness < 0.4 and gene.frequency > 5:
                mutation_likelihood += 0.2
                mutation_reasons.append(f"Low effectiveness ({gene.effectiveness:.2f}) despite high usage ({gene.frequency})")

            # Check mutation history for this gene type
            recent_mutations_of_type = [
                m for m in dna.mutation_history
                if any(
                    c.get('type', '') == 'formation_change' if gene.gene_type == 'formation'
                    else c.get('type', '') == 'tactical_style_shift'
                    for c in m.get('changes', [])
                )
            ]
            if len(recent_mutations_of_type) > 2:
                mutation_likelihood += 0.2
                mutation_reasons.append(f"History of recent mutations ({len(recent_mutations_of_type)} found)")

            mutation_likelihood = min(1.0, mutation_likelihood)

            if mutation_likelihood > 0.2:
                mutation_entry = {
                    'gene_id': gene_id,
                    'gene_type': gene.gene_type,
                    'current_effectiveness': gene.effectiveness,
                    'current_stability': gene.stability,
                    'evolution_rate': gene.evolution_rate,
                    'mutation_likelihood': round(mutation_likelihood, 3),
                    'reasons': mutation_reasons,
                    'predicted_direction': 'improvement' if gene.effectiveness < 0.5 else 'specialization'
                }
                mutations.append(mutation_entry)

        # Sort by mutation likelihood descending
        mutations.sort(key=lambda x: x['mutation_likelihood'], reverse=True)

        return mutations

    def _calculate_prediction_confidence(self, dna: TacticalDNA) -> float:
        """Calculate confidence in DNA predictions"""
        # Confidence based on DNA stability and data quality
        if not dna.genes:
            return 0.0
        avg_stability = np.mean([gene.stability for gene in dna.genes.values()])
        data_quality = min(1.0, len(dna.evolutionary_timeline) / 10)  # Normalize to 0-1

        confidence = (avg_stability + data_quality) / 2
        return min(1.0, confidence)


# Pattern Recognition Engines
class FormationPatternRecognizer:
    """Recognizes formation patterns and transitions"""

    def extract_patterns(self, results: List[Dict], match_id: str) -> List[Dict]:
        patterns = []

        for result in results:
            if 'formations' in result:
                formation_data = result['formations']
                pattern = {
                    'type': 'formation',
                    'match_id': match_id,
                    'timestamp': result.get('timestamp', 0),
                    'formation': formation_data,
                    'positions': result.get('positions', formation_data.get('positions', []) if isinstance(formation_data, dict) else []),
                    'success_rate': self._calculate_formation_success(result),
                    'stability': self._calculate_formation_stability(formation_data)
                }
                patterns.append(pattern)

        return patterns

    def _calculate_formation_success(self, result: Dict) -> float:
        """
        Calculate how successful a formation was by analyzing events that
        occurred while the formation was active. Counts positive events
        (goals, shots on target, successful passes) vs negative events
        (goals conceded, turnovers).
        """
        events = result.get('events', [])

        positive_types = {'goal', 'shot_on_target', 'successful_pass', 'pass_complete',
                          'key_pass', 'assist', 'chance_created'}
        negative_types = {'goal_conceded', 'turnover', 'dispossessed', 'own_goal',
                          'error_leading_to_goal', 'failed_pass'}

        positive_count = 0
        negative_count = 0

        for event in events:
            if isinstance(event, dict):
                etype = event.get('type', '')
                outcome = event.get('outcome', '')

                if etype in positive_types or outcome == 'success':
                    positive_count += 1
                elif etype in negative_types or outcome == 'failure':
                    negative_count += 1
            elif isinstance(event, str):
                if event in positive_types:
                    positive_count += 1
                elif event in negative_types:
                    negative_count += 1

        # Also check top-level result metrics
        goals_scored = result.get('goals_scored', result.get('score_for', 0))
        goals_conceded = result.get('goals_conceded', result.get('score_against', 0))
        positive_count += goals_scored
        negative_count += goals_conceded

        total = positive_count + negative_count
        if total == 0:
            return 0.5  # Neutral when no events

        return float(positive_count / total)

    def _calculate_formation_stability(self, formation_data: Dict) -> float:
        """
        Calculate formation stability by measuring how tightly players
        hold their positional structure. Uses standard deviation of player
        positions -- lower variance = higher stability.
        """
        positions = []
        if isinstance(formation_data, dict):
            positions = formation_data.get('positions', [])
        elif isinstance(formation_data, list):
            positions = formation_data

        if not positions or len(positions) < 2:
            return 0.8  # Default for insufficient data

        try:
            x_positions = [p.get('x', p.get('avg_x', 0)) for p in positions if isinstance(p, dict)]
            y_positions = [p.get('y', p.get('avg_y', 0)) for p in positions if isinstance(p, dict)]

            if len(x_positions) < 2:
                return 0.8

            # Calculate positional deviation from expected positions
            # Lower std relative to pitch dimensions = more stable
            x_std = np.std(x_positions)
            y_std = np.std(y_positions)

            # Normalize: typical pitch is 100x100 in normalized coords
            # High spread (std > 30) means less compact/stable formation
            avg_spread = (x_std + y_std) / 2.0

            # Map spread to stability: 0 spread -> 1.0 stability, 50 spread -> 0.0
            stability = max(0.0, min(1.0, 1.0 - (avg_spread / 50.0)))

            # Also factor in temporal stability if we have multiple snapshots
            if isinstance(formation_data, dict):
                changes = formation_data.get('position_changes', formation_data.get('changes', 0))
                if isinstance(changes, (int, float)) and changes > 0:
                    change_penalty = min(0.3, changes * 0.05)
                    stability = max(0.0, stability - change_penalty)

            return float(stability)
        except (TypeError, KeyError, ValueError):
            return 0.8


class PressingPatternRecognizer:
    """Recognizes pressing patterns and intensity"""

    # Define pitch zones for zone coverage calculation
    # Pitch divided into 6 zones: 3 horizontal x 2 vertical
    PITCH_ZONES = [
        (0, 33, 0, 50),      # left-defensive
        (0, 33, 50, 100),     # right-defensive
        (33, 66, 0, 50),      # left-midfield
        (33, 66, 50, 100),    # right-midfield
        (66, 100, 0, 50),     # left-attacking
        (66, 100, 50, 100),   # right-attacking
    ]

    def extract_patterns(self, results: List[Dict], match_id: str) -> List[Dict]:
        patterns = []

        for result in results:
            if 'events' in result:
                pressing_events = [e for e in result['events'] if isinstance(e, dict) and e.get('type') == 'pressing']

                if pressing_events:
                    pattern = {
                        'type': 'pressing',
                        'match_id': match_id,
                        'timestamp': result.get('timestamp', 0),
                        'intensity': np.mean([e.get('intensity', 0) for e in pressing_events]),
                        'zone_coverage': self._calculate_zone_coverage(pressing_events),
                        'trigger_frequency': len(pressing_events),
                        'success_rate': self._calculate_pressing_success(pressing_events)
                    }
                    patterns.append(pattern)

        return patterns

    def _calculate_zone_coverage(self, pressing_events: List[Dict]) -> float:
        """
        Calculate pressing zone coverage by counting the number of unique
        pitch zones where pressing events occurred. The pitch is divided
        into 6 zones. Coverage = unique_zones_pressed / 6.
        """
        if not pressing_events:
            return 0.0

        covered_zones = set()

        for event in pressing_events:
            x = event.get('x', event.get('position_x', event.get('location_x', None)))
            y = event.get('y', event.get('position_y', event.get('location_y', None)))

            if x is None or y is None:
                # If no position data, try zone field directly
                zone = event.get('zone', None)
                if zone is not None:
                    covered_zones.add(zone)
                continue

            # Determine which zone this event falls into
            for zone_idx, (x_min, x_max, y_min, y_max) in enumerate(self.PITCH_ZONES):
                if x_min <= x <= x_max and y_min <= y <= y_max:
                    covered_zones.add(zone_idx)
                    break

        return len(covered_zones) / 6.0

    def _calculate_pressing_success(self, pressing_events: List[Dict]) -> float:
        """
        Calculate pressing success rate by counting pressing events that
        resulted in possession gain (either marked explicitly or followed
        by a possession gain within a short time window).
        """
        if not pressing_events:
            return 0.0

        successful = 0
        total = len(pressing_events)

        # Sort by timestamp to check temporal sequences
        sorted_events = sorted(pressing_events, key=lambda e: e.get('timestamp', e.get('time', 0)))

        for i, event in enumerate(sorted_events):
            # Check explicit outcome
            outcome = event.get('outcome', event.get('result', ''))
            if outcome in ('success', 'possession_gained', 'won', 'turnover_won'):
                successful += 1
                continue

            # Check if a subsequent event within 5 seconds indicates possession gain
            event_time = event.get('timestamp', event.get('time', 0))
            gained_possession = False

            for j in range(i + 1, min(i + 5, len(sorted_events))):
                next_event = sorted_events[j]
                next_time = next_event.get('timestamp', next_event.get('time', 0))

                if next_time - event_time > 5:
                    break

                next_outcome = next_event.get('outcome', next_event.get('result', ''))
                if next_outcome in ('possession_gained', 'success', 'won'):
                    gained_possession = True
                    break

            if gained_possession:
                successful += 1

        return successful / total if total > 0 else 0.0


class AttackingPatternRecognizer:
    """Recognizes attacking patterns and creativity"""

    def extract_patterns(self, results: List[Dict], match_id: str) -> List[Dict]:
        patterns = []

        for result in results:
            if 'events' in result:
                attacking_events = [e for e in result['events'] if isinstance(e, dict) and e.get('type') in ['attack', 'shot', 'chance', 'key_pass', 'dribble']]

                if attacking_events:
                    pattern = {
                        'type': 'attacking',
                        'match_id': match_id,
                        'timestamp': result.get('timestamp', 0),
                        'attack_speed': self._calculate_attack_speed(attacking_events),
                        'direction_bias': self._calculate_direction_bias(attacking_events),
                        'creativity_score': self._calculate_creativity_score(attacking_events),
                        'finishing_quality': self._calculate_finishing_quality(attacking_events),
                        'success_rate': self._calculate_finishing_quality(attacking_events)
                    }
                    patterns.append(pattern)

        return patterns

    def _calculate_attack_speed(self, attacking_events: List[Dict]) -> float:
        """
        Calculate average forward ball movement per second during attacks.
        Uses position deltas between consecutive attacking events.
        Normalized to [0, 1] where 1 represents very fast attacks.
        """
        if len(attacking_events) < 2:
            return 0.5

        sorted_events = sorted(attacking_events, key=lambda e: e.get('timestamp', e.get('time', 0)))

        speeds = []
        for i in range(1, len(sorted_events)):
            prev = sorted_events[i - 1]
            curr = sorted_events[i]

            prev_x = prev.get('x', prev.get('end_x', prev.get('position_x', None)))
            curr_x = curr.get('x', curr.get('end_x', curr.get('position_x', None)))
            prev_time = prev.get('timestamp', prev.get('time', 0))
            curr_time = curr.get('timestamp', curr.get('time', 0))

            if prev_x is None or curr_x is None:
                continue

            time_delta = curr_time - prev_time
            if time_delta <= 0:
                continue

            # Forward movement (positive x direction = towards opponent goal)
            forward_movement = curr_x - prev_x
            if forward_movement > 0:
                speed = forward_movement / time_delta
                speeds.append(speed)

        if not speeds:
            # Fallback: use speed field if available
            explicit_speeds = [e.get('speed', e.get('attack_speed', None)) for e in attacking_events]
            explicit_speeds = [s for s in explicit_speeds if s is not None]
            if explicit_speeds:
                avg_speed = np.mean(explicit_speeds)
                return float(np.clip(avg_speed / 30.0, 0.0, 1.0))
            return 0.5

        avg_speed = np.mean(speeds)

        # Normalize: assume max realistic speed ~30 units/second on a 100-unit pitch
        normalized = np.clip(avg_speed / 30.0, 0.0, 1.0)
        return float(normalized)

    def _calculate_direction_bias(self, attacking_events: List[Dict]) -> float:
        """
        Measure how much attacks favor left, right, or center.
        Returns abs(left_ratio - right_ratio) as an asymmetry measure.
        0 = perfectly balanced, 1 = completely one-sided.
        """
        left_count = 0
        right_count = 0
        center_count = 0

        for event in attacking_events:
            y = event.get('y', event.get('position_y', event.get('location_y', None)))

            if y is None:
                # Try explicit direction
                direction = event.get('direction', event.get('side', ''))
                if direction in ('left', 'l'):
                    left_count += 1
                elif direction in ('right', 'r'):
                    right_count += 1
                else:
                    center_count += 1
                continue

            # Divide pitch width (0-100) into thirds
            if y < 33.3:
                left_count += 1
            elif y > 66.6:
                right_count += 1
            else:
                center_count += 1

        total = left_count + right_count + center_count
        if total == 0:
            return 0.0

        left_ratio = left_count / total
        right_ratio = right_count / total

        asymmetry = abs(left_ratio - right_ratio)
        return float(asymmetry)

    def _calculate_creativity_score(self, attacking_events: List[Dict]) -> float:
        """
        Count unique attack patterns (sequences of positions/event types).
        More variety in attack approaches = higher creativity.
        Normalized to [0, 1].
        """
        if not attacking_events:
            return 0.0

        # Build attack sequence signatures
        signatures = set()

        for event in attacking_events:
            # Create a signature from available features
            components = []

            # Position bucket
            x = event.get('x', event.get('position_x', None))
            y = event.get('y', event.get('position_y', None))
            if x is not None:
                components.append(f"x{int(x // 20)}")
            if y is not None:
                components.append(f"y{int(y // 33)}")

            # Event sub-type
            sub_type = event.get('sub_type', event.get('technique', event.get('play_pattern', '')))
            if sub_type:
                components.append(str(sub_type))

            # Body part
            body_part = event.get('body_part', '')
            if body_part:
                components.append(str(body_part))

            if components:
                sig = "|".join(components)
                signatures.add(sig)

        unique_patterns = len(signatures)
        total_events = len(attacking_events)

        # Creativity ratio: unique patterns / total events
        # More unique patterns relative to total = more creative
        # Cap at 1.0
        creativity = min(1.0, unique_patterns / max(1, total_events))

        # Scale up slightly since perfect creativity (all unique) is unlikely
        # and 0.3-0.5 diversity should still score well
        creativity = min(1.0, creativity * 1.5)

        return float(creativity)

    def _calculate_finishing_quality(self, attacking_events: List[Dict]) -> float:
        """
        Ratio of goals to total shots/chances.
        """
        if not attacking_events:
            return 0.0

        goals = 0
        shots_and_chances = 0

        for event in attacking_events:
            etype = event.get('type', '')
            outcome = event.get('outcome', event.get('result', ''))

            if etype in ('shot', 'chance', 'attack'):
                shots_and_chances += 1
                if outcome in ('goal', 'scored') or event.get('goal', False):
                    goals += 1
            elif etype == 'goal':
                goals += 1
                shots_and_chances += 1

        if shots_and_chances == 0:
            return 0.0

        return float(goals / shots_and_chances)


class DefensivePatternRecognizer:
    """Recognizes defensive patterns and solidity"""

    def extract_patterns(self, results: List[Dict], match_id: str) -> List[Dict]:
        patterns = []

        for result in results:
            if 'events' in result:
                defensive_events = [e for e in result['events'] if isinstance(e, dict) and e.get('type') in ['tackle', 'interception', 'clearance', 'block', 'defensive']]

                if defensive_events:
                    pattern = {
                        'type': 'defensive',
                        'match_id': match_id,
                        'timestamp': result.get('timestamp', 0),
                        'defensive_solidity': self._calculate_defensive_solidity(defensive_events, result),
                        'pressure_resistance': self._calculate_pressure_resistance(defensive_events, result),
                        'recovery_speed': self._calculate_recovery_speed(defensive_events),
                        'success_rate': self._calculate_defensive_solidity(defensive_events, result)
                    }
                    patterns.append(pattern)

        return patterns

    def _calculate_defensive_solidity(self, defensive_events: List[Dict], result: Dict = None) -> float:
        """
        Calculate defensive solidity as inverse of goals conceded per defensive
        action. High tackles/interceptions and low goals conceded = solid defense.
        """
        successful_defensive_actions = 0
        total_defensive_actions = len(defensive_events)

        for event in defensive_events:
            outcome = event.get('outcome', event.get('result', ''))
            if outcome in ('success', 'won', 'complete', 'cleared'):
                successful_defensive_actions += 1
            elif outcome == '':
                # If no explicit outcome, count it as partial success
                successful_defensive_actions += 0.5

        # Get goals conceded from the result context
        goals_conceded = 0
        if result is not None:
            goals_conceded = result.get('goals_conceded', result.get('score_against', 0))

        if total_defensive_actions == 0:
            return 0.5

        # Base solidity from successful actions ratio
        action_success_ratio = successful_defensive_actions / total_defensive_actions

        # Penalty for goals conceded relative to defensive actions
        # More defensive actions per goal conceded = more solid
        if goals_conceded > 0:
            actions_per_goal = total_defensive_actions / goals_conceded
            conceded_factor = min(1.0, actions_per_goal / 15.0)  # 15 actions per goal is considered solid
        else:
            conceded_factor = 1.0  # No goals conceded = perfect

        solidity = (action_success_ratio * 0.6) + (conceded_factor * 0.4)
        return float(np.clip(solidity, 0.0, 1.0))

    def _calculate_pressure_resistance(self, defensive_events: List[Dict], result: Dict = None) -> float:
        """
        Measure how often the team maintains possession under pressing events.
        Looks at defensive events where the team retained the ball afterward.
        """
        if not defensive_events:
            return 0.5

        resistance_events = 0
        total_pressure_events = 0

        for event in defensive_events:
            # Count events that represent being under pressure
            is_under_pressure = event.get('under_pressure', False)
            event_type = event.get('type', '')

            # Interceptions and successful tackles under pressure show resistance
            if is_under_pressure or event_type in ('interception', 'tackle', 'block'):
                total_pressure_events += 1

                outcome = event.get('outcome', event.get('result', ''))
                retained = event.get('possession_retained', event.get('kept_possession', None))

                if retained is True or outcome in ('success', 'won', 'complete'):
                    resistance_events += 1
                elif retained is None and outcome not in ('failure', 'lost', 'failed'):
                    # Ambiguous -- count as partial
                    resistance_events += 0.5

        if total_pressure_events == 0:
            # Fallback: use overall pass accuracy from result as proxy
            if result is not None:
                pass_acc = result.get('pass_accuracy', result.get('pass_success_rate', None))
                if pass_acc is not None:
                    return float(np.clip(float(pass_acc) / 100.0 if float(pass_acc) > 1 else float(pass_acc), 0.0, 1.0))
            return 0.5

        return float(np.clip(resistance_events / total_pressure_events, 0.0, 1.0))

    def _calculate_recovery_speed(self, defensive_events: List[Dict]) -> float:
        """
        Calculate average time between losing possession and regaining
        defensive shape by looking at timestamps of defensive recovery events.
        Faster recovery = higher score. Normalized to [0, 1].
        """
        if len(defensive_events) < 2:
            return 0.5

        recovery_times = []
        sorted_events = sorted(defensive_events, key=lambda e: e.get('timestamp', e.get('time', 0)))

        # Look for possession-loss -> defensive-action pairs
        for i, event in enumerate(sorted_events):
            event_time = event.get('timestamp', event.get('time', 0))

            # Check if this event has a recovery_time field
            recovery_time = event.get('recovery_time', None)
            if recovery_time is not None:
                recovery_times.append(float(recovery_time))
                continue

            # Otherwise estimate from gaps between defensive actions
            # Quick successive defensive actions suggest fast recovery
            if i > 0:
                prev_time = sorted_events[i - 1].get('timestamp', sorted_events[i - 1].get('time', 0))
                gap = event_time - prev_time
                if 0 < gap < 30:  # Only consider reasonable gaps (< 30 seconds)
                    recovery_times.append(gap)

        if not recovery_times:
            return 0.5

        avg_recovery = np.mean(recovery_times)

        # Normalize: 0 seconds = perfect (1.0), 15+ seconds = slow (0.0)
        normalized = max(0.0, min(1.0, 1.0 - (avg_recovery / 15.0)))
        return float(normalized)


class TransitionPatternRecognizer:
    """Recognizes transition patterns and speed"""

    def extract_patterns(self, results: List[Dict], match_id: str) -> List[Dict]:
        patterns = []

        for result in results:
            if 'events' in result:
                transition_events = [e for e in result['events'] if isinstance(e, dict) and e.get('type') in ['transition', 'counter_attack', 'fast_break']]

                if transition_events:
                    pattern = {
                        'type': 'transition',
                        'match_id': match_id,
                        'timestamp': result.get('timestamp', 0),
                        'transition_speed': self._calculate_transition_speed(transition_events),
                        'transition_efficiency': self._calculate_transition_efficiency(transition_events),
                        'counter_attack_frequency': len(transition_events),
                        'success_rate': self._calculate_transition_efficiency(transition_events)
                    }
                    patterns.append(pattern)

        return patterns

    def _calculate_transition_speed(self, transition_events: List[Dict]) -> float:
        """
        Calculate average forward ball movement speed during transition events.
        Uses start/end positions and time to derive speed. Normalized to [0, 1].
        """
        if not transition_events:
            return 0.5

        speeds = []

        for event in transition_events:
            # Try explicit speed field
            speed = event.get('speed', event.get('transition_speed', None))
            if speed is not None:
                speeds.append(float(speed))
                continue

            # Calculate from positions and time
            start_x = event.get('start_x', event.get('x', None))
            end_x = event.get('end_x', None)
            duration = event.get('duration', event.get('time_elapsed', None))

            if start_x is not None and end_x is not None and duration is not None and duration > 0:
                forward_dist = end_x - start_x
                if forward_dist > 0:
                    speeds.append(forward_dist / duration)

        if not speeds:
            return 0.5

        avg_speed = np.mean(speeds)
        # Normalize: 0 = slow, 40+ units/sec = very fast
        return float(np.clip(avg_speed / 40.0, 0.0, 1.0))

    def _calculate_transition_efficiency(self, transition_events: List[Dict]) -> float:
        """
        Ratio of transitions that result in shots/chances to total transitions.
        """
        if not transition_events:
            return 0.0

        productive_transitions = 0

        for event in transition_events:
            outcome = event.get('outcome', event.get('result', ''))

            # Check if transition led to a shot or chance
            if outcome in ('shot', 'chance', 'goal', 'scored', 'shot_on_target', 'key_pass'):
                productive_transitions += 1
                continue

            # Check boolean flags
            if event.get('led_to_shot', False) or event.get('led_to_chance', False) or event.get('led_to_goal', False):
                productive_transitions += 1
                continue

            # Check success flag
            if outcome in ('success', 'complete') and event.get('end_zone', '') in ('attacking_third', 'box', 'penalty_area'):
                productive_transitions += 1

        return float(productive_transitions / len(transition_events))


class SetPiecePatternRecognizer:
    """Recognizes set piece patterns and effectiveness"""

    def extract_patterns(self, results: List[Dict], match_id: str) -> List[Dict]:
        patterns = []

        for result in results:
            if 'events' in result:
                set_piece_events = [e for e in result['events'] if isinstance(e, dict) and e.get('type') in ['corner', 'free_kick', 'penalty', 'set_piece', 'throw_in']]

                if set_piece_events:
                    pattern = {
                        'type': 'set_piece',
                        'match_id': match_id,
                        'timestamp': result.get('timestamp', 0),
                        'set_piece_effectiveness': self._calculate_set_piece_effectiveness(set_piece_events),
                        'variation_frequency': self._calculate_variation_frequency(set_piece_events),
                        'conversion_rate': self._calculate_conversion_rate(set_piece_events),
                        'success_rate': self._calculate_set_piece_effectiveness(set_piece_events)
                    }
                    patterns.append(pattern)

        return patterns

    def _calculate_set_piece_effectiveness(self, set_piece_events: List[Dict]) -> float:
        """
        Calculate set piece effectiveness as the ratio of set pieces that
        resulted in goals or clear chances to total set pieces.
        """
        if not set_piece_events:
            return 0.0

        effective_count = 0

        for event in set_piece_events:
            outcome = event.get('outcome', event.get('result', ''))

            # Goal or chance created from set piece
            if outcome in ('goal', 'scored', 'chance_created', 'shot_on_target', 'shot', 'assist'):
                effective_count += 1
            elif event.get('goal', False) or event.get('chance_created', False):
                effective_count += 1
            elif event.get('led_to_shot', False):
                effective_count += 1

        return float(effective_count / len(set_piece_events))

    def _calculate_variation_frequency(self, set_piece_events: List[Dict]) -> float:
        """
        Count distinct set piece delivery types / total set pieces.
        More variation in delivery = higher score.
        """
        if not set_piece_events:
            return 0.0

        delivery_types = set()

        for event in set_piece_events:
            # Build delivery signature from available attributes
            components = []

            delivery = event.get('delivery', event.get('technique', event.get('sub_type', '')))
            if delivery:
                components.append(str(delivery))

            target_zone = event.get('target_zone', event.get('target', ''))
            if target_zone:
                components.append(str(target_zone))

            set_piece_type = event.get('type', '')
            if set_piece_type:
                components.append(set_piece_type)

            # Swing direction
            swing = event.get('swing', event.get('curve', ''))
            if swing:
                components.append(str(swing))

            if components:
                sig = "|".join(components)
                delivery_types.add(sig)
            else:
                delivery_types.add('default')

        unique_types = len(delivery_types)
        total = len(set_piece_events)

        # Ratio of unique types to total events, capped at 1.0
        return float(min(1.0, unique_types / max(1, total)))

    def _calculate_conversion_rate(self, set_piece_events: List[Dict]) -> float:
        """
        Goals from set pieces / total set pieces.
        """
        if not set_piece_events:
            return 0.0

        goals = 0

        for event in set_piece_events:
            outcome = event.get('outcome', event.get('result', ''))

            if outcome in ('goal', 'scored'):
                goals += 1
            elif event.get('goal', False):
                goals += 1

        return float(goals / len(set_piece_events))


# Global instance
tactical_dna_analyzer = TacticalDNAAnalyzer()
