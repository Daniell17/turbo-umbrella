import numpy as np
from collections import defaultdict

class FormationAnalyzer:
    def __init__(self):
        self.known_formations = {
            '4-4-2': [(10, 20, 30, 40), (15, 25, 35, 45), (25, 35)],
            '4-3-3': [(10, 20, 30, 40), (20, 30, 40), (15, 30, 45)],
            '3-5-2': [(15, 30, 45), (10, 20, 30, 40, 50), (25, 35)],
            '4-2-3-1': [(10, 20, 30, 40), (22, 38), (15, 30, 45), (30,)],
            '5-3-2': [(8, 16, 24, 32, 40), (20, 30, 40), (25, 35)]
        }
        
    def detect_formation(self, player_positions, field_analyzer):
        """Detect team formation based on player positions"""
        if len(player_positions) < 8:
            return None
            
        # Convert to field coordinates
        field_positions = []
        for pos in player_positions:
            field_pos = field_analyzer.pixel_to_field_coords(pos)
            if field_pos is not None:
                field_positions.append(field_pos)
        
        if len(field_positions) < 8:
            return None
            
        # Separate teams by field half
        team1, team2 = self._separate_teams(field_positions)
        
        formation1 = self._analyze_team_formation(team1)
        formation2 = self._analyze_team_formation(team2)
        
        return {
            'team1': formation1,
            'team2': formation2
        }
    
    def _separate_teams(self, positions):
        """Separate players into two teams based on field position"""
        x_coords = [pos[0] for pos in positions]
        median_x = np.median(x_coords)
        
        team1 = [pos for pos in positions if pos[0] < median_x]
        team2 = [pos for pos in positions if pos[0] >= median_x]
        
        return team1, team2
    
    def _analyze_team_formation(self, team_positions):
        """Analyze formation for a single team"""
        if len(team_positions) < 6:
            return 'unknown'
            
        # Group players by x-coordinate (lines)
        x_coords = [pos[0] for pos in team_positions]
        sorted_positions = sorted(team_positions, key=lambda p: p[0])
        
        # Cluster into lines
        lines = self._group_into_lines(sorted_positions)
        line_counts = [len(line) for line in lines]
        
        # Match against known formations
        return self._match_formation(line_counts)
    
    def _group_into_lines(self, positions):
        """Group players into defensive lines"""
        if not positions:
            return []
            
        lines = []
        current_line = [positions[0]]
        threshold = 8  # meters
        
        for i in range(1, len(positions)):
            if abs(positions[i][0] - positions[i-1][0]) < threshold:
                current_line.append(positions[i])
            else:
                lines.append(current_line)
                current_line = [positions[i]]
        lines.append(current_line)
        
        return lines
    
    def _match_formation(self, line_counts):
        """Match line counts to known formations"""
        line_counts = sorted(line_counts, reverse=True)
        
        formation_patterns = {
            (4, 4, 2): '4-4-2',
            (4, 3, 3): '4-3-3', 
            (5, 3, 2): '5-3-2',
            (4, 3, 2, 1): '4-3-2-1',
            (3, 5, 2): '3-5-2'
        }
        
        pattern = tuple(line_counts)
        return formation_patterns.get(pattern, f"{'-'.join(map(str, line_counts))}")
    
    def get_formation_strength(self, formation_data):
        """Analyze formation strengths and weaknesses"""
        if not formation_data:
            return {}
            
        analysis = {}
        for team, formation in formation_data.items():
            if formation == 'unknown':
                continue
                
            strengths = []
            weaknesses = []
            
            if '4-4-2' in formation:
                strengths.extend(['balanced', 'solid defense'])
                weaknesses.extend(['weak in wide midfield'])
            elif '4-3-3' in formation:
                strengths.extend(['attacking width', 'midfield control'])
                weaknesses.extend(['exposed center'])
            elif '3-5-2' in formation:
                strengths.extend(['midfield dominance', 'attacking overloads'])
                weaknesses.extend(['vulnerable to wide attacks'])
                
            analysis[team] = {
                'formation': formation,
                'strengths': strengths,
                'weaknesses': weaknesses
            }
            
        return analysis
