import numpy as np
from typing import List, Dict, Tuple, Optional
from collections import defaultdict, deque

class DefenseAnalyzer:
    def __init__(self):
        self.defensive_actions = []
        self.defensive_lines = deque(maxlen=50)  # Track defensive line positions
        self.pressure_events = []
        self.tackles = []
        self.interceptions = []
        
    def analyze_defense(self, ball_position, player_positions, team_assignments, possession_team, field_analyzer):
        """Analyze defensive structure and actions"""
        defending_team = 'team2' if possession_team == 'team1' else 'team1'
        
        defense_data = {
            'defending_team': defending_team,
            'defensive_line': self._calculate_defensive_line(player_positions, team_assignments, defending_team),
            'compactness': self._calculate_defensive_compactness(player_positions, team_assignments, defending_team),
            'pressure_intensity': self._calculate_pressure_intensity(ball_position, player_positions, team_assignments, defending_team),
            'offside_trap': self._detect_offside_trap(),
            'defensive_shape': self._analyze_defensive_shape(player_positions, team_assignments, defending_team),
            'pressing_trigger': self._detect_pressing_trigger(ball_position, player_positions, team_assignments, defending_team)
        }
        
        # Detect defensive actions
        self._detect_defensive_actions(ball_position, player_positions, team_assignments, defending_team, defense_data)
        
        return defense_data
    
    def _calculate_defensive_line(self, player_positions, team_assignments, defending_team):
        """Calculate the defensive line position"""
        defenders = [
            pos for i, pos in enumerate(player_positions)
            if i < len(team_assignments) and team_assignments[i] == defending_team
        ]
        
        if not defenders:
            return None
            
        # Find the line of last defenders
        if defending_team == 'team1':
            # Defending left side, line is leftmost defenders
            x_coords = [pos[0] for pos in defenders]
            defensive_line_x = min(x_coords)
        else:
            # Defending right side, line is rightmost defenders
            x_coords = [pos[0] for pos in defenders]
            defensive_line_x = max(x_coords)
            
        # Find defenders close to this line
        line_defenders = [
            pos for pos in defenders
            if abs(pos[0] - defensive_line_x) < 8  # Within 8 units of the line
        ]
        
        if line_defenders:
            avg_y = np.mean([pos[1] for pos in line_defenders])
            line_data = {
                'position': defensive_line_x,
                'width': max([pos[1] for pos in line_defenders]) - min([pos[1] for pos in line_defenders]),
                'center_y': avg_y,
                'player_count': len(line_defenders)
            }
            self.defensive_lines.append(line_data)
            return line_data
            
        return None
    
    def _calculate_defensive_compactness(self, player_positions, team_assignments, defending_team):
        """Calculate how compact the defending team is"""
        defenders = [
            pos for i, pos in enumerate(player_positions)
            if i < len(team_assignments) and team_assignments[i] == defending_team
        ]
        
        if len(defenders) < 2:
            return 0
            
        # Calculate spread
        x_coords = [pos[0] for pos in defenders]
        y_coords = [pos[1] for pos in defenders]
        
        x_spread = max(x_coords) - min(x_coords)
        y_spread = max(y_coords) - min(y_coords)
        
        # Compactness score (lower = more compact)
        return x_spread + y_spread
    
    def _calculate_pressure_intensity(self, ball_position, player_positions, team_assignments, defending_team):
        """Calculate pressure intensity around the ball"""
        pressure_radius = 15  # Units around ball
        
        pressuring_players = [
            pos for i, pos in enumerate(player_positions)
            if (i < len(team_assignments) and 
                team_assignments[i] == defending_team and
                np.linalg.norm(np.array(pos) - np.array(ball_position)) < pressure_radius)
        ]
        
        # Calculate pressure intensity
        intensity = len(pressuring_players)
        
        # Bonus for close proximity
        for pos in pressuring_players:
            distance = np.linalg.norm(np.array(pos) - np.array(ball_position))
            if distance < 5:
                intensity += 0.5
                
        return min(intensity, 5.0)  # Cap at 5.0
    
    def _detect_offside_trap(self):
        """Detect if defense is using offside trap"""
        if len(self.defensive_lines) < 3:
            return False
            
        recent_lines = list(self.defensive_lines)[-3:]
        
        # Check if defensive line is moving forward consistently
        positions = [line['position'] for line in recent_lines]
        
        # For team defending left side, moving right = offside trap
        # For team defending right side, moving left = offside trap
        movements = [positions[i+1] - positions[i] for i in range(len(positions)-1)]
        
        # Consistent forward movement indicates offside trap
        return all(abs(move) > 2 for move in movements) and len(set(np.sign(movements))) == 1
    
    def _analyze_defensive_shape(self, player_positions, team_assignments, defending_team):
        """Analyze the shape of the defense"""
        defenders = [
            pos for i, pos in enumerate(player_positions)
            if i < len(team_assignments) and team_assignments[i] == defending_team
        ]
        
        if len(defenders) < 4:
            return 'insufficient_data'
            
        # Analyze defensive structure
        x_coords = [pos[0] for pos in defenders]
        y_coords = [pos[1] for pos in defenders]
        
        x_std = np.std(x_coords)
        y_std = np.std(y_coords)
        
        if x_std < 8 and y_std > 15:
            return 'flat_line'
        elif x_std > 12 and y_std < 10:
            return 'deep_block'
        elif x_std > 10 and y_std > 12:
            return 'zonal_coverage'
        else:
            return 'compact_block'
    
    def _detect_pressing_trigger(self, ball_position, player_positions, team_assignments, defending_team):
        """Detect what triggers defensive pressing"""
        pressure_intensity = self._calculate_pressure_intensity(ball_position, player_positions, team_assignments, defending_team)
        
        if pressure_intensity >= 2.5:
            # Analyze trigger conditions
            ball_x = ball_position[0]
            
            if defending_team == 'team1' and ball_x < 35:
                return 'defensive_third_entry'
            elif defending_team == 'team2' and ball_x > 70:
                return 'defensive_third_entry'
            elif pressure_intensity >= 3.5:
                return 'high_press'
            else:
                return 'midfield_press'
                
        return None
    
    def _detect_defensive_actions(self, ball_position, player_positions, team_assignments, defending_team, defense_data):
        """Detect specific defensive actions"""
        # Detect tackles (ball possession change + close defender)
        if defense_data['pressure_intensity'] > 2:
            closest_defender = self._find_closest_defender(ball_position, player_positions, team_assignments, defending_team)
            if closest_defender and closest_defender['distance'] < 3:
                tackle_event = {
                    'type': 'tackle_attempt',
                    'player_id': closest_defender['id'],
                    'position': ball_position,
                    'timestamp': len(self.defensive_actions)
                }
                self.tackles.append(tackle_event)
        
        # Detect interceptions (ball movement towards defender)
        # This would require ball movement history - simplified for now
        if defense_data['pressure_intensity'] > 1.5:
            interception_event = {
                'type': 'interception_opportunity',
                'pressure_level': defense_data['pressure_intensity'],
                'position': ball_position,
                'timestamp': len(self.defensive_actions)
            }
            self.interceptions.append(interception_event)
    
    def _find_closest_defender(self, ball_position, player_positions, team_assignments, defending_team):
        """Find the closest defender to the ball"""
        defenders = [
            {'id': i, 'pos': pos, 'distance': np.linalg.norm(np.array(pos) - np.array(ball_position))}
            for i, pos in enumerate(player_positions)
            if i < len(team_assignments) and team_assignments[i] == defending_team
        ]
        
        if not defenders:
            return None
            
        return min(defenders, key=lambda d: d['distance'])
    
    def get_defensive_statistics(self, team):
        """Get comprehensive defensive statistics"""
        team_actions = [a for a in self.defensive_actions if a.get('defending_team') == team]
        team_tackles = [t for t in self.tackles if t.get('team') == team]
        team_interceptions = [i for i in self.interceptions if i.get('team') == team]
        
        recent_lines = [line for line in self.defensive_lines if line]
        
        stats = {
            'total_defensive_actions': len(team_actions),
            'tackle_attempts': len(team_tackles),
            'interception_opportunities': len(team_interceptions),
            'avg_defensive_line_position': np.mean([line['position'] for line in recent_lines]) if recent_lines else 0,
            'avg_defensive_width': np.mean([line['width'] for line in recent_lines]) if recent_lines else 0,
            'offside_trap_usage': sum(1 for action in team_actions if action.get('offside_trap')) / max(len(team_actions), 1),
            'pressing_frequency': sum(1 for action in team_actions if action.get('pressure_intensity', 0) > 2) / max(len(team_actions), 1)
        }
        
        return stats
    
    def get_pressure_map(self, team):
        """Get pressure intensity map for visualization"""
        team_actions = [a for a in self.defensive_actions if a.get('defending_team') == team]
        
        pressure_zones = defaultdict(list)
        
        for action in team_actions:
            if 'ball_position' in action:
                zone_x = int(action['ball_position'][0] // 10)
                zone_y = int(action['ball_position'][1] // 10)
                pressure_zones[(zone_x, zone_y)].append(action.get('pressure_intensity', 0))
        
        # Average pressure per zone
        avg_pressure_zones = {
            zone: np.mean(pressures) 
            for zone, pressures in pressure_zones.items()
        }
        
        return avg_pressure_zones
