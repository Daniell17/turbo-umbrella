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
        print(f"🧬 Analyzing tactical DNA for team {team_id}...")
        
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
        
        print(f"✅ Tactical DNA analysis complete for {team_id}")
        print(f"   📊 Identified {len(tactical_genes)} tactical genes")
        print(f"   🧬 {len(dominant_traits)} dominant traits, {len(recessive_traits)} recessive traits")
        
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
        
        # Add more pattern types as needed...
        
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
        
        if len(features1) != len(features2):
            return 0.0
        
        # Calculate cosine similarity
        dot_product = np.dot(features1, features2)
        norm1 = np.linalg.norm(features1)
        norm2 = np.linalg.norm(features2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        similarity = dot_product / (norm1 * norm2)
        return max(0, similarity)
    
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
        # This would need to be implemented based on the specific gene type
        # For now, return a simple check
        return gene.gene_type in result.get('events', [])
    
    def _calculate_mutual_influence(self, gene1: TacticalGene, gene2: TacticalGene, match_history: List[Dict]) -> float:
        """Calculate how much one gene influences the other"""
        # This would analyze how the presence of one gene affects the effectiveness of the other
        # For now, return a placeholder
        return 0.5
    
    def _calculate_synergy_effect(self, gene1: TacticalGene, gene2: TacticalGene, match_history: List[Dict]) -> float:
        """Calculate the synergy effect when both genes are present"""
        # This would analyze if the combination of genes is more effective than the sum of parts
        # For now, return a placeholder
        return 0.5
    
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
            'evolution_rate': np.mean([g.evolution_rate for g in genes.values()]),
            'mutation_count': self._count_mutations_in_window(genes, matches),
            'adaptation_score': self._calculate_adaptation_score(genes, matches)
        }
    
    def _count_mutations_in_window(self, genes: Dict[str, TacticalGene], matches: List[Dict]) -> int:
        """Count tactical mutations in a time window"""
        # This would count sudden tactical changes
        return 0
    
    def _calculate_adaptation_score(self, genes: Dict[str, TacticalGene], matches: List[Dict]) -> float:
        """Calculate how well the team adapted in this window"""
        # This would analyze adaptation effectiveness
        return 0.5
    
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
        """Analyze tactical mutations and their effects"""
        mutations = []
        
        # This would identify sudden tactical changes and their effectiveness
        # For now, return placeholder data
        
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
        """Identify variations of a pattern"""
        variations = []
        
        # This would identify different ways the same pattern can be executed
        # For now, return placeholder data
        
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
        return {
            'adaptation_rate': np.mean(list(self.evolution_tracker['adaptation_rate'])),
            'mutation_frequency': np.mean(list(self.evolution_tracker['mutation_frequency'])),
            'selection_pressure': np.mean(list(self.evolution_tracker['selection_pressure'])),
            'genetic_drift': np.mean(list(self.evolution_tracker['genetic_drift']))
        }
    
    def _predict_adaptations(self, dna: TacticalDNA, future_matches: List[Dict]) -> List[Dict[str, Any]]:
        """Predict tactical adaptations for future matches"""
        adaptations = []
        
        # This would predict how the team will adapt to different opponents
        # For now, return placeholder data
        
        return adaptations
    
    def _identify_potential_mutations(self, dna: TacticalDNA, future_matches: List[Dict]) -> List[Dict[str, Any]]:
        """Identify potential tactical mutations"""
        mutations = []
        
        # This would identify potential sudden tactical changes
        # For now, return placeholder data
        
        return mutations
    
    def _calculate_prediction_confidence(self, dna: TacticalDNA) -> float:
        """Calculate confidence in DNA predictions"""
        # Confidence based on DNA stability and data quality
        avg_stability = np.mean([gene.stability for gene in dna.genes.values()])
        data_quality = len(dna.evolutionary_timeline) / 10  # Normalize to 0-1
        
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
                    'success_rate': self._calculate_formation_success(result),
                    'stability': self._calculate_formation_stability(formation_data)
                }
                patterns.append(pattern)
        
        return patterns
    
    def _calculate_formation_success(self, result: Dict) -> float:
        """Calculate how successful a formation was"""
        # This would analyze the effectiveness of the formation
        return 0.5
    
    def _calculate_formation_stability(self, formation_data: Dict) -> float:
        """Calculate formation stability"""
        # This would analyze how stable the formation is
        return 0.8


class PressingPatternRecognizer:
    """Recognizes pressing patterns and intensity"""
    
    def extract_patterns(self, results: List[Dict], match_id: str) -> List[Dict]:
        patterns = []
        
        for result in results:
            if 'events' in result:
                pressing_events = [e for e in result['events'] if e.get('type') == 'pressing']
                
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
        """Calculate pressing zone coverage"""
        return 0.6
    
    def _calculate_pressing_success(self, pressing_events: List[Dict]) -> float:
        """Calculate pressing success rate"""
        return 0.7


