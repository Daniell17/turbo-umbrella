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
- Cross-line-count fuzzy matching
- Formation effectiveness correlation with match events

Enhanced with:
- K-means clustering for player grouping (multi-seed for balanced splits)
- DBSCAN for outlier detection
- Confidence scoring based on multiple factors
- Temporal stability tracking with sliding window
- Advanced pattern matching across different line structures
- Jersey color hint support for team separation
"""

import time
import numpy as np
import logging
from typing import Dict, List, Tuple, Optional, Any
from collections import defaultdict, deque, Counter
from dataclasses import dataclass, field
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
    timestamp: float = 0.0


@dataclass
class FormationTransition:
    """Represents a detected formation change"""
    old_formation: str
    new_formation: str
    timestamp: float
    confidence: float
    detection_index: int


@dataclass
class MatchEvent:
    """A match event used for effectiveness tracking"""
    event_type: str  # 'goal_for', 'goal_against', 'shot_on_target', 'shot_on_target_against'
    timestamp: float
    team_id: str


class FormationAnalyzer:
    """
    Advanced formation analyzer with ML-based detection and comprehensive analysis.
    """

    # Sliding window size for stability calculation
    STABILITY_WINDOW_SIZE = 20
    # Sliding window for temporal formation voting (majority over last N frames)
    FORMATION_VOTE_WINDOW_SIZE = 25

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
            },
            '4-1-2-1-2': {
                'pattern': [4, 1, 2, 1, 2],
                'description': 'Diamond midfield with narrow shape',
                'strengths': ['central control', 'quick combinations', 'strong through the middle'],
                'weaknesses': ['lacks width', 'vulnerable on the flanks', 'requires disciplined fullbacks']
            },
            '3-4-1-2': {
                'pattern': [3, 4, 1, 2],
                'description': 'Attacking with CAM behind two strikers',
                'strengths': ['creative overload', 'wing-back width', 'dual striker threat'],
                'weaknesses': ['exposed back three', 'wing-backs must cover entire flank']
            },
            '4-4-1-1': {
                'pattern': [4, 4, 1, 1],
                'description': 'With second striker supporting lone forward',
                'strengths': ['defensive stability', 'link-up play', 'pressing from front'],
                'weaknesses': ['can be narrow', 'relies on second striker creativity']
            },
            '3-1-4-2': {
                'pattern': [3, 1, 4, 2],
                'description': 'Wide midfield with holding player',
                'strengths': ['midfield width', 'defensive anchor', 'two-striker attack'],
                'weaknesses': ['gaps between defense and midfield', 'requires elite holding midfielder']
            },
            '4-3-2-1': {
                'pattern': [4, 3, 2, 1],
                'description': 'Christmas tree formation',
                'strengths': ['midfield congestion', 'creative support for striker', 'solid defensive base'],
                'weaknesses': ['lacks width', 'slow buildup', 'dependent on fullbacks for width']
            }
        }

        # Formation history for stability tracking
        self.formation_history: Dict[str, deque] = defaultdict(lambda: deque(maxlen=100))
        self.detection_cache = {}
        self.cache_ttl = 30

        # Match events for effectiveness tracking
        self._match_events: List[MatchEvent] = []
        # Map timestamps to active formations: {team_id: [(timestamp, formation), ...]}
        self._formation_timeline: Dict[str, List[Tuple[float, str]]] = defaultdict(list)
        # Sliding window of per-frame formation labels for temporal voting (stable formation)
        self._formation_vote_window: Dict[str, deque] = defaultdict(
            lambda: deque(maxlen=FormationAnalyzer.FORMATION_VOTE_WINDOW_SIZE)
        )

    def detect_formation(self, player_positions: List[Tuple[float, float]],
                         field_analyzer,
                         jersey_color_labels: Optional[List[int]] = None,
                         timestamp: Optional[float] = None,
                         positions_are_pixels: bool = False) -> Optional[Dict[str, str]]:
        """
        Detect team formation with enhanced ML-based approach.

        Args:
            player_positions: List of (x, y) player positions
            field_analyzer: Field analyzer for coordinate conversion
            jersey_color_labels: Optional list of 0/1 labels per player from
                jersey color classification. Same length as player_positions.
                If provided, used as a strong hint for team separation.
            timestamp: Optional timestamp for this detection frame.

        Returns:
            Dictionary with team formations or None if detection fails
        """
        try:
            if len(player_positions) < 8:
                logger.warning(f"Insufficient players for formation detection: {len(player_positions)}")
                return None

            ts = timestamp if timestamp is not None else time.time()

            # The video pipeline already passes pitch metres. Projecting those
            # through the homography again collapses every player into a corner.
            field_positions = []
            valid_indices = []
            for idx, pos in enumerate(player_positions):
                if positions_are_pixels and field_analyzer is not None:
                    field_pos = field_analyzer.pixel_to_field_coords(pos)
                    if field_pos is None:
                        continue
                else:
                    field_pos = (float(pos[0]), float(pos[1]))
                field_positions.append(field_pos)
                valid_indices.append(idx)

            if len(field_positions) < 8:
                logger.warning("Insufficient valid field positions")
                return None

            # Build jersey hints for valid positions only
            valid_jersey_hints = None
            if jersey_color_labels is not None and len(jersey_color_labels) == len(player_positions):
                valid_jersey_hints = [jersey_color_labels[i] for i in valid_indices]

            # Separate teams using advanced clustering
            team1_positions, team2_positions = self._separate_teams_advanced(
                field_positions, jersey_color_hints=valid_jersey_hints
            )

            if len(team1_positions) < 4 or len(team2_positions) < 4:
                logger.warning("Insufficient players per team after separation")
                return None

            # The side with the smaller mean x defends the left goal and attacks +x.
            mean1 = float(np.mean([p[0] for p in team1_positions])) if team1_positions else 52.5
            mean2 = float(np.mean([p[0] for p in team2_positions])) if team2_positions else 52.5

            # Detect formation for each team with confidence (raw per-frame result)
            formation1_detection = self._analyze_team_formation_advanced(
                team1_positions, 'team1', ts, attack_positive_x=mean1 <= mean2
            )
            formation2_detection = self._analyze_team_formation_advanced(
                team2_positions, 'team2', ts, attack_positive_x=mean2 < mean1
            )

            raw1 = formation1_detection.formation if formation1_detection else 'unknown'
            raw2 = formation2_detection.formation if formation2_detection else 'unknown'

            # Temporal voting: append raw and take majority over sliding window
            self._formation_vote_window['team1'].append(raw1)
            self._formation_vote_window['team2'].append(raw2)
            stable_team1 = self._formation_mode(self._formation_vote_window['team1'])
            stable_team2 = self._formation_mode(self._formation_vote_window['team2'])

            result = {
                'team1': stable_team1,
                'team2': stable_team2
            }

            # Store detection results with stable formation and confidence from window agreement
            if formation1_detection:
                win1 = list(self._formation_vote_window['team1'])
                agreement1 = win1.count(stable_team1) / len(win1) if win1 else 0.0
                conf1 = 0.7 * formation1_detection.confidence + 0.3 * agreement1
                det1 = FormationDetection(
                    formation=stable_team1,
                    confidence=min(1.0, conf1),
                    line_counts=formation1_detection.line_counts,
                    player_distribution=formation1_detection.player_distribution,
                    stability_score=formation1_detection.stability_score,
                    alternative_formations=formation1_detection.alternative_formations,
                    timestamp=ts
                )
                self.formation_history['team1'].append(det1)
                self._formation_timeline['team1'].append((ts, stable_team1))
            if formation2_detection:
                win2 = list(self._formation_vote_window['team2'])
                agreement2 = win2.count(stable_team2) / len(win2) if win2 else 0.0
                conf2 = 0.7 * formation2_detection.confidence + 0.3 * agreement2
                det2 = FormationDetection(
                    formation=stable_team2,
                    confidence=min(1.0, conf2),
                    line_counts=formation2_detection.line_counts,
                    player_distribution=formation2_detection.player_distribution,
                    stability_score=formation2_detection.stability_score,
                    alternative_formations=formation2_detection.alternative_formations,
                    timestamp=ts
                )
                self.formation_history['team2'].append(det2)
                self._formation_timeline['team2'].append((ts, stable_team2))

            return result

        except Exception as e:
            logger.error(f"Formation detection error: {e}", exc_info=True)
            return None

    def _formation_mode(self, window: deque) -> str:
        """Return the most common formation in the sliding window (stable formation)."""
        if not window:
            return 'unknown'
        counts = Counter(window)
        return counts.most_common(1)[0][0]

    def _separate_teams_advanced(
        self,
        positions: List[Tuple[float, float]],
        jersey_color_hints: Optional[List[int]] = None
    ) -> Tuple[List[Tuple[float, float]], List[Tuple[float, float]]]:
        """
        Separate players into teams using advanced clustering.

        Uses K-means clustering with multiple seeds to find the most balanced
        split. If jersey_color_hints are provided, they are used as a strong
        prior for team assignment.
        """
        # If we have jersey color hints, use them directly
        if jersey_color_hints is not None and len(jersey_color_hints) == len(positions):
            team0 = [pos for pos, label in zip(positions, jersey_color_hints) if label == 0]
            team1 = [pos for pos, label in zip(positions, jersey_color_hints) if label == 1]
            # Only trust the hints if the split is reasonable
            if len(team0) >= 4 and len(team1) >= 4 and abs(len(team0) - len(team1)) <= 4:
                return team0, team1
            # Otherwise fall through to spatial clustering
            logger.debug("Jersey color hints produced unbalanced teams, falling back to spatial clustering")

        if len(positions) < 8:
            # Fallback to simple median split
            x_coords = [pos[0] for pos in positions]
            median_x = np.median(x_coords)
            team1 = [pos for pos in positions if pos[0] < median_x]
            team2 = [pos for pos in positions if pos[0] >= median_x]
            return team1, team2

        positions_array = np.array(positions)

        # Try K-means with multiple random seeds and pick the most balanced result
        best_labels = None
        best_imbalance = float('inf')
        seeds_to_try = [42, 0, 7, 13, 99, 123, 256, 1024]

        for seed in seeds_to_try:
            kmeans = KMeans(n_clusters=2, random_state=seed, n_init=10)
            labels = kmeans.fit_predict(positions_array)
            count_0 = int(np.sum(labels == 0))
            count_1 = int(np.sum(labels == 1))
            imbalance = abs(count_0 - count_1)

            if imbalance < best_imbalance:
                best_imbalance = imbalance
                best_labels = labels.copy()

            # Perfect or near-perfect balance, stop early
            if imbalance <= 1:
                break

        labels = best_labels

        team1 = [positions[i] for i in range(len(positions)) if labels[i] == 0]
        team2 = [positions[i] for i in range(len(positions)) if labels[i] == 1]

        # If still very unbalanced (>4 difference), fall back to median split
        if abs(len(team1) - len(team2)) > 4:
            x_coords = [pos[0] for pos in positions]
            median_x = np.median(x_coords)
            team1 = [pos for pos in positions if pos[0] < median_x]
            team2 = [pos for pos in positions if pos[0] >= median_x]

        return team1, team2

    def _analyze_team_formation_advanced(self, team_positions: List[Tuple[float, float]],
                                         team_id: str,
                                         timestamp: float = 0.0,
                                         attack_positive_x: bool = True) -> Optional[FormationDetection]:
        """
        Analyze team formation using advanced algorithms with confidence scoring.
        """
        if len(team_positions) < 6:
            return None

        try:
            # Group on raw x, then order defense -> attack for this team's goal.
            positions_array = np.array(team_positions)
            x_coords = positions_array[:, 0]
            lines = self._group_into_lines_advanced(team_positions, x_coords)
            if not attack_positive_x:
                lines = list(reversed(lines))
            lines = self._absorb_goalkeeper(lines)

            if not lines or len(lines) < 2:
                return None

            # Depth order is the formation. Sorting by size turns 4-2-3-1 into 4-3-2-1
            # and makes 3-4-3 indistinguishable from 4-3-3.
            line_counts = [len(line) for line in lines]

            best_match, confidence, alternatives = self._match_formation_advanced(
                line_counts, team_positions
            )

            # Calculate stability score based on history
            stability_score = self._calculate_stability_score(team_id, best_match)

            # Create detection result
            detection = FormationDetection(
                formation=best_match,
                confidence=confidence,
                line_counts=line_counts,
                player_distribution={f'line_{i}': line for i, line in enumerate(lines)},
                stability_score=stability_score,
                alternative_formations=alternatives,
                timestamp=timestamp
            )

            return detection

        except Exception as e:
            logger.error(f"Advanced formation analysis error: {e}", exc_info=True)
            return None

    def _group_into_lines_advanced(self, positions: List[Tuple[float, float]],
                                    x_coords: np.ndarray) -> List[List[Tuple[float, float]]]:
        """
        Group players into defensive lines using advanced clustering.
        Uses DBSCAN with scale-adaptive eps (fraction of X range, clamped to 4–15 m).
        """
        if len(positions) < 2:
            return [positions]

        x_min, x_max = float(np.min(x_coords)), float(np.max(x_coords))
        x_range = x_max - x_min
        if x_range <= 0:
            return [positions]
        # Tight eps so a lone striker more than ~6 m ahead stays his own line.
        # min_samples=1 keeps that singleton instead of marking him as noise
        # and gluing him to the line behind.
        eps = float(np.clip(x_range * 0.07, 3.0, 6.5))

        x_coords_2d = x_coords.reshape(-1, 1)
        clustering = DBSCAN(eps=eps, min_samples=1).fit(x_coords_2d)

        buckets = defaultdict(list)
        noise = []
        for i, label in enumerate(clustering.labels_):
            if label == -1:
                noise.append(positions[i])
            else:
                buckets[label].append(positions[i])

        line_list = list(buckets.values())
        line_list.sort(key=lambda line: np.mean([p[0] for p in line]))

        for pos in noise:
            if not line_list:
                line_list.append([pos])
                continue
            dists = [abs(pos[0] - float(np.mean([p[0] for p in line]))) for line in line_list]
            nearest = int(np.argmin(dists))
            if dists[nearest] <= eps:
                line_list[nearest].append(pos)
            else:
                line_list.append([pos])
                line_list.sort(key=lambda line: np.mean([p[0] for p in line]))

        return line_list if line_list else [positions]

    def _absorb_goalkeeper(self, lines: List[List[Tuple[float, float]]]) -> List[List[Tuple[float, float]]]:
        """Fold a single deepest player into the back line. Leave a lone striker alone."""
        if len(lines) < 2 or len(lines[0]) != 1 or len(lines[1]) < 3:
            return lines
        keeper_x = float(np.mean([p[0] for p in lines[0]]))
        back_x = float(np.mean([p[0] for p in lines[1]]))
        if abs(keeper_x - back_x) > 12.0:
            return lines
        merged = list(lines[0]) + list(lines[1])
        return [merged] + list(lines[2:])

    def _match_formation_advanced(self, line_counts: List[int],
                                   team_positions: List[Tuple[float, float]]) -> Tuple[str, float, List[Tuple[str, float]]]:
        """
        Match line counts to known formations with confidence scoring and alternatives.

        Supports matching across different line counts using distribution-based
        similarity (e.g., detected [4,5,1] can match '4-2-3-1' even though
        line counts differ).
        """
        best_match = 'unknown'
        best_confidence = 0.0
        alternatives = []

        # Normalize line counts (handle variations in player count)
        total_players = sum(line_counts)
        if total_players < 8:
            return 'unknown', 0.0, []

        detected_pattern = tuple(line_counts)

        for formation_name, formation_data in self.known_formations.items():
            formation_pattern = tuple(formation_data['pattern'])

            # Exact match
            if detected_pattern == formation_pattern:
                confidence = 0.95
                alternatives.append((formation_name, confidence))
                if confidence > best_confidence:
                    best_match = formation_name
                    best_confidence = confidence
                continue

            # Same line count: fuzzy match (allow +/-1 per line)
            if len(detected_pattern) == len(formation_pattern):
                if self._fuzzy_match_same_lines(detected_pattern, formation_pattern):
                    similarity = self._calculate_pattern_similarity_same_lines(
                        detected_pattern, formation_pattern
                    )
                    confidence = similarity * 0.85
                    alternatives.append((formation_name, confidence))
                    if confidence > best_confidence:
                        best_match = formation_name
                        best_confidence = confidence
                    continue

            # Different line count: distribution-based similarity
            similarity = self._calculate_cross_line_similarity(
                detected_pattern, formation_pattern
            )
            if similarity > 0.5:
                confidence = similarity * 0.75  # Lower ceiling for cross-line matches
                alternatives.append((formation_name, confidence))
                if confidence > best_confidence:
                    best_match = formation_name
                    best_confidence = confidence

        # Sort alternatives by confidence
        alternatives.sort(key=lambda x: x[1], reverse=True)

        # If no good match, try to infer from player distribution
        if best_confidence < 0.5:
            inferred = self._infer_formation_from_distribution(team_positions, line_counts)
            if inferred:
                best_match = inferred
                best_confidence = 0.6

        return best_match, best_confidence, alternatives[:3]  # Top 3 alternatives

    def _fuzzy_match_same_lines(self, pattern1: Tuple[int, ...], pattern2: Tuple[int, ...]) -> bool:
        """Check if two patterns with the same line count match within +/-1 per line."""
        if len(pattern1) != len(pattern2):
            return False

        for p1, p2 in zip(pattern1, pattern2):
            if abs(p1 - p2) > 1:
                return False
        return True

    def _calculate_pattern_similarity_same_lines(
        self, pattern1: Tuple[int, ...], pattern2: Tuple[int, ...]
    ) -> float:
        """Calculate similarity between two patterns with the same number of lines."""
        if len(pattern1) != len(pattern2):
            return 0.0

        total_diff = sum(abs(p1 - p2) for p1, p2 in zip(pattern1, pattern2))
        max_diff = len(pattern1) * 2  # Maximum possible difference

        similarity = 1.0 - (total_diff / max_diff)
        return max(0.0, similarity)

    def _calculate_cross_line_similarity(
        self, detected: Tuple[int, ...], reference: Tuple[int, ...]
    ) -> float:
        """
        Calculate similarity between two patterns that may have different numbers
        of lines. This works by building a cumulative player distribution along
        the field depth and comparing the distributions.

        For example, detected [4, 5, 1] (10 players) vs reference [4, 2, 3, 1]
        (10 players):
          - detected cumulative fractions:  [0.4, 0.9, 1.0]
          - reference cumulative fractions: [0.4, 0.6, 0.9, 1.0]
        We interpolate both to a common grid and compare.
        """
        total_det = sum(detected)
        total_ref = sum(reference)

        if total_det == 0 or total_ref == 0:
            return 0.0

        # Build cumulative distributions normalized to [0, 1]
        cum_det = np.cumsum(detected) / total_det
        cum_ref = np.cumsum(reference) / total_ref

        # Create evenly-spaced breakpoints in [0, 1] representing field depth
        # Use fine resolution for smooth comparison
        n_points = 20
        grid = np.linspace(0.0, 1.0, n_points)

        # For each grid point find the cumulative fraction of players up to that depth
        # We place line boundaries at evenly spaced depth positions
        def interpolate_cum(cum_values: np.ndarray) -> np.ndarray:
            n_lines = len(cum_values)
            # Line boundary positions: evenly spaced in [0, 1]
            boundaries = np.linspace(1.0 / n_lines, 1.0, n_lines)
            result = np.zeros(n_points)
            for i, g in enumerate(grid):
                # Find fraction of players at or behind depth g
                # Linear interpolation between line boundaries
                idx = np.searchsorted(boundaries, g, side='right')
                if idx == 0:
                    # Before first boundary
                    result[i] = cum_values[0] * (g / boundaries[0])
                elif idx >= n_lines:
                    result[i] = 1.0
                else:
                    frac = (g - boundaries[idx - 1]) / (boundaries[idx] - boundaries[idx - 1])
                    result[i] = cum_values[idx - 1] + frac * (cum_values[idx] - cum_values[idx - 1])
            return result

        interp_det = interpolate_cum(cum_det)
        interp_ref = interpolate_cum(cum_ref)

        # Compute similarity as 1 - mean absolute difference
        mad = np.mean(np.abs(interp_det - interp_ref))
        similarity = 1.0 - mad

        # Penalize if total player counts differ significantly
        count_ratio = min(total_det, total_ref) / max(total_det, total_ref)
        similarity *= count_ratio

        return float(max(0.0, similarity))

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
        """
        Calculate formation stability using a sliding window over the most recent
        N detections.

        Instead of the ratio over the entire history (which converges to 1.0 and
        becomes meaningless for long matches), we look at only the last
        STABILITY_WINDOW_SIZE detections and count what percentage match the
        current formation.
        """
        if team_id not in self.formation_history or not self.formation_history[team_id]:
            return 0.5  # Neutral stability for first detection

        history = list(self.formation_history[team_id])
        if not history:
            return 0.5

        # Use only the most recent detections (sliding window)
        window = history[-self.STABILITY_WINDOW_SIZE:]
        matching = sum(1 for det in window if det.formation == current_formation)
        stability = matching / len(window)

        return float(stability)

    # ------------------------------------------------------------------
    # Formation transition detection
    # ------------------------------------------------------------------

    def detect_formation_transitions(
        self, team_id: str, min_consecutive: int = 3
    ) -> List[FormationTransition]:
        """
        Detect points in the detection history where a team changed formation.

        A transition is recorded when the dominant formation changes for at least
        ``min_consecutive`` consecutive detections, filtering out momentary noise.

        Args:
            team_id: The team identifier ('team1' or 'team2').
            min_consecutive: Minimum number of consecutive detections of a new
                formation before it counts as a real transition.

        Returns:
            List of FormationTransition objects ordered by time.
        """
        history = list(self.formation_history.get(team_id, []))
        if len(history) < min_consecutive + 1:
            return []

        transitions: List[FormationTransition] = []
        current_formation = history[0].formation
        streak_formation: Optional[str] = None
        streak_count = 0
        streak_start_idx = 0

        for i, detection in enumerate(history[1:], start=1):
            if detection.formation == current_formation:
                # Reset any ongoing streak of a different formation
                streak_formation = None
                streak_count = 0
            elif detection.formation == streak_formation:
                # Continue streak of different formation
                streak_count += 1
                if streak_count >= min_consecutive:
                    # Confirmed transition
                    transition = FormationTransition(
                        old_formation=current_formation,
                        new_formation=streak_formation,
                        timestamp=history[streak_start_idx].timestamp,
                        confidence=detection.confidence,
                        detection_index=streak_start_idx
                    )
                    transitions.append(transition)
                    current_formation = streak_formation
                    streak_formation = None
                    streak_count = 0
            else:
                # New candidate
                streak_formation = detection.formation
                streak_count = 1
                streak_start_idx = i

        return transitions

    # ------------------------------------------------------------------
    # Formation effectiveness tracking
    # ------------------------------------------------------------------

    def record_match_event(self, event_type: str, timestamp: float, team_id: str) -> None:
        """
        Record a match event for later effectiveness analysis.

        Args:
            event_type: One of 'goal_for', 'goal_against', 'shot_on_target',
                'shot_on_target_against'.
            timestamp: The time the event occurred.
            team_id: The team this event relates to ('team1' or 'team2').
        """
        self._match_events.append(MatchEvent(
            event_type=event_type,
            timestamp=timestamp,
            team_id=team_id
        ))

    def get_formation_effectiveness(self, team_id: str) -> Dict[str, Dict[str, Any]]:
        """
        Return effectiveness scores for each formation a team has used,
        based on recorded match events.

        For each formation, calculates:
        - goals_for: number of goals scored while in that formation
        - goals_against: number of goals conceded while in that formation
        - shots_on_target: shots on target while in that formation
        - shots_on_target_against: opponent shots on target
        - time_in_formation: approximate duration (seconds) spent in formation
        - goals_per_minute: goal scoring rate
        - goals_against_per_minute: conceding rate
        - net_score: (goals_for - goals_against) per minute, higher is better

        Returns:
            Dict mapping formation name to its effectiveness metrics.
        """
        timeline = self._formation_timeline.get(team_id, [])
        if not timeline:
            return {}

        # Build intervals: [(start_time, end_time, formation), ...]
        intervals: List[Tuple[float, float, str]] = []
        for i, (ts, formation) in enumerate(timeline):
            if i + 1 < len(timeline):
                end_ts = timeline[i + 1][0]
            else:
                # Last known detection: extend to the latest event or ts + a small buffer
                latest_event_ts = max(
                    (e.timestamp for e in self._match_events if e.team_id == team_id),
                    default=ts
                )
                end_ts = max(ts + 1.0, latest_event_ts + 1.0)
            intervals.append((ts, end_ts, formation))

        # Accumulate per-formation stats
        stats: Dict[str, Dict[str, float]] = defaultdict(lambda: {
            'goals_for': 0,
            'goals_against': 0,
            'shots_on_target': 0,
            'shots_on_target_against': 0,
            'time_in_formation': 0.0,
        })

        # Sum time per formation
        for start, end, formation in intervals:
            stats[formation]['time_in_formation'] += max(0.0, end - start)

        # Assign events to formations
        team_events = [e for e in self._match_events if e.team_id == team_id]
        for event in team_events:
            # Find which formation was active at event.timestamp
            active_formation = None
            for start, end, formation in intervals:
                if start <= event.timestamp < end:
                    active_formation = formation
                    break
            if active_formation is None and intervals:
                # Event before first detection or after last -- assign to nearest
                if event.timestamp < intervals[0][0]:
                    active_formation = intervals[0][2]
                else:
                    active_formation = intervals[-1][2]

            if active_formation is not None:
                if event.event_type in stats[active_formation]:
                    stats[active_formation][event.event_type] += 1

        # Compute derived metrics
        result: Dict[str, Dict[str, Any]] = {}
        for formation, s in stats.items():
            time_minutes = s['time_in_formation'] / 60.0 if s['time_in_formation'] > 0 else 0.0
            gf = s['goals_for']
            ga = s['goals_against']
            gpm = gf / time_minutes if time_minutes > 0 else 0.0
            gapm = ga / time_minutes if time_minutes > 0 else 0.0
            net = gpm - gapm

            result[formation] = {
                'goals_for': int(gf),
                'goals_against': int(ga),
                'shots_on_target': int(s['shots_on_target']),
                'shots_on_target_against': int(s['shots_on_target_against']),
                'time_in_formation_seconds': round(s['time_in_formation'], 1),
                'goals_per_minute': round(gpm, 4),
                'goals_against_per_minute': round(gapm, 4),
                'net_score': round(net, 4),
            }

        return result

    # ------------------------------------------------------------------
    # Existing analysis helpers
    # ------------------------------------------------------------------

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
        attacking_formations = ['4-3-3', '3-4-3', '4-2-3-1', '3-4-1-2', '4-3-2-1']
        defensive_formations = ['5-3-2', '4-5-1', '4-1-4-1', '4-4-1-1']
        balanced_formations = ['4-4-2', '3-5-2', '4-1-2-1-2', '3-1-4-2']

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
            },
            '4-1-2-1-2': {
                'attacking': 'Quick central combinations, overlap fullbacks',
                'defending': 'Close central spaces, protect flanks with fullbacks'
            },
            '3-4-1-2': {
                'attacking': 'CAM as creative hub, wing-backs provide width',
                'defending': 'Drop wing-backs to form back five'
            },
            '4-4-1-1': {
                'attacking': 'Second striker links midfield and forward',
                'defending': 'Two banks of four, press from front'
            },
            '3-1-4-2': {
                'attacking': 'Wide midfielders stretch play, holding player recycles',
                'defending': 'Holding midfielder shields back three, compress space'
            },
            '4-3-2-1': {
                'attacking': 'Two attacking midfielders support lone striker',
                'defending': 'Midfield triangle screens defense, fullbacks provide width'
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
