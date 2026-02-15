"""
Advanced Formation Analyzer
===========================

This module provides sophisticated formation detection and analysis including:
- ML-based formation detection with confidence scoring
- Dynamic formation tracking and stability analysis
- Formation effectiveness evaluation
- Formation transition detection
- Position-specific analysis
- Formation comparison and matching

Enhanced with:
- K-means clustering for player grouping
- DBSCAN for outlier detection
- Confidence scoring based on multiple factors
- Temporal stability tracking
- Advanced pattern matching
"""

import numpy as np
import logging
from typing import Dict, List, Tuple, Optional, Any
from collections import defaultdict, deque
from dataclasses import dataclass
from sklearn.cluster import KMeans, DBSCAN
from scipy.spatial.distance import cdist

logger = logging.getLogger(__name__)

@dataclass
class FormationDetection:
    """Formation detection result with confidence"""
    formation: str
    confidence: float
    line_counts: List[int]
    player_distribution: Dict[str, List[Tuple[float, float]]]
    stability_score: float
    alternative_formations: List[Tuple[str, float]]

class FormationAnalyzer:
    """
    Advanced formation analyzer with ML-based detection and comprehensive analysis.
    """
    
    def __init__(self):
        # Comprehensive formation database with patterns
        self.known_formations = {
            '4-4-2': {
                'pattern': [4, 4, 2],
                'description': 'Classic balanced formation',
                'strengths': ['balanced', 'solid defense', 'good width'],
                'weaknesses': ['weak in central midfield', 'limited creativity']
            },
            '4-3-3': {
                'pattern': [4, 3, 3],
                'description': 'Attacking formation with width',
                'strengths': ['attacking width', 'midfield control', 'pressing'],
                'weaknesses': ['exposed center', 'requires high fitness']
            },
            '3-5-2': {
                'pattern': [3, 5, 2],
                'description': 'Midfield dominance formation',
                'strengths': ['midfield dominance', 'attacking overloads', 'flexibility'],
                'weaknesses': ['vulnerable to wide attacks', 'requires wing-backs']
            },
            '4-2-3-1': {
                'pattern': [4, 2, 3, 1],
                'description': 'Modern attacking formation',
                'strengths': ['creative midfield', 'solid base', 'attacking options'],
                'weaknesses': ['isolated striker', 'requires technical players']
            },
            '5-3-2': {
                'pattern': [5, 3, 2],
                'description': 'Defensive formation',
                'strengths': ['solid defense', 'counter-attacking', 'compact'],
                'weaknesses': ['limited width', 'isolated forwards']
            },
            '4-1-4-1': {
                'pattern': [4, 1, 4, 1],
                'description': 'Defensive midfield shield',
                'strengths': ['defensive solidity', 'midfield control'],
                'weaknesses': ['limited attacking options', 'isolated striker']
            },
            '3-4-3': {
                'pattern': [3, 4, 3],
                'description': 'Attacking with three at back',
                'strengths': ['attacking width', 'numerical advantage forward'],
                'weaknesses': ['vulnerable defense', 'requires high fitness']
            },
            '4-5-1': {
                'pattern': [4, 5, 1],
                'description': 'Defensive midfield block',
                'strengths': ['defensive solidity', 'midfield control'],
                'weaknesses': ['limited attacking threat', 'isolated striker']
            }
        }
        
        # Formation history for stability tracking
        self.formation_history: Dict[str, deque] = defaultdict(lambda: deque(maxlen=100))
        self.detection_cache = {}
        self.cache_ttl = 30
        
    def detect_formation(self, player_positions: List[Tuple[float, float]], 
                        field_analyzer) -> Optional[Dict[str, str]]:
        """
        Detect team formation with enhanced ML-based approach.
        
        Args:
            player_positions: List of (x, y) player positions
            field_analyzer: Field analyzer for coordinate conversion
            
        Returns:
            Dictionary with team formations or None if detection fails
        """
        try:
            if len(player_positions) < 8:
                logger.warning(f"Insufficient players for formation detection: {len(player_positions)}")
                return None
            
            # Convert to field coordinates
            field_positions = []
            for pos in player_positions:
                field_pos = field_analyzer.pixel_to_field_coords(pos)
                if field_pos is not None:
                    field_positions.append(field_pos)
            
            if len(field_positions) < 8:
                logger.warning("Insufficient valid field positions")
                return None
            
            # Separate teams using advanced clustering
            team1_positions, team2_positions = self._separate_teams_advanced(field_positions)
            
            if len(team1_positions) < 4 or len(team2_positions) < 4:
                logger.warning("Insufficient players per team after separation")
                return None
            
            # Detect formation for each team with confidence
            formation1_detection = self._analyze_team_formation_advanced(team1_positions, 'team1')
            formation2_detection = self._analyze_team_formation_advanced(team2_positions, 'team2')
            
            result = {
                'team1': formation1_detection.formation if formation1_detection else 'unknown',
                'team2': formation2_detection.formation if formation2_detection else 'unknown'
            }
            
            # Store detection results for analysis
            if formation1_detection:
                self.formation_history['team1'].append(formation1_detection)
            if formation2_detection:
                self.formation_history['team2'].append(formation2_detection)
            
            return result
            
        except Exception as e:
            logger.error(f"Formation detection error: {e}", exc_info=True)
            return None
    
    def _separate_teams_advanced(self, positions: List[Tuple[float, float]]) -> Tuple[List[Tuple[float, float]], List[Tuple[float, float]]]:
        """
        Separate players into teams using advanced clustering.
        Uses K-means clustering for more accurate team separation.
        """
        if len(positions) < 8:
            # Fallback to simple median split
            x_coords = [pos[0] for pos in positions]
            median_x = np.median(x_coords)
            team1 = [pos for pos in positions if pos[0] < median_x]
            team2 = [pos for pos in positions if pos[0] >= median_x]
            return team1, team2
        
        # Use K-means clustering for better separation
        positions_array = np.array(positions)
        kmeans = KMeans(n_clusters=2, random_state=42, n_init=10)
        labels = kmeans.fit_predict(positions_array)
        
        team1 = [positions[i] for i in range(len(positions)) if labels[i] == 0]
        team2 = [positions[i] for i in range(len(positions)) if labels[i] == 1]
        
        # Ensure roughly equal distribution
        if abs(len(team1) - len(team2)) > 4:
            # Fallback to median split if clustering is unbalanced
            x_coords = [pos[0] for pos in positions]
            median_x = np.median(x_coords)
            team1 = [pos for pos in positions if pos[0] < median_x]
            team2 = [pos for pos in positions if pos[0] >= median_x]
        
        return team1, team2
    
    def _analyze_team_formation_advanced(self, team_positions: List[Tuple[float, float]], 
                                        team_id: str) -> Optional[FormationDetection]:
        """
        Analyze team formation using advanced algorithms with confidence scoring.
        """
        if len(team_positions) < 6:
            return None
        
        try:
            # Sort positions by X coordinate (field length)
            sorted_positions = sorted(team_positions, key=lambda p: p[0])
            
            # Use DBSCAN to identify defensive lines (handles outliers better)
            positions_array = np.array(sorted_positions)
            x_coords = positions_array[:, 0]
            
            # Group into lines using adaptive threshold
            lines = self._group_into_lines_advanced(sorted_positions, x_coords)
            
            if not lines or len(lines) < 2:
                return None
            
            line_counts = [len(line) for line in lines]
            line_counts_sorted = sorted(line_counts, reverse=True)
            
            # Match to known formations with confidence scoring
            best_match, confidence, alternatives = self._match_formation_advanced(
                line_counts_sorted, team_positions
            )
            
            # Calculate stability score based on history
            stability_score = self._calculate_stability_score(team_id, best_match)
            
            # Create detection result
            detection = FormationDetection(
                formation=best_match,
                confidence=confidence,
                line_counts=line_counts_sorted,
                player_distribution={f'line_{i}': line for i, line in enumerate(lines)},
                stability_score=stability_score,
                alternative_formations=alternatives
            )
            
            return detection
            
        except Exception as e:
            logger.error(f"Advanced formation analysis error: {e}", exc_info=True)
            return None
    
    def _group_into_lines_advanced(self, positions: List[Tuple[float, float]], 
                                   x_coords: np.ndarray) -> List[List[Tuple[float, float]]]:
        """
        Group players into defensive lines using advanced clustering.
        Uses DBSCAN for better outlier handling and adaptive thresholds.
        """
        if len(positions) < 2:
            return [positions]
        
        # Use DBSCAN to cluster by X coordinate
        x_coords_2d = x_coords.reshape(-1, 1)
        clustering = DBSCAN(eps=8.0, min_samples=2).fit(x_coords_2d)
        
        lines = defaultdict(list)
        for i, label in enumerate(clustering.labels_):
            if label != -1:  # Not noise
                lines[label].append(positions[i])
        
        # Convert to list and sort by average X coordinate
        line_list = list(lines.values())
        line_list.sort(key=lambda line: np.mean([p[0] for p in line]))
        
        # Handle noise points (outliers) - assign to nearest line
        for i, label in enumerate(clustering.labels_):
            if label == -1:  # Noise point
                # Find nearest line
                pos = positions[i]
                min_dist = float('inf')
                nearest_line_idx = 0
                for j, line in enumerate(line_list):
                    avg_x = np.mean([p[0] for p in line])
                    dist = abs(pos[0] - avg_x)
                    if dist < min_dist:
                        min_dist = dist
                        nearest_line_idx = j
                line_list[nearest_line_idx].append(pos)
        
        return line_list if line_list else [positions]
    
    def _match_formation_advanced(self, line_counts: List[int], 
                                  team_positions: List[Tuple[float, float]]) -> Tuple[str, float, List[Tuple[str, float]]]:
        """
        Match line counts to known formations with confidence scoring and alternatives.
        """
        best_match = 'unknown'
        best_confidence = 0.0
        alternatives = []
        
        # Normalize line counts (handle variations in player count)
        total_players = sum(line_counts)
        if total_players < 8:
            return 'unknown', 0.0, []
        
        # Try exact match first
        pattern = tuple(line_counts)
        for formation_name, formation_data in self.known_formations.items():
            formation_pattern = tuple(formation_data['pattern'])
            
            # Exact match
            if pattern == formation_pattern:
                confidence = 0.95
                if confidence > best_confidence:
                    best_match = formation_name
                    best_confidence = confidence
                alternatives.append((formation_name, confidence))
            
            # Fuzzy match (allow ±1 player per line)
            elif self._fuzzy_match_pattern(pattern, formation_pattern):
                # Calculate similarity
                similarity = self._calculate_pattern_similarity(pattern, formation_pattern)
                confidence = similarity * 0.8  # Lower confidence for fuzzy matches
                
                if confidence > best_confidence:
                    best_match = formation_name
                    best_confidence = confidence
                alternatives.append((formation_name, confidence))
        
        # Sort alternatives by confidence
        alternatives.sort(key=lambda x: x[1], reverse=True)
        
        # If no good match, try to infer from player distribution
        if best_confidence < 0.5:
            inferred = self._infer_formation_from_distribution(team_positions, line_counts)
            if inferred:
                best_match = inferred
                best_confidence = 0.6
        
        return best_match, best_confidence, alternatives[:3]  # Top 3 alternatives
    
    def _fuzzy_match_pattern(self, pattern1: Tuple[int, ...], pattern2: Tuple[int, ...]) -> bool:
        """Check if two patterns match within tolerance"""
        if len(pattern1) != len(pattern2):
            return False
        
        for p1, p2 in zip(pattern1, pattern2):
            if abs(p1 - p2) > 1:  # Allow ±1 player difference
                return False
        return True
    
    def _calculate_pattern_similarity(self, pattern1: Tuple[int, ...], pattern2: Tuple[int, ...]) -> float:
        """Calculate similarity between two patterns"""
        if len(pattern1) != len(pattern2):
            return 0.0
        
        total_diff = sum(abs(p1 - p2) for p1, p2 in zip(pattern1, pattern2))
        max_diff = len(pattern1) * 2  # Maximum possible difference
        
        similarity = 1.0 - (total_diff / max_diff)
        return max(0.0, similarity)
    
    def _infer_formation_from_distribution(self, positions: List[Tuple[float, float]], 
                                          line_counts: List[int]) -> Optional[str]:
        """Infer formation from player distribution when pattern matching fails"""
        if len(positions) < 8:
            return None
        
        # Analyze player distribution characteristics
        x_coords = [p[0] for p in positions]
        y_coords = [p[1] for p in positions]
        
        # Check for wide formation (high Y variance)
        y_variance = np.var(y_coords)
        is_wide = y_variance > 200  # Threshold
        
        # Check for defensive formation (low average X)
        avg_x = np.mean(x_coords)
        is_defensive = avg_x < 40
        
        # Check for attacking formation (high average X)
        is_attacking = avg_x > 65
        
        # Infer based on characteristics
        if is_wide and is_attacking:
            return '4-3-3'
        elif is_wide and is_defensive:
            return '5-3-2'
        elif len(line_counts) == 3 and line_counts[0] >= 4:
            return '4-4-2'
        elif len(line_counts) == 4:
            return '4-2-3-1'
        
        return None
    
    def _calculate_stability_score(self, team_id: str, current_formation: str) -> float:
        """Calculate formation stability score based on history"""
        if team_id not in self.formation_history or not self.formation_history[team_id]:
            return 0.5  # Neutral stability
        
        history = list(self.formation_history[team_id])
        if not history:
            return 0.5
        
        # Count how often this formation appears
        same_formation_count = sum(1 for det in history if det.formation == current_formation)
        total_detections = len(history)
        
        stability = same_formation_count / total_detections if total_detections > 0 else 0.0
        
        return float(stability)
    
    def get_formation_strength(self, formation_data: Dict[str, str]) -> Dict[str, Any]:
        """
        Analyze formation strengths and weaknesses with detailed analysis.
        """
        if not formation_data:
            return {}
        
        analysis = {}
        
        for team, formation in formation_data.items():
            if formation == 'unknown':
                continue
            
            formation_info = self.known_formations.get(formation, {})
            
            analysis[team] = {
                'formation': formation,
                'description': formation_info.get('description', 'Unknown formation'),
                'strengths': formation_info.get('strengths', []),
                'weaknesses': formation_info.get('weaknesses', []),
                'tactical_style': self._determine_tactical_style(formation),
                'recommended_approach': self._get_recommended_approach(formation)
            }
        
        return analysis
    
    def _determine_tactical_style(self, formation: str) -> str:
        """Determine tactical style from formation"""
        attacking_formations = ['4-3-3', '3-4-3', '4-2-3-1']
        defensive_formations = ['5-3-2', '4-5-1', '4-1-4-1']
        balanced_formations = ['4-4-2', '3-5-2']
        
        if formation in attacking_formations:
            return 'attacking'
        elif formation in defensive_formations:
            return 'defensive'
        elif formation in balanced_formations:
            return 'balanced'
        else:
            return 'unknown'
    
    def _get_recommended_approach(self, formation: str) -> Dict[str, str]:
        """Get recommended tactical approach for formation"""
        recommendations = {
            '4-4-2': {
                'attacking': 'Use width and crosses',
                'defending': 'Maintain compact shape'
            },
            '4-3-3': {
                'attacking': 'Exploit wide areas and press high',
                'defending': 'Protect center, force wide'
            },
            '3-5-2': {
                'attacking': 'Overload midfield, use wing-backs',
                'defending': 'Compact block, counter quickly'
            },
            '4-2-3-1': {
                'attacking': 'Creative midfield, support striker',
                'defending': 'Double pivot protection'
            },
            '5-3-2': {
                'attacking': 'Counter-attack, use width',
                'defending': 'Deep block, stay compact'
            }
        }
        
        return recommendations.get(formation, {
            'attacking': 'Adapt based on opponent',
            'defending': 'Maintain shape'
        })
    
    def get_formation_history(self, team_id: str) -> List[FormationDetection]:
        """Get formation detection history for a team"""
        return list(self.formation_history.get(team_id, []))
    
    def get_formation_statistics(self) -> Dict[str, Any]:
        """Get overall formation statistics"""
        stats = {
            'total_detections': 0,
            'formation_frequency': defaultdict(int),
            'average_confidence': defaultdict(list),
            'stability_scores': defaultdict(list)
        }
        
        for team_id, history in self.formation_history.items():
            for detection in history:
                stats['total_detections'] += 1
                stats['formation_frequency'][detection.formation] += 1
                stats['average_confidence'][detection.formation].append(detection.confidence)
                stats['stability_scores'][detection.formation].append(detection.stability_score)
        
        # Calculate averages
        for formation in stats['average_confidence']:
            confidences = stats['average_confidence'][formation]
            stabilities = stats['stability_scores'][formation]
            stats['average_confidence'][formation] = {
                'mean': float(np.mean(confidences)) if confidences else 0.0,
                'std': float(np.std(confidences)) if confidences else 0.0
            }
            stats['stability_scores'][formation] = {
                'mean': float(np.mean(stabilities)) if stabilities else 0.0,
                'std': float(np.std(stabilities)) if stabilities else 0.0
            }
        
        return stats
