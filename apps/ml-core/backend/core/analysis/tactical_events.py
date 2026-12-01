"""
Advanced Tactical Event Detector
=================================

This module provides sophisticated event detection including:
- Multi-type event detection with confidence scoring
- Temporal event analysis and pattern recognition
- Phase transition detection with smooth transitions
- Possession tracking with team identification
- Advanced pressing detection with intensity levels (team-aware)
- Offside trap detection
- Counter-attack identification (velocity-buffer based)
- Set piece detection (corners, free kicks, throw-ins, goal kicks, penalties)
- Build-up play recognition
- Wing overload detection
- Defensive recovery tracking
- Tactical action recognition

Enhanced with:
- Machine learning-based event classification
- Temporal smoothing and filtering
- Confidence scoring for all events
- Event relationship analysis
- Performance optimizations
"""

import numpy as np
import logging
from typing import Dict, List, Tuple, Optional, Any
from collections import defaultdict, deque
from dataclasses import dataclass, field

from backend.core.analysis.teams import team_name_from_label

logger = logging.getLogger(__name__)

try:
    from sklearn.cluster import KMeans
    KMEANS_AVAILABLE = True
except ImportError:
    KMeans = None
    KMEANS_AVAILABLE = False
    logger.warning("sklearn not available - some features may be limited")

@dataclass
class TacticalEvent:
    """Structured tactical event with metadata"""
    type: str
    timestamp: float
    position: Tuple[float, float]
    confidence: float
    team: Optional[str] = None
    intensity: float = 0.0
    duration: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)

