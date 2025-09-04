import numpy as np
import time
from typing import Dict, List, Any, Optional

class TacticalAnalyzer:
    def __init__(self, field_analyzer, formation_analyzer, event_detector):
        self.field_analyzer = field_analyzer
        self.formation_analyzer = formation_analyzer
        self.event_detector = event_detector
        self.analysis_history = []
        self.match_summary_data = {
            'total_frames_analyzed': 0,
            'events_detected': {},
            'average_positioning': {},
            'formation_frequency': {},
            'tactical_phases': {}
        }
        
    def analyze_frame(self, frame, player_positions, ball_position):
        """Perform complete tactical analysis for current frame"""
        timestamp = len(self.analysis_history)
        
        analysis = {
            'timestamp': timestamp,
            'formations': None,
            'events': [],
            'positioning': None,
            'tactical_insights': []
        }
        
        # Basic formation detection
        if len(player_positions) >= 8:
            try:
                formations = self.formation_analyzer.detect_formation(
                    player_positions, self.field_analyzer
                )
                analysis['formations'] = formations
            except Exception as e:
                print(f"Formation detection error: {e}")
                analysis['formations'] = {'team1': '4-4-2', 'team2': '4-4-2'}  # Default
        
        # Event detection
        try:
            frame_data = {
                'player_positions': player_positions,
                'ball_position': ball_position
            }
            events = self.event_detector.detect_events(frame_data)
            analysis['events'] = events
        except Exception as e:
            print(f"Event detection error: {e}")
            analysis['events'] = []
        
        # Positioning analysis
        try:
            positioning = self._analyze_positioning(player_positions, ball_position)
            analysis['positioning'] = positioning
        except Exception as e:
            print(f"Positioning analysis error: {e}")
            analysis['positioning'] = {
                'compactness': 0.5,
                'width': 0.5,
                'depth': 0.5,
                'ball_attraction': 0.5
            }
        
        # Basic tactical insights
        try:
            insights = self._generate_basic_insights(analysis, player_positions, ball_position)
            analysis['tactical_insights'] = insights
        except Exception as e:
            print(f"Insights generation error: {e}")
            analysis['tactical_insights'] = ["Analysis in progress..."]
        
        # Update match summary
        self._update_match_summary(analysis)
        
        self.analysis_history.append(analysis)
        return analysis
    
    def _analyze_positioning(self, player_positions, ball_position):
        """Analyze team positioning and spatial relationships"""
        if not player_positions or not ball_position:
            return {
                'compactness': 0.5,
                'width': 0.5,
                'depth': 0.5,
                'ball_attraction': 0.5
            }
        
        # Calculate basic positioning metrics
        x_coords = [pos[0] for pos in player_positions]
        y_coords = [pos[1] for pos in player_positions]
        
        # Width (spread across field)
        width = (max(x_coords) - min(x_coords)) / 1000.0  # Normalize
        
        # Depth (vertical spread)
        depth = (max(y_coords) - min(y_coords)) / 1000.0  # Normalize
        
        # Compactness (how close players are to each other)
        distances = []
        for i in range(len(player_positions)):
            for j in range(i+1, len(player_positions)):
                dist = np.sqrt((x_coords[i] - x_coords[j])**2 + (y_coords[i] - y_coords[j])**2)
                distances.append(dist)
        
        compactness = 1.0 - (np.mean(distances) / 1000.0) if distances else 0.5
        
        # Ball attraction (how close players are to ball)
        ball_distances = []
        for pos in player_positions:
            dist = np.sqrt((pos[0] - ball_position[0])**2 + (pos[1] - ball_position[1])**2)
            ball_distances.append(dist)
        
        ball_attraction = 1.0 - (np.mean(ball_distances) / 1000.0) if ball_distances else 0.5
        
        return {
            'compactness': max(0.0, min(1.0, float(compactness))),
            'width': max(0.0, min(1.0, float(width))),
            'depth': max(0.0, min(1.0, float(depth))),
            'ball_attraction': max(0.0, min(1.0, float(ball_attraction)))
        }
    
    def _generate_basic_insights(self, analysis, player_positions, ball_position):
        """Generate basic tactical insights"""
        insights = []
        
        if analysis['positioning']:
            pos = analysis['positioning']
            
            if pos['compactness'] > 0.7:
                insights.append("Team playing compact defense")
            elif pos['compactness'] < 0.3:
                insights.append("Team spread out across field")
            
            if pos['ball_attraction'] > 0.7:
                insights.append("High pressure on ball carrier")
            elif pos['ball_attraction'] < 0.3:
                insights.append("Team maintaining defensive shape")
            
            if pos['width'] > 0.7:
                insights.append("Wide attacking play")
            elif pos['width'] < 0.3:
                insights.append("Narrow attacking approach")
        
        if analysis['formations']:
            insights.append(f"Formation detected: {analysis['formations'].get('team1', 'Unknown')}")
        
        if len(player_positions) >= 10:
            insights.append("Full team detected")
        elif len(player_positions) >= 6:
            insights.append("Partial team analysis")
        else:
            insights.append("Limited player detection")
        
        return insights if insights else ["Analysis in progress..."]
    
    def _update_match_summary(self, analysis):
        """Update match summary statistics"""
        self.match_summary_data['total_frames_analyzed'] += 1
        
        # Count events
        for event in analysis['events']:
            event_type = event.get('type', 'unknown')
            self.match_summary_data['events_detected'][event_type] = \
                self.match_summary_data['events_detected'].get(event_type, 0) + 1
        
        # Track formations
        if analysis['formations']:
            for team, formation in analysis['formations'].items():
                self.match_summary_data['formation_frequency'][formation] = \
                    self.match_summary_data['formation_frequency'].get(formation, 0) + 1
        
        # Track positioning averages
        if analysis['positioning']:
            for metric, value in analysis['positioning'].items():
                if metric not in self.match_summary_data['average_positioning']:
                    self.match_summary_data['average_positioning'][metric] = []
                self.match_summary_data['average_positioning'][metric].append(value)
    
    def get_match_summary(self):
        """Get comprehensive match summary"""
        # Calculate averages for positioning metrics
        for metric in self.match_summary_data['average_positioning']:
            values = self.match_summary_data['average_positioning'][metric]
            if values:
                self.match_summary_data['average_positioning'][metric] = float(np.mean(values))
        
        # Calculate tactical phases
        total_frames = self.match_summary_data['total_frames_analyzed']
        if total_frames > 0:
            self.match_summary_data['tactical_phases'] = {
                'attacking_phase': len([e for e in self.match_summary_data['events_detected'].keys() if 'attack' in e.lower()]) / total_frames,
                'defensive_phase': len([e for e in self.match_summary_data['events_detected'].keys() if 'defense' in e.lower()]) / total_frames,
                'transition_phase': len([e for e in self.match_summary_data['events_detected'].keys() if 'transition' in e.lower()]) / total_frames
            }
        
        return self.match_summary_data
