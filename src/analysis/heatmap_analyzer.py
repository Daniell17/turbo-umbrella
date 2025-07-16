import numpy as np
from collections import defaultdict
from typing import List, Dict, Tuple, Optional
import cv2

class HeatmapAnalyzer:
    def __init__(self, field_width=105, field_height=68):
        self.field_width = field_width
        self.field_height = field_height
        self.grid_size = 5  # 5x5 meter cells
        self.heatmap_data = defaultdict(lambda: defaultdict(int))
        self.possession_heatmaps = {'team1': defaultdict(int), 'team2': defaultdict(int)}
        
    def update_heatmap(self, player_positions, team_assignments, ball_position, possession_team):
        """Update player heatmaps with current frame data"""
        for i, pos in enumerate(player_positions):
            if i < len(team_assignments):
                team = team_assignments[i]
                grid_x = min(int(pos[0] // self.grid_size), (self.field_width // self.grid_size) - 1)
                grid_y = min(int(pos[1] // self.grid_size), (self.field_height // self.grid_size) - 1)
                
                self.heatmap_data[team][(grid_x, grid_y)] += 1
                
                # Possession-based heatmap
                if team == possession_team:
                    self.possession_heatmaps[team][(grid_x, grid_y)] += 1
    
    def get_heatmap_data(self, team=None):
        """Get heatmap data for visualization"""
        if team:
            return dict(self.heatmap_data[team])
        return {team: dict(data) for team, data in self.heatmap_data.items()}
    
    def get_possession_heatmap(self, team):
        """Get possession-based heatmap"""
        return dict(self.possession_heatmaps[team])
    
    def get_danger_zones(self, team):
        """Identify high-activity zones for a team"""
        team_data = self.heatmap_data[team]
        if not team_data:
            return []
            
        max_activity = max(team_data.values())
        threshold = max_activity * 0.7
        
        danger_zones = [
            {'x': x * self.grid_size, 'y': y * self.grid_size, 'intensity': count}
            for (x, y), count in team_data.items()
            if count >= threshold
        ]
        
        return sorted(danger_zones, key=lambda z: z['intensity'], reverse=True)
