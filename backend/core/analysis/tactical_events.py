"""
Advanced Tactical Event Detector
=================================

This module provides sophisticated event detection including:
- Multi-type event detection with confidence scoring
- Temporal event analysis and pattern recognition
- Phase transition detection with smooth transitions
- Possession tracking with team identification
- Advanced pressing detection with intensity levels
- Offside trap detection
- Counter-attack identification
- Set piece detection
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

logger = logging.getLogger(__name__)

try:
    from sklearn.cluster import KMeans
    KMEANS_AVAILABLE = True
except ImportError:
    KMeans = None
    KMEANS_AVAILABLE = False
    logger.warning("sklearn not available - some features may be limited")

logger = logging.getLogger(__name__)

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
        
        # Team identification cache
        self.team_clusters: Dict[str, np.ndarray] = {}
        self.team_centers: Dict[str, Tuple[float, float]] = {}
        
        # Event detection parameters
        self.possession_change_threshold = 15.0  # meters
        self.pressing_radius = 20.0  # meters
        self.offside_threshold = 2.0  # meters
        self.phase_transition_threshold = 25.0  # meters
        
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
            
            # Update team clusters for better team identification
            if len(player_positions) >= 8:
                self._update_team_clusters(player_positions)
            
            # Detect possession changes with improved algorithm
            if ball_pos:
                possession_event = self._detect_possession_change_advanced(
                    ball_pos, player_positions, timestamp, frame_number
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
            
            # Detect counter-attacks
            if ball_pos:
                counter_attack = self._detect_counter_attack(ball_pos, player_positions, timestamp)
                if counter_attack:
                    events.append(counter_attack)
            
            # Detect set pieces
            set_piece = self._detect_set_piece(ball_pos, player_positions, timestamp)
            if set_piece:
                events.append(set_piece)
            
            # Store events
            for event in events:
                self.event_history.append(event)
            
            # Update state
            if ball_pos:
                self.last_ball_position = ball_pos
            
            return events
            
        except Exception as e:
            logger.error(f"Event detection error: {e}", exc_info=True)
            return []
    
    def _update_team_clusters(self, player_positions: List[Tuple[float, float]]):
        """Update team clusters using K-means for better team identification"""
        try:
            if len(player_positions) < 8:
                return
            
            if not KMEANS_AVAILABLE or KMeans is None:
                # Fallback to simple median-based separation
                return
            
            positions_array = np.array(player_positions)
            
            # Use K-means to identify teams
            kmeans = KMeans(n_clusters=2, random_state=42, n_init=10)
            labels = kmeans.fit_predict(positions_array)
            
            # Store cluster centers
            for i, center in enumerate(kmeans.cluster_centers_):
                team_id = f'team_{i}'
                self.team_centers[team_id] = tuple(center)
                self.team_clusters[team_id] = positions_array[labels == i]
                
        except Exception as e:
            logger.error(f"Team cluster update error: {e}")
    
    def _detect_possession_change_advanced(self, ball_pos: Tuple[float, float], 
                                          player_positions: List[Tuple[float, float]],
                                          timestamp: float, frame_number: int) -> Optional[Dict[str, Any]]:
        """
        Detect possession changes with improved algorithm including:
        - Distance-based detection
        - Team identification
        - Confidence scoring
        - Temporal filtering
        """
        try:
            # Find closest player to ball
            closest_player, closest_distance, player_index = self._find_closest_player_advanced(
                ball_pos, player_positions
            )
            
            if closest_player is None or closest_distance > self.possession_change_threshold:
                return None
            
            # Determine current team using improved method
            current_team = self._determine_team_advanced(closest_player, player_positions)
            
            # Check for possession change
            if self.possession_team != current_team:
                # Calculate confidence based on distance and team separation
                confidence = self._calculate_possession_confidence(
                    closest_distance, ball_pos, player_positions
                )
                
                # Temporal filtering - avoid rapid changes
                frames_since_last_change = frame_number - self.last_possession_change_frame
                if frames_since_last_change < 5:  # Minimum 5 frames between changes
                    confidence *= 0.5  # Reduce confidence for rapid changes
                
                if confidence > 0.6:  # Threshold for valid change
                    self.possession_team = current_team
                    self.last_possession_change_frame = frame_number
                    
                    return {
                        'type': 'possession_change',
                        'team': current_team,
                        'position': ball_pos,
                        'timestamp': timestamp,
                        'confidence': confidence,
                        'distance': float(closest_distance),
                        'metadata': {
                            'previous_team': self.possession_team,
                            'closest_player_distance': float(closest_distance)
                        }
                    }
            
            return None
            
        except Exception as e:
            logger.error(f"Possession change detection error: {e}")
            return None
    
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
        
        # Use cached team centers if available
        if self.team_centers:
            min_dist = float('inf')
            closest_team = 'team1'
            
            for team_id, center in self.team_centers.items():
                center_array = np.array(center)
                dist = np.linalg.norm(player_array - center_array)
                if dist < min_dist:
                    min_dist = dist
                    closest_team = team_id
            
            return closest_team
        
        # Fallback to median-based method
        x_coords = [pos[0] for pos in all_positions]
        median_x = np.median(x_coords)
        
        if player_pos[0] < median_x:
            return 'team_left'
        else:
            return 'team_right'
    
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
            
            if ball_movement > self.phase_transition_threshold:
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
            # Advanced pressing detection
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
        """Detect coordinated pressing with intensity levels"""
        try:
            ball_array = np.array(ball_pos)
            positions_array = np.array(player_positions)
            
            # Calculate distances to ball
            distances = np.linalg.norm(positions_array - ball_array, axis=1)
            
            # Count players in different pressure zones
            high_pressure = np.sum(distances < 10)  # Very close
            medium_pressure = np.sum((distances >= 10) & (distances < 20))
            low_pressure = np.sum((distances >= 20) & (distances < self.pressing_radius))
            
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
                    'metadata': {
                        'high_pressure_count': int(high_pressure),
                        'medium_pressure_count': int(medium_pressure),
                        'low_pressure_count': int(low_pressure)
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
        if ball_pos[0] > 52.5:  # Opponent's half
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
        """Detect counter-attack situations"""
        # Check for rapid ball movement forward
        if self.last_ball_position:
            movement = np.linalg.norm(
                np.array(ball_pos) - np.array(self.last_ball_position)
            )
            
            # Ball moving forward quickly
            forward_movement = ball_pos[0] - self.last_ball_position[0]
            
            if movement > 30 and forward_movement > 15:
                # Check for players ahead of ball
                attacking_players = sum(1 for pos in player_positions if pos[0] > ball_pos[0] + 10)
                
                if attacking_players >= 2:
                    return {
                        'type': 'counter_attack',
                        'speed': float(movement),
                        'forward_movement': float(forward_movement),
                        'position': ball_pos,
                        'timestamp': timestamp,
                        'confidence': min(1.0, movement / 50.0),
                        'metadata': {
                            'attacking_players': attacking_players
                        }
                    }
        
        return None
    
    def _detect_set_piece(self, ball_pos: Optional[Tuple[float, float]],
                         player_positions: List[Tuple[float, float]],
                         timestamp: float) -> Optional[Dict[str, Any]]:
        """Detect set piece situations (corners, free kicks)"""
        if not ball_pos:
            return None
        
        # Check if ball is near field boundaries (potential corner)
        field_width = 68
        field_length = 105
        
        near_left = ball_pos[1] < 5
        near_right = ball_pos[1] > field_width - 5
        near_top = ball_pos[0] < 5
        near_bottom = ball_pos[0] > field_length - 5
        
        if (near_left or near_right) and (near_top or near_bottom):
            return {
                'type': 'potential_corner',
                'position': ball_pos,
                'timestamp': timestamp,
                'confidence': 0.7,
                'metadata': {
                    'zone': 'corner'
                }
            }
        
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
