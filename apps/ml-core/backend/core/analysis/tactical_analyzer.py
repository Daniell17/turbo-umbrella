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

Refactored to delegate complex calculations to dedicated sub-modules.
"""

import numpy as np
import logging
from typing import Dict, List, Any, Optional, Tuple
from collections import defaultdict, deque
from dataclasses import asdict
from datetime import datetime
import time

from backend.core.analysis.models import TacticalMetrics, TacticalInsight
from backend.core.analysis.metrics.positioning import PositioningCalculator
from backend.core.analysis.metrics.insights import InsightGenerator

logger = logging.getLogger(__name__)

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
        
        # Match summary data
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
        
        # Caching
        self._positioning_cache = {}
        self._insights_cache = {}
        self._cache_ttl = 30
        
    def analyze_frame(self, frame, player_positions: List[Tuple[float, float]], 
                     ball_position: Optional[Tuple[float, float]], 
                     frame_number: int = 0) -> Dict[str, Any]:
        """
        Perform comprehensive tactical analysis for current frame.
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
                analysis['confidence'] = 0.1
                return analysis
            
            # Formation detection
            if len(player_positions) >= 8:
                try:
                    formations = self.formation_analyzer.detect_formation(
                        player_positions, self.field_analyzer
                    )
                    if formations:
                        analysis['formations'] = formations
                        self._track_formation_stability(formations, timestamp)
                except Exception as e:
                    logger.error(f"Formation detection error: {e}")
                    analysis['formations'] = {'team1': 'unknown', 'team2': 'unknown'}
            
            # Event detection
            try:
                frame_data = {
                    'player_positions': player_positions,
                    'ball_position': ball_position,
                    'timestamp': timestamp,
                    'frame_number': frame_number
                }
                events = self.event_detector.detect_events(frame_data)
                analysis['events'] = events
                
                # Detect tactical phase
                analysis['phase'] = self._detect_tactical_phase(events, ball_position, player_positions)
                
            except Exception as e:
                logger.error(f"Event detection error: {e}")
                analysis['events'] = []
            
            # Positioning analysis (Delegated)
            try:
                positioning, metrics = PositioningCalculator.calculate(player_positions, ball_position)
                analysis['positioning'] = positioning
                analysis['tactical_metrics'] = metrics
                self.metrics_history.append(metrics)
                
            except Exception as e:
                logger.error(f"Positioning analysis error: {e}", exc_info=True)
                analysis['positioning'] = PositioningCalculator._get_default_positioning()
                analysis['tactical_metrics'] = PositioningCalculator._get_default_metrics()
            
            # Pressure zone analysis (Simplified here, could be extracted too)
            if ball_position:
                try:
                    analysis['pressure_zones'] = self._analyze_pressure_zones(ball_position, player_positions)
                except Exception as e:
                    logger.error(f"Pressure zone analysis error: {e}")
            
            # Space control analysis (Simplified here, could be extracted too)
            try:
                analysis['space_control'] = self._analyze_space_control(player_positions, ball_position)
            except Exception as e:
                logger.error(f"Space control analysis error: {e}")
            
            # Insight generation (Delegated)
            try:
                insights = InsightGenerator.generate(analysis, player_positions, ball_position, timestamp)
                analysis['tactical_insights'] = insights
            except Exception as e:
                logger.error(f"Insights generation error: {e}", exc_info=True)
                analysis['tactical_insights'] = []
            
            # Calculate overall confidence
            analysis['confidence'] = self._calculate_analysis_confidence(analysis)
            
            # Update match summary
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

    def _analyze_pressure_zones(self, ball_position: Tuple[float, float], 
                               player_positions: List[Tuple[float, float]]) -> List[Dict[str, Any]]:
        """Analyze pressure zones around the ball"""
        ball_pos = np.array(ball_position)
        zones = []
        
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
            else:
                y_min, y_max = x_min, x_max
                players = sum(1 for y in y_coords if y_min <= y <= y_max)
            
            control[zone_name] = {
                'player_count': players,
                'control_percentage': players / len(player_positions) if player_positions else 0.0
            }
        
        return control
    
    def _detect_tactical_phase(self, events: List[Dict], ball_position: Optional[Tuple[float, float]], 
                              player_positions: List[Tuple[float, float]]) -> str:
        """Detect current tactical phase"""
        if not events and not ball_position:
            return 'unknown'
        
        phase_events = [e.get('type', '') for e in events]
        if 'attacking_phase' in phase_events:
            return 'attacking'
        if 'defensive_phase' in phase_events:
            return 'defensive'
        if 'transition' in str(phase_events).lower():
            return 'transition'
        
        if ball_position:
            x = ball_position[0]
            if x < 35:
                return 'defensive'
            elif x > 70:
                return 'attacking'
            else:
                return 'transition'
        
        return 'unknown'
    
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
        confidence = 0.5
        if analysis.get('tactical_metrics'): confidence += 0.2
        if analysis.get('formations'): confidence += 0.1
        if len(analysis.get('events', [])) > 0: confidence += 0.1
        if analysis.get('phase') != 'unknown': confidence += 0.1
        return min(1.0, confidence)
    
    def _update_match_summary_enhanced(self, analysis: Dict):
        """Update match summary with enhanced tracking"""
        self.match_summary_data['total_frames_analyzed'] += 1
        
        for event in analysis.get('events', []):
            event_type = event.get('type', 'unknown')
            self.match_summary_data['events_detected'][event_type] += 1
        
        if analysis.get('formations'):
            for team, formation in analysis['formations'].items():
                if formation != 'unknown':
                    self.match_summary_data['formation_frequency'][formation] += 1
        
        phase = analysis.get('phase', 'unknown')
        if phase != 'unknown':
            self.match_summary_data['tactical_phases'][phase] += 1
        
        if analysis.get('tactical_metrics'):
            metrics = analysis['tactical_metrics']
            for field in ['compactness', 'width', 'depth', 'ball_attraction']:
                value = getattr(metrics, field, None)
                if value is not None:
                    self.match_summary_data['average_positioning'][field].append(value)
        
        for zone in analysis.get('pressure_zones', []):
            zone_type = zone.get('type', 'unknown')
            self.match_summary_data['pressure_zones'][zone_type] += 1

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
