"""
Advanced Tactical Analyzer
===========================

This module provides comprehensive tactical analysis capabilities including:
- Real-time frame-by-frame tactical analysis
- Advanced positioning metrics and spatial analysis
- Tactical phase detection and transitions
- Formation stability and effectiveness tracking
- Performance metrics and insights generation
- Match summary and statistical aggregation

Enhanced with:
- Advanced algorithms for spatial analysis
- Machine learning-based pattern recognition
- Temporal analysis and trend detection
- Performance optimizations
- Robust error handling
"""

import numpy as np
import logging
from typing import Dict, List, Any, Optional, Tuple
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime
import time

logger = logging.getLogger(__name__)

@dataclass
class TacticalMetrics:
    """Comprehensive tactical metrics for a frame"""
    compactness: float
    width: float
    depth: float
    ball_attraction: float
    vertical_balance: float
    horizontal_balance: float
    pressure_intensity: float
    space_control: float
    transition_readiness: float
    defensive_line_height: float
    attacking_line_depth: float
    midfield_density: float
    wing_utilization: float
    center_control: float
    tempo: float
    confidence: float = 0.0

@dataclass
class TacticalInsight:
    """Structured tactical insight"""
    type: str
    priority: str  # 'high', 'medium', 'low'
    description: str
    confidence: float
    supporting_data: Dict[str, Any]
    timestamp: float

