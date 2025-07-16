import numpy as np
from typing import List, Dict, Tuple, Optional
from collections import deque, defaultdict

class PassAnalyzer:
    def __init__(self):
        self.passes = []
        self.pass_networks = defaultdict(lambda: defaultdict(int))
        self.successful_passes = defaultdict(int)
        self.failed_passes = defaultdict(int)
        self.pass_directions = defaultdict(list)
        
    def detect_pass(self, ball_positions, player_positions, timestamps, team_assignments):
        """Detect passes from ball movement and player proximity"""
        if len(ball_positions) < 3:
            return None
            
        # Analyze ball movement pattern
        ball_velocity = self._calculate_velocity(ball_positions[-3:], timestamps[-3:])
        
        if ball_velocity > 5:  # Minimum velocity for a pass
            # Find closest players before and after movement
            origin_player = self._find_closest_player(ball_positions[-3], player_positions, team_assignments)
            target_player = self._find_closest_player(ball_positions[-1], player_positions, team_assignments)
            
            if origin_player and target_player and origin_player['team'] == target_player['team']:
                pass_data = {
                    'from': origin_player,
                    'to': target_player,
                    'team': origin_player['team'],
                    'timestamp': timestamps[-1],
                    'distance': np.linalg.norm(np.array(ball_positions[-1]) - np.array(ball_positions[-3])),
                    'success': self._evaluate_pass_success(ball_positions, target_player),
                    'type': self._classify_pass_type(ball_positions, origin_player, target_player)
                }
                
                self.passes.append(pass_data)
                self._update_pass_network(pass_data)
                return pass_data
        
        return None
    
    def _calculate_velocity(self, positions, timestamps):
        """Calculate ball velocity"""
        if len(positions) < 2:
            return 0
            
        distance = np.linalg.norm(np.array(positions[-1]) - np.array(positions[-2]))
        time_diff = timestamps[-1] - timestamps[-2]
        return distance / max(time_diff, 0.1)
    
    def _find_closest_player(self, ball_pos, player_positions, team_assignments):
        """Find the closest player to ball position"""
        if not player_positions:
            return None
            
        distances = [np.linalg.norm(np.array(pos) - np.array(ball_pos)) for pos in player_positions]
        closest_idx = np.argmin(distances)
        
        if distances[closest_idx] < 10:  # Within reasonable distance
            return {
                'id': closest_idx,
                'position': player_positions[closest_idx],
                'team': team_assignments[closest_idx] if closest_idx < len(team_assignments) else 'unknown'
            }
        return None
    
    def _evaluate_pass_success(self, ball_positions, target_player):
        """Evaluate if pass was successful"""
        final_distance = np.linalg.norm(
            np.array(ball_positions[-1]) - np.array(target_player['position'])
        )
        return final_distance < 5  # Within 5 units = successful
    
    def _classify_pass_type(self, ball_positions, origin, target):
        """Classify pass type based on movement pattern"""
        start_pos = np.array(ball_positions[0])
        end_pos = np.array(ball_positions[-1])
        distance = np.linalg.norm(end_pos - start_pos)
        
        if distance < 10:
            return 'short'
        elif distance < 25:
            return 'medium'
        else:
            return 'long'
    
    def _update_pass_network(self, pass_data):
        """Update pass network statistics"""
        from_id = pass_data['from']['id']
        to_id = pass_data['to']['id']
        team = pass_data['team']
        
        self.pass_networks[team][(from_id, to_id)] += 1
        
        if pass_data['success']:
            self.successful_passes[team] += 1
        else:
            self.failed_passes[team] += 1
    
    def get_pass_accuracy(self, team):
        """Calculate pass accuracy for a team"""
        total = self.successful_passes[team] + self.failed_passes[team]
        if total == 0:
            return 0
        return self.successful_passes[team] / total
    
    def get_key_passers(self, team, top_n=5):
        """Get players who make the most passes"""
        team_passes = defaultdict(int)
        
        for pass_data in self.passes:
            if pass_data['team'] == team:
                team_passes[pass_data['from']['id']] += 1
        
        return sorted(team_passes.items(), key=lambda x: x[1], reverse=True)[:top_n]
    
    def get_pass_distribution(self, team):
        """Get pass distribution analysis"""
        pass_types = defaultdict(int)
        
        for pass_data in self.passes:
            if pass_data['team'] == team:
                pass_types[pass_data['type']] += 1
        
        return dict(pass_types)
