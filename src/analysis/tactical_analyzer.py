import numpy as np
import time
from typing import Dict, List, Any, Optional

# Import advanced analysis modules
try:
    from .heatmap_analyzer import HeatmapAnalyzer
    from .pass_analyzer import PassAnalyzer
    from .attack_analyzer import AttackAnalyzer
    from .defense_analyzer import DefenseAnalyzer
    from .tactical_insights_engine import TacticalInsightsEngine
except ImportError:
    # Fallback if modules not available
    HeatmapAnalyzer = None
    PassAnalyzer = None
    AttackAnalyzer = None
    DefenseAnalyzer = None
    TacticalInsightsEngine = None

class TacticalAnalyzer:
    def __init__(self, field_analyzer, formation_analyzer, event_detector):
        self.field_analyzer = field_analyzer
        self.formation_analyzer = formation_analyzer
        self.event_detector = event_detector
        self.analysis_history = []
        
        # Initialize advanced analyzers if available
        self.heatmap_analyzer = HeatmapAnalyzer() if HeatmapAnalyzer else None
        self.pass_analyzer = PassAnalyzer() if PassAnalyzer else None
        self.attack_analyzer = AttackAnalyzer() if AttackAnalyzer else None
        self.defense_analyzer = DefenseAnalyzer() if DefenseAnalyzer else None
        self.insights_engine = TacticalInsightsEngine() if TacticalInsightsEngine else None
        
        self.advanced_features_enabled = all([
            self.heatmap_analyzer,
            self.pass_analyzer,
            self.attack_analyzer,
            self.defense_analyzer,
            self.insights_engine
        ])
        
        # Timing control for advanced analysis
        self.last_advanced_analysis = 0
        self.advanced_data_cache = {}
        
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
        
        # Core tactical analysis
        if len(player_positions) >= 8:
            formations = self.formation_analyzer.detect_formation(
                player_positions, self.field_analyzer
            )
            analysis['formations'] = formations
            
        frame_data = {
            'player_positions': player_positions,
            'ball_position': ball_position
        }
        events = self.event_detector.detect_events(frame_data)
        analysis['events'] = events
        
        positioning = self._analyze_positioning(player_positions, ball_position)
        analysis['positioning'] = positioning
        
        insights = self._generate_insights(analysis)
        analysis['tactical_insights'] = insights
        
        # Advanced analysis (every 5 seconds for performance)
        current_time = time.time()
        if (self.advanced_features_enabled and 
            current_time - self.last_advanced_analysis > 5.0):
            
            advanced_analysis = self._run_advanced_analysis(
                frame, player_positions, ball_position, timestamp
            )
            analysis['advanced_analysis'] = advanced_analysis
            self.last_advanced_analysis = current_time
            self.advanced_data_cache = advanced_analysis
        elif 'advanced_analysis' in self.advanced_data_cache:
            # Use cached data for performance
            analysis['advanced_analysis'] = self.advanced_data_cache
        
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
        
        formations = analysis.get('formations')
        if formations:
            formation_analysis = self.formation_analyzer.get_formation_strength(formations)
            for team, data in formation_analysis.items():
                insights.append(f"{team}: {data['formation']} formation")
                insights.extend([f"  + {s}" for s in data['strengths']])
                insights.extend([f"  - {w}" for w in data['weaknesses']])
        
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
    
    def _run_advanced_analysis(self, frame, player_positions, ball_position, timestamp):
        """Run comprehensive advanced tactical analysis"""
        advanced_data = {}
        
        try:
            # Convert positions to proper format for advanced analyzers
            team_positions = self._classify_player_teams(player_positions)
            
            # Heatmap Analysis
            if self.heatmap_analyzer:
                heatmap_data = self.heatmap_analyzer.analyze_positions(
                    team_positions, self.field_analyzer
                )
                advanced_data['heatmaps'] = heatmap_data
            
            # Pass Network Analysis
            if self.pass_analyzer and len(self.analysis_history) > 10:
                recent_history = self.analysis_history[-10:]
                pass_data = self.pass_analyzer.analyze_pass_sequences(
                    recent_history, team_positions
                )
                advanced_data['pass_networks'] = pass_data
            
            # Attack Analysis
            if self.attack_analyzer:
                attack_data = self.attack_analyzer.analyze_attack_patterns(
                    team_positions, ball_position, self.field_analyzer
                )
                advanced_data['attack_analysis'] = attack_data
            
            # Defense Analysis
            if self.defense_analyzer:
                defense_data = self.defense_analyzer.analyze_defensive_structure(
                    team_positions, ball_position, self.field_analyzer
                )
                advanced_data['defense_analysis'] = defense_data
            
            # Tactical Insights
            if self.insights_engine and len(self.analysis_history) > 5:
                insights_data = self.insights_engine.generate_insights(
                    self.analysis_history[-5:], team_positions, advanced_data
                )
                advanced_data['tactical_insights'] = insights_data
            
            # Performance Metrics
            performance_metrics = self._calculate_performance_metrics(
                team_positions, advanced_data
            )
            advanced_data['performance_metrics'] = performance_metrics
            
            # Live Insights for streaming
            live_insights = self._generate_live_insights(advanced_data, timestamp)
            advanced_data['live_insights'] = live_insights
            
        except Exception as e:
            # Graceful fallback if advanced analysis fails
            advanced_data['error'] = f"Advanced analysis error: {str(e)}"
        
        return advanced_data
    
    def _classify_player_teams(self, player_positions):
        """Classify players into teams based on positioning and recent history"""
        if not player_positions:
            return {'team1': [], 'team2': []}
        
        # Simple team classification based on field position
        # This is a placeholder - in real scenarios you'd use jersey detection
        team1_positions = []
        team2_positions = []
        
        # Convert to field coordinates
        field_positions = []
        for i, pos in enumerate(player_positions):
            field_pos = self.field_analyzer.pixel_to_field_coords(pos)
            if field_pos:
                field_positions.append((i, field_pos))
        
        if len(field_positions) < 2:
            return {'team1': [], 'team2': []}
        
        # Simple clustering based on x-coordinate (attacking direction)
        x_coords = [fp[1][0] for fp in field_positions]
        mid_x = np.mean(x_coords)
        
        for i, (original_idx, field_pos) in enumerate(field_positions):
            player_data = {
                'id': original_idx,
                'position': field_pos,
                'timestamp': len(self.analysis_history)
            }
            
            if field_pos[0] < mid_x:
                team1_positions.append(player_data)
            else:
                team2_positions.append(player_data)
        
        return {'team1': team1_positions, 'team2': team2_positions}
    
    def _calculate_performance_metrics(self, team_positions, advanced_data):
        """Calculate overall performance metrics for each team"""
        metrics = {}
        
        for team, positions in team_positions.items():
            if not positions:
                continue
                
            team_metrics = {
                'possession_quality': 0.5,  # Placeholder
                'territorial_control': self._calculate_territorial_control(positions),
                'tactical_discipline': self._calculate_tactical_discipline(positions),
                'attacking_threat': 0.0,
                'defensive_solidity': 0.0
            }
            
            # Integrate advanced analysis data
            if 'attack_analysis' in advanced_data and team in advanced_data['attack_analysis']:
                attack_data = advanced_data['attack_analysis'][team]
                team_metrics['attacking_threat'] = attack_data.get('threat_level', 0)
            
            if 'defense_analysis' in advanced_data and team in advanced_data['defense_analysis']:
                defense_data = advanced_data['defense_analysis'][team]
                team_metrics['defensive_solidity'] = defense_data.get('defensive_strength', 0)
            
            # Calculate overall performance
            team_metrics['overall_performance'] = np.mean([
                team_metrics['territorial_control'],
                team_metrics['tactical_discipline'],
                team_metrics['attacking_threat'],
                team_metrics['defensive_solidity']
            ])
            
            metrics[team] = team_metrics
        
        return metrics
    
    def _calculate_territorial_control(self, positions):
        """Calculate how much of the field the team controls"""
        if not positions:
            return 0.0
        
        # Calculate area covered by the team
        x_coords = [p['position'][0] for p in positions]
        y_coords = [p['position'][1] for p in positions]
        
        if len(x_coords) < 3:
            return 0.0
        
        # Simple area calculation
        x_range = max(x_coords) - min(x_coords)
        y_range = max(y_coords) - min(y_coords)
        area_coverage = (x_range * y_range) / (100 * 50)  # Normalize by field size
        
        return min(area_coverage, 1.0)
    
    def _calculate_tactical_discipline(self, positions):
        """Calculate how well the team maintains tactical structure"""
        if len(positions) < 3:
            return 0.0
        
        # Calculate spacing consistency
        distances = []
        for i, pos1 in enumerate(positions):
            for j, pos2 in enumerate(positions[i+1:], i+1):
                dist = np.linalg.norm(
                    np.array(pos1['position']) - np.array(pos2['position'])
                )
                distances.append(dist)
        
        if not distances:
            return 0.0
        
        # Lower variance indicates better tactical discipline
        distance_variance = np.var(distances)
        discipline_score = max(0, 1 - distance_variance / 100)
        
        return discipline_score
    
    def _generate_live_insights(self, advanced_data, timestamp):
        """Generate real-time insights for live analysis"""
        insights = []
        
        # Generate insights based on recent analysis
        if 'tactical_insights' in advanced_data:
            tactical_data = advanced_data['tactical_insights']
            
            # Add timestamp to insights
            for insight in tactical_data.get('live_recommendations', []):
                insights.append({
                    'timestamp': timestamp,
                    'type': 'recommendation',
                    'content': insight,
                    'priority': 'medium'
                })
        
        # Add performance-based insights
        if 'performance_metrics' in advanced_data:
            for team, metrics in advanced_data['performance_metrics'].items():
                if metrics['attacking_threat'] > 0.7:
                    insights.append({
                        'timestamp': timestamp,
                        'type': 'threat_alert',
                        'content': f"{team} showing high attacking threat",
                        'priority': 'high'
                    })
                
                if metrics['defensive_solidity'] < 0.3:
                    insights.append({
                        'timestamp': timestamp,
                        'type': 'defensive_warning',
                        'content': f"{team} defensive structure weakening",
                        'priority': 'medium'
                    })
        
        return insights