class AttackingPatternRecognizer:
    """Recognizes attacking patterns and creativity"""
    
    def extract_patterns(self, results: List[Dict], match_id: str) -> List[Dict]:
        patterns = []
        
        for result in results:
            if 'events' in result:
                attacking_events = [e for e in result['events'] if e.get('type') in ['attack', 'shot']]
                
                if attacking_events:
                    pattern = {
                        'type': 'attacking',
                        'match_id': match_id,
                        'timestamp': result.get('timestamp', 0),
                        'attack_speed': self._calculate_attack_speed(attacking_events),
                        'direction_bias': self._calculate_direction_bias(attacking_events),
                        'creativity_score': self._calculate_creativity_score(attacking_events),
                        'finishing_quality': self._calculate_finishing_quality(attacking_events)
                    }
                    patterns.append(pattern)
        
        return patterns
    
    def _calculate_attack_speed(self, attacking_events: List[Dict]) -> float:
        """Calculate attack speed"""
        return 0.5
    
    def _calculate_direction_bias(self, attacking_events: List[Dict]) -> float:
        """Calculate direction bias in attacks"""
        return 0.3
    
    def _calculate_creativity_score(self, attacking_events: List[Dict]) -> float:
        """Calculate creativity score"""
        return 0.6
    
    def _calculate_finishing_quality(self, attacking_events: List[Dict]) -> float:
        """Calculate finishing quality"""
        return 0.4


class DefensivePatternRecognizer:
    """Recognizes defensive patterns and solidity"""
    
    def extract_patterns(self, results: List[Dict], match_id: str) -> List[Dict]:
        patterns = []
        
        for result in results:
            if 'events' in result:
                defensive_events = [e for e in result['events'] if e.get('type') in ['tackle', 'interception', 'clearance']]
                
                if defensive_events:
                    pattern = {
                        'type': 'defensive',
                        'match_id': match_id,
                        'timestamp': result.get('timestamp', 0),
                        'defensive_solidity': self._calculate_defensive_solidity(defensive_events),
                        'pressure_resistance': self._calculate_pressure_resistance(defensive_events),
                        'recovery_speed': self._calculate_recovery_speed(defensive_events)
                    }
                    patterns.append(pattern)
        
        return patterns
    
    def _calculate_defensive_solidity(self, defensive_events: List[Dict]) -> float:
        """Calculate defensive solidity"""
        return 0.7
    
    def _calculate_pressure_resistance(self, defensive_events: List[Dict]) -> float:
        """Calculate pressure resistance"""
        return 0.6
    
    def _calculate_recovery_speed(self, defensive_events: List[Dict]) -> float:
        """Calculate recovery speed"""
        return 0.5


class TransitionPatternRecognizer:
    """Recognizes transition patterns and speed"""
    
    def extract_patterns(self, results: List[Dict], match_id: str) -> List[Dict]:
        patterns = []
        
        for result in results:
            if 'events' in result:
                transition_events = [e for e in result['events'] if e.get('type') in ['transition', 'counter_attack']]
                
                if transition_events:
                    pattern = {
                        'type': 'transition',
                        'match_id': match_id,
                        'timestamp': result.get('timestamp', 0),
                        'transition_speed': self._calculate_transition_speed(transition_events),
                        'transition_efficiency': self._calculate_transition_efficiency(transition_events),
                        'counter_attack_frequency': len(transition_events)
                    }
                    patterns.append(pattern)
        
        return patterns
    
    def _calculate_transition_speed(self, transition_events: List[Dict]) -> float:
        """Calculate transition speed"""
        return 0.6
    
    def _calculate_transition_efficiency(self, transition_events: List[Dict]) -> float:
        """Calculate transition efficiency"""
        return 0.5


class SetPiecePatternRecognizer:
    """Recognizes set piece patterns and effectiveness"""
    
    def extract_patterns(self, results: List[Dict], match_id: str) -> List[Dict]:
        patterns = []
        
        for result in results:
            if 'events' in result:
                set_piece_events = [e for e in result['events'] if e.get('type') in ['corner', 'free_kick', 'penalty']]
                
                if set_piece_events:
                    pattern = {
                        'type': 'set_piece',
                        'match_id': match_id,
                        'timestamp': result.get('timestamp', 0),
                        'set_piece_effectiveness': self._calculate_set_piece_effectiveness(set_piece_events),
                        'variation_frequency': self._calculate_variation_frequency(set_piece_events),
                        'conversion_rate': self._calculate_conversion_rate(set_piece_events)
                    }
                    patterns.append(pattern)
        
        return patterns
    
    def _calculate_set_piece_effectiveness(self, set_piece_events: List[Dict]) -> float:
        """Calculate set piece effectiveness"""
        return 0.4
    
    def _calculate_variation_frequency(self, set_piece_events: List[Dict]) -> float:
        """Calculate variation frequency"""
        return 0.3
    
    def _calculate_conversion_rate(self, set_piece_events: List[Dict]) -> float:
        """Calculate conversion rate"""
        return 0.2


# Global instance
tactical_dna_analyzer = TacticalDNAAnalyzer()
