import numpy as np
from collections import defaultdict

class TacticalEventDetector:
    def __init__(self):
        self.event_history = []
        self.possession_team = None
        self.last_ball_position = None
        self.phase_transitions = []
        
    def detect_events(self, frame_data):
        """Detect tactical events in current frame"""
        events = []
        
        ball_pos = frame_data.get('ball_position')
        player_positions = frame_data.get('player_positions', [])
        
        if not ball_pos or not player_positions:
            return events
            
        # Detect possession changes
        possession_event = self._detect_possession_change(ball_pos, player_positions)
        if possession_event:
            events.append(possession_event)
            
        # Detect phase transitions
        phase_event = self._detect_phase_transition(ball_pos, player_positions)
        if phase_event:
            events.append(phase_event)
            
        # Detect tactical actions
        tactical_events = self._detect_tactical_actions(ball_pos, player_positions)
        events.extend(tactical_events)
        
        self.event_history.extend(events)
        self.last_ball_position = ball_pos
        
        return events
    
    def _detect_possession_change(self, ball_pos, player_positions):
        """Detect when possession changes between teams"""
        closest_player = self._find_closest_player(ball_pos, player_positions)
        if not closest_player:
            return None
            
        current_team = self._determine_team(closest_player, player_positions)
        
        if self.possession_team != current_team:
            self.possession_team = current_team
            return {
                'type': 'possession_change',
                'team': current_team,
                'position': ball_pos,
                'timestamp': len(self.event_history)
            }
        return None
    
    def _detect_phase_transition(self, ball_pos, player_positions):
        """Detect transitions between attacking/defending/transitional phases"""
        if not self.last_ball_position:
            return None
            
        ball_movement = np.linalg.norm(np.array(ball_pos) - np.array(self.last_ball_position))
        
        if ball_movement > 20:  # Significant ball movement
            phase = self._determine_phase(ball_pos, player_positions)
            return {
                'type': 'phase_transition',
                'phase': phase,
                'position': ball_pos,
                'movement': ball_movement
            }
        return None
    
    def _detect_tactical_actions(self, ball_pos, player_positions):
        """Detect specific tactical actions"""
        events = []
        
        # Detect potential pressing
        pressing = self._detect_pressing(ball_pos, player_positions)
        if pressing:
            events.append(pressing)
            
        # Detect offsides situations
        offside = self._detect_offside(ball_pos, player_positions)
        if offside:
            events.append(offside)
            
        return events
    
    def _detect_pressing(self, ball_pos, player_positions):
        """Detect coordinated pressing"""
        ball_area_players = [
            pos for pos in player_positions 
            if np.linalg.norm(np.array(pos) - np.array(ball_pos)) < 30
        ]
        
        if len(ball_area_players) >= 3:
            return {
                'type': 'pressing',
                'intensity': len(ball_area_players),
                'position': ball_pos
            }
        return None
    
    def _detect_offside(self, ball_pos, player_positions):
        """Detect potential offside situations"""
        # Simplified offside detection
        x_coords = [pos[0] for pos in player_positions]
        if not x_coords:
            return None
            
        attacking_players = [pos for pos in player_positions if pos[0] > ball_pos[0]]
        
        if attacking_players:
            furthest_attacker = max(attacking_players, key=lambda p: p[0])
            defenders = [pos for pos in player_positions if pos[0] < ball_pos[0]]
            
            if defenders:
                last_defender = max(defenders, key=lambda p: p[0])
                if furthest_attacker[0] > last_defender[0]:
                    return {
                        'type': 'potential_offside',
                        'player_position': furthest_attacker,
                        'offside_line': last_defender[0]
                    }
        return None
    
    def _find_closest_player(self, ball_pos, player_positions):
        """Find player closest to ball"""
        if not player_positions:
            return None
            
        distances = [
            np.linalg.norm(np.array(pos) - np.array(ball_pos)) 
            for pos in player_positions
        ]
        closest_idx = np.argmin(distances)
        return player_positions[closest_idx]
    
    def _determine_team(self, player_pos, all_positions):
        """Determine which team a player belongs to based on clustering"""
        x_coords = [pos[0] for pos in all_positions]
        player_x = player_pos[0]
        
        left_players = [x for x in x_coords if x < np.median(x_coords)]
        right_players = [x for x in x_coords if x >= np.median(x_coords)]
        
        if abs(player_x - np.mean(left_players)) < abs(player_x - np.mean(right_players)):
            return 'team_left'
        return 'team_right'
    
    def _determine_phase(self, ball_pos, player_positions):
        """Determine current phase of play"""
        if not player_positions:
            return 'unknown'
            
        ball_third = self._get_field_third(ball_pos[0])
        
        if ball_third == 'defensive':
            return 'defensive_phase'
        elif ball_third == 'attacking':
            return 'attacking_phase'
        else:
            return 'transitional_phase'
    
    def _get_field_third(self, x_coord):
        """Determine which third of field the coordinate is in"""
        if x_coord < 35:
            return 'defensive'
        elif x_coord > 70:
            return 'attacking'
        return 'middle'
    
    def get_event_summary(self, last_n_events=10):
        """Get summary of recent tactical events"""
        recent_events = self.event_history[-last_n_events:]
        
        summary = defaultdict(int)
        for event in recent_events:
            summary[event['type']] += 1
            
        return dict(summary)