class TacticalEventDetector:
    """
    Advanced tactical event detector with ML-based classification
    and comprehensive event analysis.
    """

    # Standard pitch dimensions (meters)
    FIELD_LENGTH = 105.0
    FIELD_WIDTH = 68.0
    HALF_LENGTH = 52.5
    PENALTY_SPOT_X_LEFT = 11.0
    PENALTY_SPOT_X_RIGHT = 94.0
    GOAL_AREA_DEPTH = 5.5
    PENALTY_AREA_DEPTH = 16.5
    SIDELINE_MARGIN = 2.0
    CORNER_ZONE = 5.0

    def __init__(self):
        # Event history with temporal tracking
        self.event_history: deque = deque(maxlen=5000)
        self.possession_history: deque = deque(maxlen=1000)

        # State tracking
        self.possession_team: Optional[str] = None
        self.last_ball_position: Optional[Tuple[float, float]] = None
        self.last_possession_change_frame: int = 0
        self.phase_history: deque = deque(maxlen=100)
        self.current_phase: str = 'unknown'

        # (x, y, timestamp_seconds). Long enough for a ~1.5 s counter at 10 Hz.
        self.ball_position_buffer: deque = deque(maxlen=15)

        # Build-up play tracking, same (x, y, t) samples.
        self.build_up_buffer: deque = deque(maxlen=40)
        self.possession_hysteresis_frames = 3
        self._possession_candidate: Optional[str] = None
        self._possession_candidate_streak: int = 0
        self.last_ball_timestamp: Optional[float] = None

        # Defensive recovery tracking (team centroid history)
        self.team_centroid_history: Dict[str, deque] = defaultdict(lambda: deque(maxlen=10))

        # Team identification cache
        self.team_clusters: Dict[str, np.ndarray] = {}
        self.team_centers: Dict[str, Tuple[float, float]] = {}

        # Event detection parameters
        self.possession_change_threshold = 15.0  # meters
        self.pressing_radius = 20.0  # meters
        self.offside_threshold = 2.0  # meters
        self.phase_transition_threshold = 25.0  # meters

        # High regain tracking
        self._prev_possession_team: Optional[str] = None

        # Line break tracking
        self._last_backline_x: Optional[float] = None

        # Switch of play tracking
        self._ball_y_history: deque = deque(maxlen=10)

        # Performance tracking
        self.detection_times = deque(maxlen=100)

    def detect_events(self, frame_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Detect tactical events in current frame with enhanced algorithms.

        Args:
            frame_data: Dictionary containing frame information

        Returns:
            List of detected events with metadata
        """
        try:
            ball_pos = frame_data.get('ball_position')
            player_positions = frame_data.get('player_positions', [])
            timestamp = frame_data.get('timestamp', 0.0)
            frame_number = frame_data.get('frame_number', 0)

            if not player_positions:
                return []

            events = []

            team_labels = frame_data.get('team_labels')

            # Update team clusters for better team identification
            if team_labels is not None or len(player_positions) >= 8:
                self._update_team_clusters(player_positions, team_labels)

            sample = None
            if ball_pos:
                sample = (float(ball_pos[0]), float(ball_pos[1]), float(timestamp))
                self.ball_position_buffer.append(sample)
                self.build_up_buffer.append(sample)

            # Update team centroid history
            self._update_team_centroid_history()

            # Detect possession changes with improved algorithm
            if ball_pos:
                possession_event = self._detect_possession_change_advanced(
                    ball_pos, player_positions, timestamp, frame_number, team_labels
                )
                if possession_event:
                    events.append(possession_event)
                    self.possession_history.append(possession_event)

            # Detect phase transitions with temporal smoothing
            if ball_pos and self.last_ball_position:
                phase_event = self._detect_phase_transition_advanced(
                    ball_pos, player_positions, timestamp
                )
                if phase_event:
                    events.append(phase_event)

            # Detect tactical actions with enhanced algorithms
            tactical_events = self._detect_tactical_actions_advanced(
                ball_pos, player_positions, timestamp
            )
            events.extend(tactical_events)

            # Detect counter-attacks (velocity-buffer based)
            if ball_pos:
                counter_attack = self._detect_counter_attack(ball_pos, player_positions, timestamp)
                if counter_attack:
                    events.append(counter_attack)

            # Detect set pieces
            set_piece = self._detect_set_piece(ball_pos, player_positions, timestamp)
            if set_piece:
                events.append(set_piece)

            # Detect build-up play
            if ball_pos:
                build_up = self._detect_build_up_play(ball_pos, player_positions, timestamp)
                if build_up:
                    events.append(build_up)

            # Detect wing overload
            if ball_pos:
                wing_overload = self._detect_wing_overload(ball_pos, player_positions, timestamp)
                if wing_overload:
                    events.append(wing_overload)

            # Detect defensive recovery
            defensive_recovery = self._detect_defensive_recovery(player_positions, timestamp)
            if defensive_recovery:
                events.append(defensive_recovery)

            # Detect high regain
            if ball_pos:
                high_regain = self._detect_high_regain(frame_data)
                if high_regain:
                    events.append(high_regain)

            # Detect line break
            if ball_pos and self.last_ball_position:
                line_break = self._detect_line_break(frame_data)
                if line_break:
                    events.append(line_break)

            # Detect overload
            overload = self._detect_overload(frame_data)
            if overload:
                events.append(overload)

            # Detect switch of play
            if ball_pos:
                self._ball_y_history.append(ball_pos[1])
                switch = self._detect_switch_of_play(frame_data)
                if switch:
                    events.append(switch)

            # Store events
            for event in events:
                self.event_history.append(event)

            # Update previous possession for high-regain detection
            self._prev_possession_team = self.possession_team

            # Update state
            if ball_pos:
                self.last_ball_position = ball_pos
                self.last_ball_timestamp = float(timestamp)

            return events

        except Exception as e:
            logger.error(f"Event detection error: {e}", exc_info=True)
            return []

    def _update_team_clusters(
        self,
        player_positions: List[Tuple[float, float]],
        team_labels: Optional[List[int]] = None,
    ):
        """Group players as team1/team2. Jersey labels win over a spatial split."""
        try:
            if (
                team_labels is not None
                and len(team_labels) == len(player_positions)
                and any(label in (0, 1) for label in team_labels)
            ):
                grouped = {0: [], 1: []}
                for pos, label in zip(player_positions, team_labels):
                    if label in (0, 1):
                        grouped[int(label)].append(pos)
                if grouped[0] and grouped[1]:
                    self.team_clusters.clear()
                    self.team_centers.clear()
                    for label, name in ((0, "team1"), (1, "team2")):
                        arr = np.asarray(grouped[label], dtype=float)
                        self.team_clusters[name] = arr
                        self.team_centers[name] = tuple(arr.mean(axis=0))
                    return

            if len(player_positions) < 8 or not KMEANS_AVAILABLE or KMeans is None:
                return

            positions_array = np.array(player_positions)
            kmeans = KMeans(n_clusters=2, random_state=42, n_init=10)
            labels = kmeans.fit_predict(positions_array)
            # Smaller mean x is team1 so the name does not follow sklearn's arbitrary id.
            order = sorted(range(2), key=lambda i: float(kmeans.cluster_centers_[i][0]))
            names = {order[0]: "team1", order[1]: "team2"}
            self.team_clusters.clear()
            self.team_centers.clear()
            for i, center in enumerate(kmeans.cluster_centers_):
                name = names[i]
                self.team_centers[name] = tuple(center)
                self.team_clusters[name] = positions_array[labels == i]

        except Exception as e:
            logger.error(f"Team cluster update error: {e}")

    def _update_team_centroid_history(self):
        """Update the centroid history for each team cluster."""
        for team_id, cluster_positions in self.team_clusters.items():
            if len(cluster_positions) > 0:
                centroid = tuple(np.mean(cluster_positions, axis=0))
                self.team_centroid_history[team_id].append(centroid)

    def _get_team_players_near_ball(self, ball_pos: Tuple[float, float],
                                    team_id: str,
                                    radius: float) -> int:
        """
        Count how many players from a specific team are within radius of the ball.

        Args:
            ball_pos: Ball position (x, y)
            team_id: The team identifier ('team1' or 'team2')
            radius: Distance threshold in meters

        Returns:
            Number of players from that team within the radius
        """
        if team_id not in self.team_clusters:
            return 0

        ball_array = np.array(ball_pos)
        team_positions = self.team_clusters[team_id]

        if len(team_positions) == 0:
            return 0

        distances = np.linalg.norm(team_positions - ball_array, axis=1)
        return int(np.sum(distances < radius))

    def _get_non_possessing_team(self) -> Optional[str]:
        """Return the team_id of the team that does NOT currently have possession."""
        if self.possession_team is None or not self.team_centers:
            return None

        for team_id in self.team_centers:
            if team_id != self.possession_team:
                return team_id
        return None

    def _detect_possession_change_advanced(self, ball_pos: Tuple[float, float],
                                          player_positions: List[Tuple[float, float]],
                                          timestamp: float, frame_number: int,
                                          team_labels: Optional[List[int]] = None) -> Optional[Dict[str, Any]]:
        """
        Detect possession changes.

        A new team must be nearest to the ball for ``possession_hysteresis_frames``
        consecutive samples before the change is emitted. Names are team1/team2.
        """
        try:
            closest_player, closest_distance, player_index = self._find_closest_player_advanced(
                ball_pos, player_positions
            )

            if closest_player is None or closest_distance > self.possession_change_threshold:
                return None

            current_team = self._team_for_player(
                player_index, closest_player, player_positions, team_labels
            )
            if current_team is None:
                return None

            if current_team == self.possession_team:
                self._possession_candidate = None
                self._possession_candidate_streak = 0
                return None

            if current_team == self._possession_candidate:
                self._possession_candidate_streak += 1
            else:
                self._possession_candidate = current_team
                self._possession_candidate_streak = 1

            if self._possession_candidate_streak < self.possession_hysteresis_frames:
                return None

            confidence = self._calculate_possession_confidence(
                closest_distance, ball_pos, player_positions
            )
            if confidence <= 0.6:
                return None

            previous_team = self.possession_team
            self.possession_team = current_team
            self._possession_candidate = None
            self._possession_candidate_streak = 0
            self.last_possession_change_frame = frame_number

            return {
                'type': 'possession_change',
                'team': current_team,
                'position': ball_pos,
                'timestamp': timestamp,
                'confidence': confidence,
                'distance': float(closest_distance),
                'metadata': {
                    'previous_team': previous_team,
                    'closest_player_distance': float(closest_distance)
                }
            }

        except Exception as e:
            logger.error(f"Possession change detection error: {e}")
            return None

    def _team_for_player(
        self,
        player_index: int,
        player_pos: Tuple[float, float],
        all_positions: List[Tuple[float, float]],
        team_labels: Optional[List[int]],
    ) -> Optional[str]:
        if team_labels is not None and 0 <= player_index < len(team_labels):
            named = team_name_from_label(team_labels[player_index])
            if named is not None:
                return named
        return self._determine_team_advanced(player_pos, all_positions)

    def _find_closest_player_advanced(self, ball_pos: Tuple[float, float],
                                     player_positions: List[Tuple[float, float]]) -> Tuple[Optional[Tuple[float, float]], float, int]:
        """Find closest player with efficient distance calculation"""
        if not player_positions:
            return None, float('inf'), -1

        ball_array = np.array(ball_pos)
        positions_array = np.array(player_positions)

        # Calculate all distances efficiently
        distances = np.linalg.norm(positions_array - ball_array, axis=1)
        closest_idx = np.argmin(distances)
        closest_distance = float(distances[closest_idx])

        return tuple(player_positions[closest_idx]), closest_distance, int(closest_idx)

    def _determine_team_advanced(self, player_pos: Tuple[float, float],
                                all_positions: List[Tuple[float, float]]) -> str:
        """
        Determine team using improved clustering-based method.
        Uses cached team clusters for better performance.
        """
        if not all_positions:
            return 'unknown'

        player_array = np.array(player_pos)

        # Use cached team centers if available. Names are team1 / team2.
        if self.team_centers:
            min_dist = float('inf')
            closest_team = 'team1'

            for team_id, center in self.team_centers.items():
                center_array = np.array(center)
                dist = np.linalg.norm(player_array - center_array)
                if dist < min_dist:
                    min_dist = dist
                    closest_team = team_name_from_label(team_id) or "team1"

            return closest_team

        # Fallback: left side of the median is team1.
        x_coords = [pos[0] for pos in all_positions]
        median_x = np.median(x_coords)
        return 'team1' if player_pos[0] < median_x else 'team2'

    def _calculate_possession_confidence(self, distance: float, ball_pos: Tuple[float, float],
                                        player_positions: List[Tuple[float, float]]) -> float:
        """Calculate confidence in possession detection"""
        # Base confidence from distance (closer = higher confidence)
        distance_confidence = 1.0 - min(1.0, distance / self.possession_change_threshold)

        # Check if there are multiple players nearby (reduces confidence)
        nearby_players = sum(1 for pos in player_positions
                            if np.linalg.norm(np.array(pos) - np.array(ball_pos)) < 10)
        proximity_penalty = min(0.3, (nearby_players - 1) * 0.1)

        confidence = distance_confidence - proximity_penalty
        return max(0.0, min(1.0, confidence))

    def _detect_phase_transition_advanced(self, ball_pos: Tuple[float, float],
                                         player_positions: List[Tuple[float, float]],
                                         timestamp: float) -> Optional[Dict[str, Any]]:
        """Detect phase transitions with temporal smoothing"""
        if not self.last_ball_position:
            return None

        try:
            ball_movement = np.linalg.norm(
                np.array(ball_pos) - np.array(self.last_ball_position)
            )
            if self.last_ball_timestamp is not None:
                dt = float(timestamp) - float(self.last_ball_timestamp)
            else:
                dt = 0.1
            speed = ball_movement / dt if dt > 1e-3 else 0.0

            # A real transition is fast but not a detection teleport.
            if ball_movement >= 6.0 and 8.0 <= speed <= 40.0:
                phase = self._determine_phase_advanced(ball_pos, player_positions)

                # Check if phase actually changed
                if phase != self.current_phase:
                    self.current_phase = phase
                    self.phase_history.append(phase)

                    return {
                        'type': 'phase_transition',
                        'phase': phase,
                        'previous_phase': self.phase_history[-2] if len(self.phase_history) > 1 else 'unknown',
                        'position': ball_pos,
                        'movement': float(ball_movement),
                        'timestamp': timestamp,
                        'confidence': min(1.0, ball_movement / 50.0)
                    }

            return None

        except Exception as e:
            logger.error(f"Phase transition detection error: {e}")
            return None

    def _determine_phase_advanced(self, ball_pos: Tuple[float, float],
                                 player_positions: List[Tuple[float, float]]) -> str:
        """Determine tactical phase with enhanced logic"""
        if not player_positions:
            return 'unknown'

        x = ball_pos[0]

        # Use field thirds with buffer zones
        if x < 30:
            return 'defensive_phase'
        elif x > 75:
            return 'attacking_phase'
        else:
            # Check player distribution for transition
            attacking_players = sum(1 for pos in player_positions if pos[0] > x + 10)
            defensive_players = sum(1 for pos in player_positions if pos[0] < x - 10)

            if attacking_players > defensive_players + 2:
                return 'attacking_phase'
            elif defensive_players > attacking_players + 2:
                return 'defensive_phase'
            else:
                return 'transitional_phase'

    def _detect_tactical_actions_advanced(self, ball_pos: Optional[Tuple[float, float]],
                                          player_positions: List[Tuple[float, float]],
                                          timestamp: float) -> List[Dict[str, Any]]:
        """Detect tactical actions with enhanced algorithms"""
        events = []

        if not ball_pos:
            return events

        try:
            # Advanced pressing detection (team-aware)
            pressing = self._detect_pressing_advanced(ball_pos, player_positions, timestamp)
            if pressing:
                events.append(pressing)

            # Enhanced offside detection
            offside = self._detect_offside_advanced(ball_pos, player_positions, timestamp)
            if offside:
                events.append(offside)

            # High press detection
            high_press = self._detect_high_press(ball_pos, player_positions, timestamp)
            if high_press:
                events.append(high_press)

            # Low block detection
            low_block = self._detect_low_block(ball_pos, player_positions, timestamp)
            if low_block:
                events.append(low_block)

        except Exception as e:
            logger.error(f"Tactical actions detection error: {e}")

        return events

    def _detect_pressing_advanced(self, ball_pos: Tuple[float, float],
                                  player_positions: List[Tuple[float, float]],
                                  timestamp: float) -> Optional[Dict[str, Any]]:
        """
        Detect coordinated pressing with intensity levels.

        Team-aware: only counts players from the NON-possessing team
        near the ball. If team clusters are not available, falls back
        to counting all players (original behaviour).
        """
        try:
            non_possessing_team = self._get_non_possessing_team()

            if non_possessing_team is not None and non_possessing_team in self.team_clusters:
                # Team-aware pressing: only measure the defending team's proximity
                pressing_positions = self.team_clusters[non_possessing_team]
                pressing_team_id = non_possessing_team
            else:
                # Fallback: use all player positions
                pressing_positions = np.array(player_positions)
                pressing_team_id = None

            if len(pressing_positions) == 0:
                return None

            ball_array = np.array(ball_pos)

            # Calculate distances to ball
            distances = np.linalg.norm(pressing_positions - ball_array, axis=1)

            # Count players in different pressure zones
            high_pressure = int(np.sum(distances < 10))    # Very close
            medium_pressure = int(np.sum((distances >= 10) & (distances < 20)))
            low_pressure = int(np.sum((distances >= 20) & (distances < self.pressing_radius)))

            total_pressure = high_pressure + medium_pressure + low_pressure

            if total_pressure >= 3:
                # Calculate intensity (weighted by distance)
                intensity = (
                    high_pressure * 1.0 +
                    medium_pressure * 0.6 +
                    low_pressure * 0.3
                ) / 5.0  # Normalize

                # Determine pressing type
                if high_pressure >= 3:
                    pressing_type = 'high_intensity'
                elif medium_pressure >= 2:
                    pressing_type = 'coordinated'
                else:
                    pressing_type = 'moderate'

                return {
                    'type': 'pressing',
                    'intensity': float(min(1.0, intensity)),
                    'pressing_type': pressing_type,
                    'position': ball_pos,
                    'timestamp': timestamp,
                    'confidence': min(1.0, total_pressure / 5.0),
                    'team': pressing_team_id,
                    'metadata': {
                        'high_pressure_count': high_pressure,
                        'medium_pressure_count': medium_pressure,
                        'low_pressure_count': low_pressure,
                        'pressing_team': pressing_team_id,
                        'possessing_team': self.possession_team,
                    }
                }

            return None

        except Exception as e:
            logger.error(f"Pressing detection error: {e}")
            return None

    def _detect_offside_advanced(self, ball_pos: Tuple[float, float],
                                player_positions: List[Tuple[float, float]],
                                timestamp: float) -> Optional[Dict[str, Any]]:
        """Detect potential offside situations with improved algorithm"""
        try:
            if len(player_positions) < 4:
                return None

            x_coords = [pos[0] for pos in player_positions]
            ball_x = ball_pos[0]

            # Find attacking players (ahead of ball)
            attacking_players = [
                (i, pos) for i, pos in enumerate(player_positions)
                if pos[0] > ball_x + self.offside_threshold
            ]

            if not attacking_players:
                return None

            # Find defenders (behind ball)
            defenders = [
                pos for pos in player_positions
                if pos[0] < ball_x
            ]

            if not defenders:
                return None

            # Find last defender
            last_defender_x = max(pos[0] for pos in defenders)

            # Check for offside players
            offside_players = [
                (i, pos) for i, pos in attacking_players
                if pos[0] > last_defender_x + self.offside_threshold
            ]

            if offside_players:
                furthest_attacker = max(offside_players, key=lambda x: x[1][0])

                return {
                    'type': 'potential_offside',
                    'player_position': furthest_attacker[1],
                    'offside_line': last_defender_x,
                    'offside_distance': float(furthest_attacker[1][0] - last_defender_x),
                    'position': ball_pos,
                    'timestamp': timestamp,
                    'confidence': min(1.0, (furthest_attacker[1][0] - last_defender_x) / 10.0),
                    'metadata': {
                        'offside_players_count': len(offside_players),
                        'last_defender_x': float(last_defender_x)
                    }
                }

            return None

        except Exception as e:
            logger.error(f"Offside detection error: {e}")
            return None

    def _detect_high_press(self, ball_pos: Tuple[float, float],
                          player_positions: List[Tuple[float, float]],
                          timestamp: float) -> Optional[Dict[str, Any]]:
        """Detect high pressing (ball in opponent's half)"""
        if ball_pos[0] > self.HALF_LENGTH:  # Opponent's half
            pressing_players = sum(1 for pos in player_positions
                                if np.linalg.norm(np.array(pos) - np.array(ball_pos)) < 25)

            if pressing_players >= 4:
                return {
                    'type': 'high_press',
                    'intensity': min(1.0, pressing_players / 6.0),
                    'position': ball_pos,
                    'timestamp': timestamp,
                    'confidence': 0.8
                }
        return None

    def _detect_low_block(self, ball_pos: Tuple[float, float],
                         player_positions: List[Tuple[float, float]],
                         timestamp: float) -> Optional[Dict[str, Any]]:
        """Detect low defensive block (deep defensive line)"""
        if ball_pos[0] < 35:  # Defensive third
            # Check if players are deep
            deep_players = sum(1 for pos in player_positions if pos[0] < 30)

            if deep_players >= 6:
                return {
                    'type': 'low_block',
                    'intensity': min(1.0, deep_players / 8.0),
                    'position': ball_pos,
                    'timestamp': timestamp,
                    'confidence': 0.75
                }
        return None

    def _detect_counter_attack(self, ball_pos: Tuple[float, float],
                              player_positions: List[Tuple[float, float]],
                              timestamp: float) -> Optional[Dict[str, Any]]:
        """
        Detect counter-attack situations using a velocity buffer.

        Instead of comparing only the current and previous frame, this
        analyses the last 3-5 ball positions to look for:
        1. Sustained forward acceleration (not just a single-frame spike).
        2. The ball transitioning from the defensive half to the attacking
           half (defence-to-attack transition).
        3. Players running ahead of the ball in the attacking direction.
        """
        try:
            samples = list(self.ball_position_buffer)

            # Need at least 3 positions in the buffer to assess sustained movement
            if len(samples) < 3:
                return None

            positions = np.array([(s[0], s[1]) for s in samples], dtype=float)
            times = np.array([s[2] if len(s) > 2 else 0.0 for s in samples], dtype=float)
            duration = float(times[-1] - times[0])
            if duration < 0.4:
                return None

            # --- 1. Check that the ball was recently in the defensive half ---
            was_in_defensive_half = any(pos[0] < self.HALF_LENGTH for pos in positions[:-1])
            if not was_in_defensive_half:
                return None

            # --- 2. Mostly forward, measured in metres per second ---
            x_displacements = np.diff(positions[:, 0])
            if float(np.mean(x_displacements > 0)) < 0.7:
                return None

            total_forward = float(positions[-1, 0] - positions[0, 0])
            forward_speed = total_forward / duration
            # A counter covers ground quickly. Above ~30 m/s is a detection jump.
            if total_forward < 12.0 or not (6.0 <= forward_speed <= 30.0):
                return None

            frame_distances = np.linalg.norm(np.diff(positions, axis=0), axis=1)
            total_distance = float(np.sum(frame_distances))
            avg_forward_per_frame = forward_speed

            # --- 4. Check for players ahead of the ball ---
            attacking_players = sum(
                1 for pos in player_positions if pos[0] > ball_pos[0] + 10
            )

            if attacking_players < 2:
                return None

            # --- 5. Confidence: based on total distance and forward ratio ---
            forward_ratio = total_forward / max(total_distance, 1e-6)
            confidence = min(1.0, (total_distance / 60.0) * forward_ratio)

            return {
                'type': 'counter_attack',
                'speed': total_distance,
                'forward_movement': total_forward,
                'position': ball_pos,
                'timestamp': timestamp,
                'confidence': float(confidence),
                'metadata': {
                    'attacking_players': attacking_players,
                    'buffer_length': len(samples),
                    'avg_forward_per_frame': float(avg_forward_per_frame),
                    'forward_speed_mps': float(forward_speed),
                    'duration_s': float(duration),
                    'was_in_defensive_half': True,
                }
            }

        except Exception as e:
            logger.error(f"Counter-attack detection error: {e}")
            return None

    def _detect_set_piece(self, ball_pos: Optional[Tuple[float, float]],
                         player_positions: List[Tuple[float, float]],
                         timestamp: float) -> Optional[Dict[str, Any]]:
        """
        Detect set piece situations:
        - Corners (ball near corner arc)
        - Free kicks (ball stationary + players clustered nearby in attacking half)
        - Throw-ins (ball near sideline)
        - Goal kicks (ball in goal area)
        - Penalties (ball on penalty spot + players at edge of box)
        """
        if not ball_pos:
            return None

        bx, by = ball_pos

        # --- Corner kick ---
        near_left_side = by < self.CORNER_ZONE
        near_right_side = by > self.FIELD_WIDTH - self.CORNER_ZONE
        near_goal_line_left = bx < self.CORNER_ZONE
        near_goal_line_right = bx > self.FIELD_LENGTH - self.CORNER_ZONE

        if (near_left_side or near_right_side) and (near_goal_line_left or near_goal_line_right):
            return {
                'type': 'potential_corner',
                'position': ball_pos,
                'timestamp': timestamp,
                'confidence': 0.7,
                'metadata': {
                    'zone': 'corner'
                }
            }

        # --- Penalty kick ---
        # Ball on or very near the penalty spot
        penalty_spot_tolerance = 2.0
        on_left_penalty_spot = (
            abs(bx - self.PENALTY_SPOT_X_LEFT) < penalty_spot_tolerance and
            abs(by - self.FIELD_WIDTH / 2) < penalty_spot_tolerance
        )
        on_right_penalty_spot = (
            abs(bx - self.PENALTY_SPOT_X_RIGHT) < penalty_spot_tolerance and
            abs(by - self.FIELD_WIDTH / 2) < penalty_spot_tolerance
        )

        if on_left_penalty_spot or on_right_penalty_spot:
            # Check for players clustered at edge of penalty area
            if on_left_penalty_spot:
                box_edge_x = self.PENALTY_AREA_DEPTH
            else:
                box_edge_x = self.FIELD_LENGTH - self.PENALTY_AREA_DEPTH

            players_at_box_edge = sum(
                1 for pos in player_positions
                if abs(pos[0] - box_edge_x) < 4.0
            )

            if players_at_box_edge >= 3:
                return {
                    'type': 'potential_penalty',
                    'position': ball_pos,
                    'timestamp': timestamp,
                    'confidence': 0.8,
                    'metadata': {
                        'zone': 'penalty_spot',
                        'players_at_box_edge': players_at_box_edge,
                    }
                }

        # --- Goal kick ---
        # Ball in goal area (within 5.5m of the goal line, roughly centred)
        in_left_goal_area = (
            bx < self.GOAL_AREA_DEPTH and
            abs(by - self.FIELD_WIDTH / 2) < 10.0
        )
        in_right_goal_area = (
            bx > self.FIELD_LENGTH - self.GOAL_AREA_DEPTH and
            abs(by - self.FIELD_WIDTH / 2) < 10.0
        )

        if in_left_goal_area or in_right_goal_area:
            return {
                'type': 'potential_goal_kick',
                'position': ball_pos,
                'timestamp': timestamp,
                'confidence': 0.65,
                'metadata': {
                    'zone': 'goal_area',
                }
            }

        # --- Throw-in ---
        # Ball very close to the sideline (within SIDELINE_MARGIN)
        near_sideline = by < self.SIDELINE_MARGIN or by > self.FIELD_WIDTH - self.SIDELINE_MARGIN
        # Exclude corners (already detected above)
        not_corner_zone = self.CORNER_ZONE <= bx <= self.FIELD_LENGTH - self.CORNER_ZONE

        if near_sideline and not_corner_zone:
            return {
                'type': 'potential_throw_in',
                'position': ball_pos,
                'timestamp': timestamp,
                'confidence': 0.6,
                'metadata': {
                    'zone': 'sideline',
                    'side': 'left' if by < self.FIELD_WIDTH / 2 else 'right',
                }
            }

        # --- Free kick ---
        # Ball appears stationary (small movement over recent frames) + players
        # clustered nearby + ball in attacking half
        if bx > self.HALF_LENGTH and len(self.ball_position_buffer) >= 3:
            recent = list(self.ball_position_buffer)[-3:]
            speeds = []
            for i in range(1, len(recent)):
                step = np.linalg.norm(np.array(recent[i][:2]) - np.array(recent[i - 1][:2]))
                dt = float(recent[i][2] - recent[i - 1][2]) if len(recent[i]) > 2 else 0.1
                speeds.append(step / dt if dt > 1e-3 else step / 0.1)
            max_movement = max(speeds) if speeds else 0.0

            # Ball essentially stationary: under 2 m/s, not 1.5 m per sample.
            if max_movement < 2.0:
                # Players clustered within 12m of ball
                nearby = sum(
                    1 for pos in player_positions
                    if np.linalg.norm(np.array(pos) - np.array(ball_pos)) < 12
                )

                if nearby >= 4:
                    return {
                        'type': 'potential_free_kick',
                        'position': ball_pos,
                        'timestamp': timestamp,
                        'confidence': 0.6,
                        'metadata': {
                            'zone': 'attacking_half',
                            'nearby_players': nearby,
                            'ball_movement': float(max_movement),
                        }
                    }

        return None

    def _detect_build_up_play(self, ball_pos: Tuple[float, float],
                              player_positions: List[Tuple[float, float]],
                              timestamp: float) -> Optional[Dict[str, Any]]:
        """
        Detect build-up play: sustained possession in own half with short passes.

        Criteria:
        - Ball has stayed below x = 52.5 (own half) for most of the recent
          buffer window (>= 80% of frames).
        - Ball movement between consecutive frames is small (short passes /
          controlled possession, not long balls).
        - Minimum buffer length of 10 frames to avoid false positives.
        """
        try:
            samples = list(self.build_up_buffer)

            if len(samples) < 8:
                return None

            positions = np.array([(s[0], s[1]) for s in samples], dtype=float)
            times = np.array([s[2] if len(s) > 2 else 0.0 for s in samples], dtype=float)
            duration = float(times[-1] - times[0])
            if duration < 1.2:
                return None

            # Check that >= 80% of buffered positions are in the own half
            in_own_half = positions[:, 0] < self.HALF_LENGTH
            own_half_ratio = float(np.mean(in_own_half))

            if own_half_ratio < 0.8:
                return None

            # Controlled circulation: a few metres per second, no long-ball spike.
            step_dt = np.diff(times)
            step_dt = np.where(step_dt > 1e-3, step_dt, 0.1)
            speeds = np.linalg.norm(np.diff(positions, axis=0), axis=1) / step_dt
            avg_movement = float(np.mean(speeds))
            max_movement = float(np.max(speeds))

            if avg_movement > 6.0 or max_movement > 12.0:
                return None

            confidence = min(1.0, own_half_ratio * (1.0 - avg_movement / 8.0))

            return {
                'type': 'build_up_play',
                'position': ball_pos,
                'timestamp': timestamp,
                'confidence': float(max(0.0, confidence)),
                'team': self.possession_team,
                'metadata': {
                    'own_half_ratio': own_half_ratio,
                    'avg_ball_movement': avg_movement,
                    'max_ball_movement': max_movement,
                    'buffer_frames': len(samples),
                }
            }

        except Exception as e:
            logger.error(f"Build-up play detection error: {e}")
            return None

    def _detect_wing_overload(self, ball_pos: Tuple[float, float],
                              player_positions: List[Tuple[float, float]],
                              timestamp: float) -> Optional[Dict[str, Any]]:
        """
        Detect wing overload: 3+ players on one side of the pitch with
        the ball nearby.

        Pitch is divided into left wing (y < 22), centre (22 <= y <= 46),
        and right wing (y > 46).
        """
        try:
            by = ball_pos[1]

            left_wing_threshold = 22.0
            right_wing_threshold = 46.0

            # Determine if ball is on a wing
            if by < left_wing_threshold:
                wing = 'left'
            elif by > right_wing_threshold:
                wing = 'right'
            else:
                return None  # Ball is central

            # Count players on that wing and near the ball (within 25m)
            ball_array = np.array(ball_pos)

            wing_players = 0
            for pos in player_positions:
                on_wing = (pos[1] < left_wing_threshold) if wing == 'left' else (pos[1] > right_wing_threshold)
                near_ball = np.linalg.norm(np.array(pos) - ball_array) < 25.0
                if on_wing and near_ball:
                    wing_players += 1

            if wing_players >= 3:
                confidence = min(1.0, wing_players / 5.0)
                return {
                    'type': 'wing_overload',
                    'position': ball_pos,
                    'timestamp': timestamp,
                    'confidence': float(confidence),
                    'team': self.possession_team,
                    'metadata': {
                        'wing': wing,
                        'players_on_wing': wing_players,
                    }
                }

            return None

        except Exception as e:
            logger.error(f"Wing overload detection error: {e}")
            return None

    def _detect_defensive_recovery(self, player_positions: List[Tuple[float, float]],
                                   timestamp: float) -> Optional[Dict[str, Any]]:
        """
        Detect defensive recovery: a team's centroid moves backward
        (toward their own goal) rapidly over recent frames.

        Uses the team centroid history to measure how quickly a team
        is retreating.
        """
        try:
            for team_id, centroid_history in self.team_centroid_history.items():
                if len(centroid_history) < 4:
                    continue

                history = list(centroid_history)
                centroids = np.array(history)

                # Compute frame-to-frame x-displacements
                x_displacements = np.diff(centroids[:, 0])

                # Defensive recovery = sustained backward movement
                # "Backward" depends on which side the team defends.
                # Heuristic: if team centroid is generally in the right
                # half, backward = decreasing x; if left half, backward
                # = increasing x.
                avg_x = float(np.mean(centroids[:, 0]))

                if avg_x > self.HALF_LENGTH:
                    # Team plays toward right goal; backward = negative x
                    backward_displacements = -x_displacements
                else:
                    # Team plays toward left goal; backward = positive x
                    backward_displacements = x_displacements

                # Check that the majority of recent displacements are backward
                backward_count = int(np.sum(backward_displacements > 0))
                if backward_count < len(backward_displacements) * 0.7:
                    continue

                total_backward = float(np.sum(np.clip(backward_displacements, 0, None)))
                avg_backward = total_backward / len(backward_displacements)

                # Require meaningful backward speed
                if avg_backward < 3.0:
                    continue

                confidence = min(1.0, avg_backward / 8.0)

                latest_centroid = tuple(centroids[-1])

                return {
                    'type': 'defensive_recovery',
                    'position': latest_centroid,
                    'timestamp': timestamp,
                    'confidence': float(confidence),
                    'team': team_id,
                    'metadata': {
                        'total_backward_movement': total_backward,
                        'avg_backward_per_frame': float(avg_backward),
                        'frames_analysed': len(backward_displacements),
                    }
                }

            return None

        except Exception as e:
            logger.error(f"Defensive recovery detection error: {e}")
            return None

    def _detect_high_regain(self, frame_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Detect high regain: possession change in the attacking half."""
        try:
            ball_pos = frame_data.get('ball_position')
            timestamp = frame_data.get('timestamp', 0.0)

            if not ball_pos:
                return None

            new_team = self.possession_team
            prev_team = self._prev_possession_team

            if new_team is None or prev_team is None or new_team == prev_team:
                return None

            bx = ball_pos[0]

            # Determine attacking half based on team centroid position
            team_center = self.team_centers.get(new_team)
            if team_center is not None:
                in_attacking_half = (
                    (team_center[0] < self.HALF_LENGTH and bx > self.HALF_LENGTH) or
                    (team_center[0] >= self.HALF_LENGTH and bx < self.HALF_LENGTH)
                )
            else:
                # No team centroid: do not treat every pitch location as the attacking half.
                in_attacking_half = False

            if not in_attacking_half:
                return None

            return {
                'type': 'high_regain',
                'timestamp': timestamp,
                'position': ball_pos,
                'team': new_team,
                'confidence': 0.8,
                'zone': 'attacking_half',
            }

        except Exception as e:
            logger.error(f"High regain detection error: {e}")
            return None

    def _detect_line_break(self, frame_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Detect line break: ball moves past the defending team's backline."""
        try:
            ball_pos = frame_data.get('ball_position')
            timestamp = frame_data.get('timestamp', 0.0)

            if not ball_pos or not self.last_ball_position:
                return None

            # Determine defending team
            defending_team = self._get_non_possessing_team()
            if defending_team is None or defending_team not in self.team_clusters:
                return None

            defending_positions = self.team_clusters[defending_team]
            if len(defending_positions) < 3:
                return None

            # Backline = average x of the 3 deepest defenders
            x_coords = defending_positions[:, 0]
            sorted_x = np.sort(x_coords)

            # "Deepest" depends on which side the defending team defends
            defending_center = self.team_centers.get(defending_team)
            if defending_center is not None and defending_center[0] < self.HALF_LENGTH:
                backline_x = float(np.mean(sorted_x[:3]))
                ball_crossed = (
                    self.last_ball_position[0] >= backline_x and
                    ball_pos[0] < backline_x
                )
            else:
                backline_x = float(np.mean(sorted_x[-3:]))
                ball_crossed = (
                    self.last_ball_position[0] <= backline_x and
                    ball_pos[0] > backline_x
                )

            self._last_backline_x = backline_x

            if not ball_crossed:
                return None

            return {
                'type': 'line_break',
                'timestamp': timestamp,
                'position': ball_pos,
                'confidence': 0.75,
                'defensive_line': backline_x,
            }

        except Exception as e:
            logger.error(f"Line break detection error: {e}")
            return None

    def _detect_overload(self, frame_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Detect overload: one team has >= 3 more players in a zone than the opponent."""
        try:
            player_positions = frame_data.get('player_positions', [])
            timestamp = frame_data.get('timestamp', 0.0)

            if len(self.team_clusters) < 2:
                return None

            team_ids = list(self.team_clusters.keys())[:2]

            zone_cols = 3
            zone_rows = 2
            col_width = self.FIELD_LENGTH / zone_cols
            row_height = self.FIELD_WIDTH / zone_rows

            zone_names = [
                ['def_left', 'mid_left', 'att_left'],
                ['def_right', 'mid_right', 'att_right'],
            ]

            for row in range(zone_rows):
                for col in range(zone_cols):
                    x_min = col * col_width
                    x_max = (col + 1) * col_width
                    y_min = row * row_height
                    y_max = (row + 1) * row_height

                    zone_center = ((x_min + x_max) / 2, (y_min + y_max) / 2)
                    zone_name = zone_names[row][col]

                    counts = {}
                    for tid in team_ids:
                        positions = self.team_clusters[tid]
                        if len(positions) == 0:
                            counts[tid] = 0
                            continue
                        in_zone = (
                            (positions[:, 0] >= x_min) & (positions[:, 0] < x_max) &
                            (positions[:, 1] >= y_min) & (positions[:, 1] < y_max)
                        )
                        counts[tid] = int(np.sum(in_zone))

                    diff = counts[team_ids[0]] - counts[team_ids[1]]
                    if abs(diff) >= 3:
                        overloading_team = team_ids[0] if diff > 0 else team_ids[1]
                        return {
                            'type': 'overload',
                            'timestamp': timestamp,
                            'position': zone_center,
                            'team': overloading_team,
                            'confidence': 0.7,
                            'zone_id': zone_name,
                            'advantage': abs(diff),
                        }

            return None

        except Exception as e:
            logger.error(f"Overload detection error: {e}")
            return None

    def _detect_switch_of_play(self, frame_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Detect switch of play: ball moves > 30 m laterally within last 5 positions."""
        try:
            ball_pos = frame_data.get('ball_position')
            timestamp = frame_data.get('timestamp', 0.0)

            if not ball_pos or len(self._ball_y_history) < 5:
                return None

            history = list(self._ball_y_history)
            current_y = ball_pos[1]
            y_from_5_ago = history[-5]

            distance = abs(current_y - y_from_5_ago)

            if distance > 30.0:
                return {
                    'type': 'switch_of_play',
                    'timestamp': timestamp,
                    'position': ball_pos,
                    'confidence': 0.8,
                    'lateral_distance': float(distance),
                }

            return None

        except Exception as e:
            logger.error(f"Switch of play detection error: {e}")
            return None

    def get_event_summary(self, last_n_events: int = 10) -> Dict[str, Any]:
        """Get comprehensive summary of recent tactical events"""
        recent_events = list(self.event_history)[-last_n_events:]

        summary = {
            'total_events': len(recent_events),
            'event_types': defaultdict(int),
            'event_by_team': defaultdict(int),
            'average_confidence': 0.0,
            'phase_distribution': defaultdict(int),
            'possession_changes': 0
        }

        confidences = []
        for event in recent_events:
            event_type = event.get('type', 'unknown')
            summary['event_types'][event_type] += 1

            if 'team' in event:
                summary['event_by_team'][event['team']] += 1

            if 'confidence' in event:
                confidences.append(event['confidence'])

            if 'phase' in event:
                summary['phase_distribution'][event['phase']] += 1

            if event_type == 'possession_change':
                summary['possession_changes'] += 1

        if confidences:
            summary['average_confidence'] = float(np.mean(confidences))

        return dict(summary)

    def get_possession_stats(self) -> Dict[str, Any]:
        """Get possession statistics"""
        if not self.possession_history:
            return {}

        team_possession = defaultdict(int)
        total_changes = len(self.possession_history)

        for event in self.possession_history:
            team = event.get('team', 'unknown')
            team_possession[team] += 1

        stats = {
            'total_changes': total_changes,
            'team_possession': dict(team_possession),
            'current_possession': self.possession_team
        }

        # Calculate percentages
        if total_changes > 0:
            for team in team_possession:
                stats['team_possession'][team] = {
                    'changes': team_possession[team],
                    'percentage': team_possession[team] / total_changes
                }

        return stats
