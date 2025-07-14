import numpy as np

class TacticalAnalyzer:
    def __init__(self, field_analyzer, formation_analyzer, event_detector):
        self.field_analyzer = field_analyzer
        self.formation_analyzer = formation_analyzer
        self.event_detector = event_detector
        self.analysis_history = []
        
    def analyze_frame(self, frame, player_positions, ball_position):
        """Perform complete tactical analysis for current frame"""
        analysis = {
            'timestamp': len(self.analysis_history),
            'formations': None,
            'events': [],
            'positioning': None,
            'tactical_insights': []
        }
        
        # Formation analysis
        if len(player_positions) >= 8:
            formations = self.formation_analyzer.detect_formation(
                player_positions, self.field_analyzer
            )
            analysis['formations'] = formations
            
        # Event detection
        frame_data = {
            'player_positions': player_positions,
            'ball_position': ball_position
        }
        events = self.event_detector.detect_events(frame_data)
        analysis['events'] = events
        
        # Positioning analysis
        positioning = self._analyze_positioning(player_positions, ball_position)
        analysis['positioning'] = positioning
        
        # Generate tactical insights
        insights = self._generate_insights(analysis)
        analysis['tactical_insights'] = insights
        
        self.analysis_history.append(analysis)
        return analysis
    
    def _analyze_positioning(self, player_positions, ball_position):
        """Analyze team positioning and spatial relationships"""
        if not player_positions or not ball_position:
            return None
            
        field_positions = []
        for pos in player_positions:
            field_pos = self.field_analyzer.pixel_to_field_coords(pos)
            if field_pos is not None:
                field_positions.append(field_pos)
                
        if len(field_positions) < 6:
            return None
            
        return {
            'compactness': self._calculate_team_compactness(field_positions),
            'width': self._calculate_team_width(field_positions),
            'depth': self._calculate_team_depth(field_positions),
            'ball_attraction': self._calculate_ball_attraction(field_positions, ball_position)
        }
    
    def _calculate_team_compactness(self, positions):
        """Calculate how compact the team is"""
        if len(positions) < 2:
            return 0
            
        center = np.mean(positions, axis=0)
        distances = [np.linalg.norm(np.array(pos) - center) for pos in positions]
        return np.mean(distances)
    
    def _calculate_team_width(self, positions):
        """Calculate team width (y-axis spread)"""
        if not positions:
            return 0
        y_coords = [pos[1] for pos in positions]
        return max(y_coords) - min(y_coords)
    
    def _calculate_team_depth(self, positions):
        """Calculate team depth (x-axis spread)"""
        if not positions:
            return 0
        x_coords = [pos[0] for pos in positions]
        return max(x_coords) - min(x_coords)
    
    def _calculate_ball_attraction(self, positions, ball_pos):
        """Calculate how attracted players are to the ball"""
        if not positions or not ball_pos:
            return 0
            
        ball_field_pos = self.field_analyzer.pixel_to_field_coords(ball_pos)
        if ball_field_pos is None:
            return 0
            
        distances = [
            np.linalg.norm(np.array(pos) - np.array(ball_field_pos)) 
            for pos in positions
        ]
        return np.mean(distances)
    
    def _generate_insights(self, analysis):
        """Generate tactical insights based on current analysis"""
        insights = []
        
        # Formation insights
        formations = analysis.get('formations')
        if formations:
            formation_analysis = self.formation_analyzer.get_formation_strength(formations)
            for team, data in formation_analysis.items():
                insights.append(f"{team}: {data['formation']} formation")
                insights.extend([f"  + {s}" for s in data['strengths']])
                insights.extend([f"  - {w}" for w in data['weaknesses']])
        
        # Positioning insights
        positioning = analysis.get('positioning')
        if positioning:
            compactness = positioning['compactness']
            if compactness < 15:
                insights.append("Team playing very compact")
            elif compactness > 25:
                insights.append("Team spread out - vulnerable to quick attacks")
                
            width = positioning['width']
            if width > 40:
                insights.append("Good width in attack")
            elif width < 20:
                insights.append("Narrow formation - limited attacking options")
        
        # Event-based insights
        events = analysis.get('events', [])
        for event in events:
            if event['type'] == 'pressing':
                insights.append(f"High pressing detected (intensity: {event['intensity']})")
            elif event['type'] == 'possession_change':
                insights.append(f"Possession changed to {event['team']}")
            elif event['type'] == 'potential_offside':
                insights.append("Potential offside situation")
        
        return insights
    
    def get_match_summary(self):
        """Generate overall match tactical summary"""
        if not self.analysis_history:
            return {}
            
        event_summary = self.event_detector.get_event_summary()
        
        # Calculate average positioning metrics
        positioning_data = [
            a['positioning'] for a in self.analysis_history 
            if a['positioning'] is not None
        ]
        
        avg_positioning = {}
        if positioning_data:
            avg_positioning = {
                'avg_compactness': np.mean([p['compactness'] for p in positioning_data]),
                'avg_width': np.mean([p['width'] for p in positioning_data]),
                'avg_depth': np.mean([p['depth'] for p in positioning_data])
            }
        
        # Most common formations
        formations_seen = []
        for analysis in self.analysis_history:
            if analysis['formations']:
                for team, formation in analysis['formations'].items():
                    if formation != 'unknown':
                        formations_seen.append(f"{team}: {formation}")
        
        formation_frequency = {}
        for formation in formations_seen:
            formation_frequency[formation] = formation_frequency.get(formation, 0) + 1
        
        return {
            'total_frames_analyzed': len(self.analysis_history),
            'events_detected': event_summary,
            'average_positioning': avg_positioning,
            'formation_frequency': formation_frequency,
            'tactical_phases': self._analyze_tactical_phases()
        }
    
    def _analyze_tactical_phases(self):
        """Analyze distribution of tactical phases"""
        phase_counts = {'attacking': 0, 'defending': 0, 'transitional': 0}
        
        for analysis in self.analysis_history:
            events = analysis.get('events', [])
            for event in events:
                if event.get('type') == 'phase_transition':
                    phase = event.get('phase', 'unknown')
                    if 'attacking' in phase:
                        phase_counts['attacking'] += 1
                    elif 'defensive' in phase:
                        phase_counts['defending'] += 1
                    else:
                        phase_counts['transitional'] += 1
        
        total = sum(phase_counts.values())
        if total > 0:
            return {phase: count/total for phase, count in phase_counts.items()}
        return phase_counts
