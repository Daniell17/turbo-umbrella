import numpy as np
from typing import List, Dict, Tuple, Optional
from collections import defaultdict

class AttackAnalyzer:
    def __init__(self):
        self.attacks = []
        self.attack_patterns = defaultdict(int)
        self.scoring_chances = []
        self.current_attack = None
        
    def analyze_attack(self, ball_position, player_positions, team_assignments, possession_team, field_analyzer):
        """Analyze attacking patterns and movements"""
        if not possession_team or not ball_position:
            return None
            
        # Convert to field coordinates
        field_ball_pos = field_analyzer.pixel_to_field_coords(ball_position)
        if not field_ball_pos:
            return None
            
        attack_data = {
            'team': possession_team,
            'ball_position': field_ball_pos,
            'attacking_third': self._is_in_attacking_third(field_ball_pos, possession_team),
            'players_forward': self._count_players_forward(player_positions, ball_position, team_assignments, possession_team),
            'width': self._calculate_attack_width(player_positions, team_assignments, possession_team),
            'tempo': self._calculate_attack_tempo(),
            'danger_level': 0
        }
        
        # Calculate danger level
        attack_data['danger_level'] = self._calculate_danger_level(attack_data)
        
        # Detect attack patterns
        pattern = self._detect_attack_pattern(attack_data)
        if pattern:
            attack_data['pattern'] = pattern
            self.attack_patterns[pattern] += 1
            
        # Check for scoring chance
        if self._is_scoring_chance(attack_data):
            scoring_chance = {
                'timestamp': len(self.attacks),
                'team': possession_team,
                'type': self._classify_chance_type(attack_data),
                'danger_level': attack_data['danger_level']
            }
            self.scoring_chances.append(scoring_chance)
            attack_data['scoring_chance'] = scoring_chance
            
        self.attacks.append(attack_data)
        return attack_data
    
    def _is_in_attacking_third(self, ball_pos, team):
        """Check if ball is in attacking third"""
        if team == 'team1':
            return ball_pos[0] > 70  # Attacking right side
        else:
            return ball_pos[0] < 35  # Attacking left side
    
    def _count_players_forward(self, player_positions, ball_position, team_assignments, possession_team):
        """Count players ahead of the ball"""
        ball_x = ball_position[0]
        forward_players = 0
        
        for i, pos in enumerate(player_positions):
            if i < len(team_assignments) and team_assignments[i] == possession_team:
                if possession_team == 'team1' and pos[0] > ball_x:
                    forward_players += 1
                elif possession_team == 'team2' and pos[0] < ball_x:
                    forward_players += 1
                    
        return forward_players
    
    def _calculate_attack_width(self, player_positions, team_assignments, possession_team):
        """Calculate width of attacking formation"""
        attacking_players = [
            pos for i, pos in enumerate(player_positions)
            if i < len(team_assignments) and team_assignments[i] == possession_team
        ]
        
        if len(attacking_players) < 2:
            return 0
            
        y_coords = [pos[1] for pos in attacking_players]
        return max(y_coords) - min(y_coords)
    
    def _calculate_attack_tempo(self):
        """Calculate tempo based on recent attacks"""
        if len(self.attacks) < 3:
            return 'medium'
            
        recent_attacks = self.attacks[-3:]
        avg_time_between = sum(1 for _ in recent_attacks) / len(recent_attacks)
        
        if avg_time_between > 2:
            return 'slow'
        elif avg_time_between < 1:
            return 'fast'
        else:
            return 'medium'
    
    def _calculate_danger_level(self, attack_data):
        """Calculate danger level of current attack (0-10 scale)"""
        danger = 0
        
        # Attacking third bonus
        if attack_data['attacking_third']:
            danger += 3
            
        # Players forward bonus
        danger += min(attack_data['players_forward'], 3)
        
        # Width bonus
        if attack_data['width'] > 30:
            danger += 2
        elif attack_data['width'] > 20:
            danger += 1
            
        # Tempo bonus
        if attack_data['tempo'] == 'fast':
            danger += 2
        elif attack_data['tempo'] == 'medium':
            danger += 1
            
        return min(danger, 10)
    
    def _detect_attack_pattern(self, attack_data):
        """Detect specific attack patterns"""
        if attack_data['attacking_third'] and attack_data['width'] > 35:
            return 'wide_attack'
        elif attack_data['players_forward'] >= 4:
            return 'overload_attack'
        elif attack_data['tempo'] == 'fast' and attack_data['danger_level'] > 6:
            return 'counter_attack'
        elif attack_data['width'] < 20 and attack_data['attacking_third']:
            return 'central_penetration'
        else:
            return 'buildup_play'
    
    def _is_scoring_chance(self, attack_data):
        """Determine if this constitutes a scoring chance"""
        return (attack_data['attacking_third'] and 
                attack_data['danger_level'] >= 6 and
                attack_data['players_forward'] >= 2)
    
    def _classify_chance_type(self, attack_data):
        """Classify the type of scoring chance"""
        if attack_data['pattern'] == 'counter_attack':
            return 'counter'
        elif attack_data['width'] > 30:
            return 'cross'
        elif attack_data['pattern'] == 'central_penetration':
            return 'through_ball'
        else:
            return 'buildup'
    
    def get_attack_statistics(self, team):
        """Get comprehensive attack statistics for a team"""
        team_attacks = [a for a in self.attacks if a['team'] == team]
        team_chances = [c for c in self.scoring_chances if c['team'] == team]
        
        if not team_attacks:
            return {}
            
        return {
            'total_attacks': len(team_attacks),
            'scoring_chances': len(team_chances),
            'chance_conversion_rate': len(team_chances) / len(team_attacks) if team_attacks else 0,
            'avg_danger_level': np.mean([a['danger_level'] for a in team_attacks]),
            'attacking_third_percentage': sum(1 for a in team_attacks if a['attacking_third']) / len(team_attacks),
            'avg_players_forward': np.mean([a['players_forward'] for a in team_attacks]),
            'avg_attack_width': np.mean([a['width'] for a in team_attacks]),
            'most_common_pattern': max(self.attack_patterns.items(), key=lambda x: x[1])[0] if self.attack_patterns else 'none'
        }
    
    def get_recent_chances(self, limit=5):
        """Get most recent scoring chances"""
        return self.scoring_chances[-limit:] if len(self.scoring_chances) >= limit else self.scoring_chances