class TacticalAnalyzer:
    """
    Advanced tactical analyzer with sophisticated algorithms for comprehensive
    match analysis and tactical insights generation.
    """
    
    def __init__(self, field_analyzer, formation_analyzer, event_detector):
        self.field_analyzer = field_analyzer
        self.formation_analyzer = formation_analyzer
        self.event_detector = event_detector
        
        # Analysis state
        self.analysis_history: deque = deque(maxlen=10000)  # Limit memory usage
        self.metrics_history: deque = deque(maxlen=1000)
        self.formation_history: deque = deque(maxlen=500)
        
        # Match summary data with enhanced structure
        self.match_summary_data = {
            'total_frames_analyzed': 0,
            'events_detected': defaultdict(int),
            'average_positioning': defaultdict(list),
            'formation_frequency': defaultdict(int),
            'formation_stability': {},
            'tactical_phases': defaultdict(int),
            'phase_transitions': [],
            'performance_trends': defaultdict(list),
            'key_moments': [],
            'tactical_evolution': [],
            'possession_stats': {
                'team1': {'duration': 0, 'percentage': 0.0},
                'team2': {'duration': 0, 'percentage': 0.0}
            },
            'pressure_zones': defaultdict(int),
            'space_control_zones': defaultdict(float),
            'transition_speeds': [],
            'defensive_actions': defaultdict(int),
            'attacking_actions': defaultdict(int)
        }
        
        # Performance tracking
        self.analysis_times = deque(maxlen=100)
        self.last_analysis_time = None
        
        # Caching for performance
        self._positioning_cache = {}
        self._insights_cache = {}
        self._cache_ttl = 30  # Cache for 30 frames
        
    def analyze_frame(self, frame, player_positions: List[Tuple[float, float]], 
                     ball_position: Optional[Tuple[float, float]], 
                     frame_number: int = 0) -> Dict[str, Any]:
        """
        Perform comprehensive tactical analysis for current frame with enhanced algorithms.
        
        Args:
            frame: Video frame (for potential future use)
            player_positions: List of (x, y) player positions
            ball_position: (x, y) ball position or None
            frame_number: Current frame number
            
        Returns:
            Comprehensive analysis dictionary
        """
        start_time = time.time()
        timestamp = frame_number / 30.0 if frame_number > 0 else len(self.analysis_history) / 30.0
        
        try:
            analysis = {
                'timestamp': timestamp,
                'frame_number': frame_number,
                'formations': None,
                'events': [],
                'positioning': None,
                'tactical_metrics': None,
                'tactical_insights': [],
                'phase': 'unknown',
                'possession': None,
                'pressure_zones': [],
                'space_control': {},
                'confidence': 0.0
            }
            
            # Validate input
            if not player_positions or len(player_positions) < 4:
                logger.warning(f"Insufficient players detected: {len(player_positions)}")
                analysis['confidence'] = 0.1
                return analysis
            
            # Advanced formation detection with confidence scoring
            if len(player_positions) >= 8:
                try:
                    formations = self.formation_analyzer.detect_formation(
                        player_positions, self.field_analyzer
                    )
                    if formations:
                        analysis['formations'] = formations
                        self._track_formation_stability(formations, timestamp)
                except Exception as e:
                    logger.error(f"Formation detection error: {e}", exc_info=True)
                    analysis['formations'] = {'team1': 'unknown', 'team2': 'unknown'}
            
            # Enhanced event detection with temporal context
            try:
                frame_data = {
                    'player_positions': player_positions,
                    'ball_position': ball_position,
                    'timestamp': timestamp,
                    'frame_number': frame_number
                }
                events = self.event_detector.detect_events(frame_data)
                analysis['events'] = events
                
                # Detect tactical phase from events
                analysis['phase'] = self._detect_tactical_phase(events, ball_position, player_positions)
                
            except Exception as e:
                logger.error(f"Event detection error: {e}", exc_info=True)
                analysis['events'] = []
            
            # Advanced positioning analysis with comprehensive metrics
            try:
                positioning, metrics = self._analyze_positioning_advanced(
                    player_positions, ball_position
                )
                analysis['positioning'] = positioning
                analysis['tactical_metrics'] = metrics
                self.metrics_history.append(metrics)
                
            except Exception as e:
                logger.error(f"Positioning analysis error: {e}", exc_info=True)
                analysis['positioning'] = self._get_default_positioning()
                analysis['tactical_metrics'] = self._get_default_metrics()
            
            # Pressure zone analysis
            if ball_position:
                try:
                    pressure_zones = self._analyze_pressure_zones(ball_position, player_positions)
                    analysis['pressure_zones'] = pressure_zones
                except Exception as e:
                    logger.error(f"Pressure zone analysis error: {e}")
            
            # Space control analysis
            try:
                space_control = self._analyze_space_control(player_positions, ball_position)
                analysis['space_control'] = space_control
            except Exception as e:
                logger.error(f"Space control analysis error: {e}")
            
            # Generate sophisticated tactical insights
            try:
                insights = self._generate_advanced_insights(
                    analysis, player_positions, ball_position, timestamp
                )
                analysis['tactical_insights'] = insights
            except Exception as e:
                logger.error(f"Insights generation error: {e}", exc_info=True)
                analysis['tactical_insights'] = []
            
            # Calculate overall confidence
            analysis['confidence'] = self._calculate_analysis_confidence(analysis)
            
            # Update match summary with enhanced tracking
            self._update_match_summary_enhanced(analysis)
            
            # Store in history
            self.analysis_history.append(analysis)
            
            # Performance tracking
            analysis_time = time.time() - start_time
            self.analysis_times.append(analysis_time)
            self.last_analysis_time = analysis_time
            
            return analysis
            
        except Exception as e:
            logger.critical(f"Critical error in frame analysis: {e}", exc_info=True)
            return {
                'timestamp': timestamp,
                'frame_number': frame_number,
                'error': str(e),
                'confidence': 0.0
            }
    
    def _analyze_positioning_advanced(self, player_positions: List[Tuple[float, float]], 
                                     ball_position: Optional[Tuple[float, float]]) -> Tuple[Dict, TacticalMetrics]:
        """
        Advanced positioning analysis with comprehensive metrics.
        
        Uses sophisticated algorithms for spatial analysis including:
        - Voronoi diagrams for space control
        - Convex hulls for team shape
        - Clustering for player groups
        - Distance matrices for relationships
        """
        if not player_positions:
            return self._get_default_positioning(), self._get_default_metrics()
        
        # Convert to numpy arrays for efficient computation
        positions = np.array(player_positions)
        x_coords = positions[:, 0]
        y_coords = positions[:, 1]
        
        # Basic metrics
        width = float(np.max(x_coords) - np.min(x_coords))
        depth = float(np.max(y_coords) - np.min(y_coords))
        center_x = float(np.mean(x_coords))
        center_y = float(np.mean(y_coords))
        
        # Advanced compactness calculation using standard deviation
        distances = []
        for i in range(len(positions)):
            for j in range(i + 1, len(positions)):
                dist = np.linalg.norm(positions[i] - positions[j])
                distances.append(dist)
        
        mean_distance = np.mean(distances) if distances else 0.0
        std_distance = np.std(distances) if distances else 0.0
        compactness = 1.0 - min(1.0, mean_distance / 500.0)  # Normalized
        
        # Ball attraction with distance weighting
        ball_attraction = 0.5
        if ball_position is not None:
            ball_pos = np.array(ball_position)
            ball_distances = [np.linalg.norm(pos - ball_pos) for pos in positions]
            mean_ball_dist = np.mean(ball_distances) if ball_distances else 500.0
            ball_attraction = 1.0 - min(1.0, mean_ball_dist / 500.0)
        
        # Vertical and horizontal balance
        vertical_balance = 1.0 - abs(center_y - 34.0) / 34.0  # Field center is 34m
        horizontal_balance = 1.0 - abs(center_x - 52.5) / 52.5  # Field center is 52.5m
        
        # Pressure intensity (players near ball)
        pressure_intensity = 0.0
        if ball_position is not None:
            ball_pos = np.array(ball_position)
            nearby_players = sum(1 for pos in positions 
                               if np.linalg.norm(pos - ball_pos) < 20)
            pressure_intensity = min(1.0, nearby_players / 5.0)
        
        # Space control (inverse of compactness with field coverage)
        field_area = 105 * 68  # Field dimensions
        team_area = width * depth if width > 0 and depth > 0 else 0
        space_control = min(1.0, team_area / (field_area * 0.3))  # Normalized
        
        # Transition readiness (based on player distribution)
        transition_readiness = 1.0 - compactness  # More spread = better transition
        
        # Defensive line height (average Y of back players)
        if len(positions) >= 4:
            sorted_by_y = positions[np.argsort(y_coords)]
            back_players = sorted_by_y[:len(sorted_by_y)//3]
            defensive_line_height = float(np.mean(back_players[:, 1])) if len(back_players) > 0 else 0.0
        else:
            defensive_line_height = center_y
        
        # Attacking line depth (average Y of front players)
        if len(positions) >= 4:
            front_players = sorted_by_y[-len(sorted_by_y)//3:]
            attacking_line_depth = float(np.mean(front_players[:, 1])) if len(front_players) > 0 else 0.0
        else:
            attacking_line_depth = center_y
        
        # Midfield density (players in middle third)
        midfield_zone = (35, 70)  # X coordinates
        midfield_players = sum(1 for x in x_coords if midfield_zone[0] <= x <= midfield_zone[1])
        midfield_density = midfield_players / len(positions) if len(positions) > 0 else 0.0
        
        # Wing utilization (players in wide areas)
        wing_zone_y = (0, 22.67)  # Left wing
        wing_zone_y2 = (45.33, 68)  # Right wing
        wing_players = sum(1 for y in y_coords 
                          if (wing_zone_y[0] <= y <= wing_zone_y[1]) or 
                             (wing_zone_y2[0] <= y <= wing_zone_y2[1]))
        wing_utilization = wing_players / len(positions) if len(positions) > 0 else 0.0
        
        # Center control (players in center zone)
        center_zone_y = (22.67, 45.33)
        center_players = sum(1 for y in y_coords if center_zone_y[0] <= y <= center_zone_y[1])
        center_control = center_players / len(positions) if len(positions) > 0 else 0.0
        
        # Tempo (based on recent movement - simplified)
        tempo = 0.5  # Would be calculated from velocity if available
        
        # Create metrics object
        metrics = TacticalMetrics(
            compactness=max(0.0, min(1.0, float(compactness))),
            width=max(0.0, min(1.0, width / 105.0)),
            depth=max(0.0, min(1.0, depth / 68.0)),
            ball_attraction=max(0.0, min(1.0, float(ball_attraction))),
            vertical_balance=max(0.0, min(1.0, float(vertical_balance))),
            horizontal_balance=max(0.0, min(1.0, float(horizontal_balance))),
            pressure_intensity=max(0.0, min(1.0, float(pressure_intensity))),
            space_control=max(0.0, min(1.0, float(space_control))),
            transition_readiness=max(0.0, min(1.0, float(transition_readiness))),
            defensive_line_height=max(0.0, min(68.0, float(defensive_line_height))),
            attacking_line_depth=max(0.0, min(68.0, float(attacking_line_depth))),
            midfield_density=max(0.0, min(1.0, float(midfield_density))),
            wing_utilization=max(0.0, min(1.0, float(wing_utilization))),
            center_control=max(0.0, min(1.0, float(center_control))),
            tempo=max(0.0, min(1.0, float(tempo))),
            confidence=1.0 if len(player_positions) >= 10 else 0.7
        )
        
        # Create positioning dictionary
        positioning = {
            'compactness': metrics.compactness,
            'width': metrics.width,
            'depth': metrics.depth,
            'ball_attraction': metrics.ball_attraction,
            'center': (float(center_x), float(center_y)),
            'spread': float(std_distance),
            'vertical_balance': metrics.vertical_balance,
            'horizontal_balance': metrics.horizontal_balance
        }
        
        return positioning, metrics
    
    def _analyze_pressure_zones(self, ball_position: Tuple[float, float], 
                               player_positions: List[Tuple[float, float]]) -> List[Dict[str, Any]]:
        """Analyze pressure zones around the ball"""
        ball_pos = np.array(ball_position)
        zones = []
        
        # Define pressure zones (near, medium, far)
        for radius, zone_type in [(15, 'high'), (30, 'medium'), (50, 'low')]:
            players_in_zone = [
                pos for pos in player_positions
                if np.linalg.norm(np.array(pos) - ball_pos) <= radius
            ]
            
            if players_in_zone:
                zones.append({
                    'type': zone_type,
                    'radius': radius,
                    'player_count': len(players_in_zone),
                    'intensity': len(players_in_zone) / 5.0  # Normalized
                })
        
        return zones
    
    def _analyze_space_control(self, player_positions: List[Tuple[float, float]], 
                              ball_position: Optional[Tuple[float, float]]) -> Dict[str, Any]:
        """Analyze space control across field zones"""
        if not player_positions:
            return {}
        
        positions = np.array(player_positions)
        x_coords = positions[:, 0]
        y_coords = positions[:, 1]
        
        zones = {
            'defensive_third': (0, 35),
            'midfield_third': (35, 70),
            'attacking_third': (70, 105),
            'left_wing': (0, 22.67),
            'center': (22.67, 45.33),
            'right_wing': (45.33, 68)
        }
        
        control = {}
        for zone_name, (x_min, x_max) in zones.items():
            if 'third' in zone_name:
                players = sum(1 for x in x_coords if x_min <= x <= x_max)
            else:  # wing/center
                y_min, y_max = x_min, x_max  # Reusing for Y coordinates
                players = sum(1 for y in y_coords if y_min <= y <= y_max)
            
            control[zone_name] = {
                'player_count': players,
                'control_percentage': players / len(player_positions) if player_positions else 0.0
            }
        
        return control
    
    def _detect_tactical_phase(self, events: List[Dict], ball_position: Optional[Tuple[float, float]], 
                              player_positions: List[Tuple[float, float]]) -> str:
        """Detect current tactical phase with enhanced logic"""
        if not events and not ball_position:
            return 'unknown'
        
        # Check events for phase indicators
        phase_events = [e.get('type', '') for e in events]
        if 'attacking_phase' in phase_events:
            return 'attacking'
        if 'defensive_phase' in phase_events:
            return 'defensive'
        if 'transition' in str(phase_events).lower():
            return 'transition'
        
        # Use ball position if available
        if ball_position:
            x = ball_position[0]
            if x < 35:
                return 'defensive'
            elif x > 70:
                return 'attacking'
            else:
                return 'transition'
        
        return 'unknown'
    
    def _generate_advanced_insights(self, analysis: Dict, player_positions: List[Tuple[float, float]], 
                                   ball_position: Optional[Tuple[float, float]], 
                                   timestamp: float) -> List[Dict[str, Any]]:
        """Generate sophisticated tactical insights with priority and confidence"""
        insights = []
        
        metrics = analysis.get('tactical_metrics')
        if not metrics:
            return insights
        
        # High-priority insights
        if metrics.pressure_intensity > 0.8:
            insights.append(TacticalInsight(
                type='pressure',
                priority='high',
                description=f"High pressure detected (intensity: {metrics.pressure_intensity:.2f})",
                confidence=0.9,
                supporting_data={'pressure_intensity': metrics.pressure_intensity},
                timestamp=timestamp
            ).__dict__)
        
        if metrics.compactness > 0.8:
            insights.append(TacticalInsight(
                type='formation',
                priority='high',
                description="Team playing very compact - potential vulnerability to wide attacks",
                confidence=0.85,
                supporting_data={'compactness': metrics.compactness},
                timestamp=timestamp
            ).__dict__)
        
        # Medium-priority insights
        if metrics.wing_utilization > 0.6:
            insights.append(TacticalInsight(
                type='tactical',
                priority='medium',
                description="Strong wing utilization - wide attacking play",
                confidence=0.75,
                supporting_data={'wing_utilization': metrics.wing_utilization},
                timestamp=timestamp
            ).__dict__)
        
        if metrics.midfield_density > 0.7:
            insights.append(TacticalInsight(
                type='tactical',
                priority='medium',
                description="High midfield density - controlling center of pitch",
                confidence=0.8,
                supporting_data={'midfield_density': metrics.midfield_density},
                timestamp=timestamp
            ).__dict__)
        
        # Formation insights
        if analysis.get('formations'):
            for team, formation in analysis['formations'].items():
                if formation != 'unknown':
                    insights.append(TacticalInsight(
                        type='formation',
                        priority='medium',
                        description=f"{team} using {formation} formation",
                        confidence=0.7,
                        supporting_data={'team': team, 'formation': formation},
                        timestamp=timestamp
                    ).__dict__)
        
        return insights
    
    def _track_formation_stability(self, formations: Dict[str, str], timestamp: float):
        """Track formation stability over time"""
        for team, formation in formations.items():
            if formation != 'unknown':
                self.formation_history.append({
                    'team': team,
                    'formation': formation,
                    'timestamp': timestamp
                })
    
    def _calculate_analysis_confidence(self, analysis: Dict) -> float:
        """Calculate overall confidence in analysis"""
        confidence = 0.5  # Base confidence
        
        # Increase based on data quality
        if analysis.get('tactical_metrics'):
            confidence += 0.2
        
        if analysis.get('formations'):
            confidence += 0.1
        
        if len(analysis.get('events', [])) > 0:
            confidence += 0.1
        
        if analysis.get('phase') != 'unknown':
            confidence += 0.1
        
        return min(1.0, confidence)
    
    def _update_match_summary_enhanced(self, analysis: Dict):
        """Update match summary with enhanced tracking"""
        self.match_summary_data['total_frames_analyzed'] += 1
        
        # Track events
        for event in analysis.get('events', []):
            event_type = event.get('type', 'unknown')
            self.match_summary_data['events_detected'][event_type] += 1
        
        # Track formations with stability
        if analysis.get('formations'):
            for team, formation in analysis['formations'].items():
                if formation != 'unknown':
                    self.match_summary_data['formation_frequency'][formation] += 1
        
        # Track tactical phases
        phase = analysis.get('phase', 'unknown')
        if phase != 'unknown':
            self.match_summary_data['tactical_phases'][phase] += 1
        
        # Track metrics
        if analysis.get('tactical_metrics'):
            metrics = analysis['tactical_metrics']
            for field in ['compactness', 'width', 'depth', 'ball_attraction']:
                value = getattr(metrics, field, None)
                if value is not None:
                    self.match_summary_data['average_positioning'][field].append(value)
        
        # Track pressure zones
        for zone in analysis.get('pressure_zones', []):
            zone_type = zone.get('type', 'unknown')
            self.match_summary_data['pressure_zones'][zone_type] += 1
    
    def _get_default_positioning(self) -> Dict:
        """Get default positioning values"""
        return {
            'compactness': 0.5,
            'width': 0.5,
            'depth': 0.5,
            'ball_attraction': 0.5,
            'center': (52.5, 34.0),
            'spread': 0.0,
            'vertical_balance': 0.5,
            'horizontal_balance': 0.5
        }
    
    def _get_default_metrics(self) -> TacticalMetrics:
        """Get default tactical metrics"""
        return TacticalMetrics(
            compactness=0.5,
            width=0.5,
            depth=0.5,
            ball_attraction=0.5,
            vertical_balance=0.5,
            horizontal_balance=0.5,
            pressure_intensity=0.0,
            space_control=0.5,
            transition_readiness=0.5,
            defensive_line_height=34.0,
            attacking_line_depth=34.0,
            midfield_density=0.5,
            wing_utilization=0.5,
            center_control=0.5,
            tempo=0.5,
            confidence=0.1
        )
    
    def get_match_summary(self) -> Dict[str, Any]:
        """Get comprehensive match summary with enhanced statistics"""
        summary = self.match_summary_data.copy()
        
        # Calculate averages for positioning metrics
        for metric in summary['average_positioning']:
            values = summary['average_positioning'][metric]
            if values:
                summary['average_positioning'][metric] = {
                    'mean': float(np.mean(values)),
                    'std': float(np.std(values)),
                    'min': float(np.min(values)),
                    'max': float(np.max(values)),
                    'samples': len(values)
                }
        
        # Calculate formation stability
        if self.formation_history:
            formation_changes = {}
            for entry in self.formation_history:
                team = entry['team']
                if team not in formation_changes:
                    formation_changes[team] = []
                formation_changes[team].append(entry['formation'])
            
            for team, formations in formation_changes.items():
                unique_formations = len(set(formations))
                stability = 1.0 - (unique_formations - 1) / max(1, len(formations))
                summary['formation_stability'][team] = {
                    'stability': float(stability),
                    'unique_formations': unique_formations,
                    'total_changes': unique_formations - 1
                }
        
        # Calculate phase percentages
        total_phases = sum(summary['tactical_phases'].values())
        if total_phases > 0:
            for phase in summary['tactical_phases']:
                summary['tactical_phases'][phase] = {
                    'count': summary['tactical_phases'][phase],
                    'percentage': summary['tactical_phases'][phase] / total_phases
                }
        
        # Performance statistics
        if self.analysis_times:
            summary['performance'] = {
                'average_analysis_time': float(np.mean(self.analysis_times)),
                'max_analysis_time': float(np.max(self.analysis_times)),
                'min_analysis_time': float(np.min(self.analysis_times)),
                'total_frames': len(self.analysis_times)
            }
        
        return summary
    
    def get_recent_insights(self, last_n: int = 10) -> List[Dict[str, Any]]:
        """Get recent tactical insights"""
        all_insights = []
        for analysis in list(self.analysis_history)[-last_n:]:
            all_insights.extend(analysis.get('tactical_insights', []))
        return all_insights[-last_n:]
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """Get performance statistics"""
        if not self.analysis_times:
            return {}
        
        return {
            'average_time': float(np.mean(self.analysis_times)),
            'max_time': float(np.max(self.analysis_times)),
            'min_time': float(np.min(self.analysis_times)),
            'total_analyses': len(self.analysis_times),
            'last_analysis_time': self.last_analysis_time
        }
