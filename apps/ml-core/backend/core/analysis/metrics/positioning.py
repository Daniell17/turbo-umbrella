import numpy as np
from typing import List, Tuple, Dict, Optional
from backend.core.analysis.models import TacticalMetrics

# Standard pitch dimensions (meters). Positions are assumed in the same units.
FIELD_LENGTH = 105.0
FIELD_WIDTH = 68.0
# Reference scale for compactness: pitch diagonal. Compactness = L / (L + mean_pairwise_dist).
FIELD_DIAGONAL = float(np.sqrt(FIELD_LENGTH ** 2 + FIELD_WIDTH ** 2))  # ~125.5 m


class PositioningCalculator:
    """
    Calculates advanced positioning metrics from player and ball coordinates.
    Positions are assumed in meters (or same unit as FIELD_*). Compactness is in [0, 1]:
    higher = more compact (players closer together), scale-invariant w.r.t. field size.
    """
    
    @staticmethod
    def calculate(player_positions: List[Tuple[float, float]], 
                 ball_position: Optional[Tuple[float, float]]) -> Tuple[Dict, TacticalMetrics]:
        """
        Advanced positioning analysis with comprehensive metrics.
        """
        if not player_positions:
            return PositioningCalculator._get_default_positioning(), PositioningCalculator._get_default_metrics()
        
        # Convert to numpy arrays for efficient computation
        positions = np.array(player_positions)
        x_coords = positions[:, 0]
        y_coords = positions[:, 1]
        
        # Basic metrics (span in meters; normalized to [0,1] later via FIELD_*)
        width = float(np.max(x_coords) - np.min(x_coords))
        depth = float(np.max(y_coords) - np.min(y_coords))
        center_x = float(np.mean(x_coords))
        center_y = float(np.mean(y_coords))
        
        # Compactness: scale-invariant, mathematically robust. Higher = more compact.
        # Formula: compactness = L / (L + mean_pairwise_distance). In [0, 1].
        if len(positions) <= 1:
            compactness = 0.5
            std_distance = 0.0
        else:
            distances = []
            for i in range(len(positions)):
                for j in range(i + 1, len(positions)):
                    dist = np.linalg.norm(positions[i] - positions[j])
                    distances.append(dist)
            mean_distance = float(np.mean(distances))
            std_distance = float(np.std(distances)) if distances else 0.0
            compactness = FIELD_DIAGONAL / (FIELD_DIAGONAL + mean_distance)
            compactness = max(0.0, min(1.0, compactness))
        
        # Ball attraction with distance weighting
        ball_attraction = 0.5
        if ball_position is not None:
            ball_pos = np.array(ball_position)
            ball_distances = [np.linalg.norm(pos - ball_pos) for pos in positions]
            mean_ball_dist = np.mean(ball_distances) if ball_distances else 500.0
            ball_attraction = 1.0 - min(1.0, mean_ball_dist / 500.0)
        
        # Vertical and horizontal balance (field center in same units as positions)
        half_w, half_l = FIELD_WIDTH / 2.0, FIELD_LENGTH / 2.0
        vertical_balance = 1.0 - abs(center_y - half_w) / half_w if half_w > 0 else 0.5
        horizontal_balance = 1.0 - abs(center_x - half_l) / half_l if half_l > 0 else 0.5
        
        # Pressure intensity (players near ball)
        pressure_intensity = 0.0
        if ball_position is not None:
            ball_pos = np.array(ball_position)
            nearby_players = sum(1 for pos in positions 
                               if np.linalg.norm(pos - ball_pos) < 20)
            pressure_intensity = min(1.0, nearby_players / 5.0)
        
        # Space control (inverse of compactness with field coverage)
        field_area = FIELD_LENGTH * FIELD_WIDTH
        team_area = width * depth if width > 0 and depth > 0 else 0
        space_control = min(1.0, team_area / (field_area * 0.3))  # Normalized
        
        # Transition readiness (based on player distribution)
        transition_readiness = 1.0 - compactness  # More spread = better transition
        
        # Defensive line height (average Y of back players) -> Note: Using X for field length usually? 
        # The original code used Y for depth, assuming 68m dimension.
        if len(positions) >= 4:
            sorted_by_y = positions[np.argsort(y_coords)]
            back_players = sorted_by_y[:len(sorted_by_y)//3]
            defensive_line_height = float(np.mean(back_players[:, 1])) if len(back_players) > 0 else 0.0
        else:
            defensive_line_height = center_y
        
        # Attacking line depth (average Y of front players)
        if len(positions) >= 4:
            front_players = sorted_by_y[-len(sorted_by_y)//3:]
            attacking_line_depth = float(np.mean(front_players[:, 1])) if len(front_players) > 0 else 0.0
        else:
            attacking_line_depth = center_y
        
        # Midfield density (players in middle third)
        midfield_zone = (35, 70)  # X coordinates
        midfield_players = sum(1 for x in x_coords if midfield_zone[0] <= x <= midfield_zone[1])
        midfield_density = midfield_players / len(positions) if len(positions) > 0 else 0.0
        
        # Wing utilization (players in wide areas)
        wing_zone_y = (0, 22.67)  # Left wing
        wing_zone_y2 = (45.33, 68)  # Right wing
        wing_players = sum(1 for y in y_coords 
                          if (wing_zone_y[0] <= y <= wing_zone_y[1]) or 
                             (wing_zone_y2[0] <= y <= wing_zone_y2[1]))
        wing_utilization = wing_players / len(positions) if len(positions) > 0 else 0.0
        
        # Center control (players in center zone)
        center_zone_y = (22.67, 45.33)
        center_players = sum(1 for y in y_coords if center_zone_y[0] <= y <= center_zone_y[1])
        center_control = center_players / len(positions) if len(positions) > 0 else 0.0
        
        # Tempo (based on recent movement - simplified)
        tempo = 0.5  # Would be calculated from velocity if available
        
        # Create metrics object (width/depth normalized by field dimensions)
        metrics = TacticalMetrics(
            compactness=float(compactness),
            width=max(0.0, min(1.0, width / FIELD_LENGTH)),
            depth=max(0.0, min(1.0, depth / FIELD_WIDTH)),
            ball_attraction=max(0.0, min(1.0, float(ball_attraction))),
            vertical_balance=max(0.0, min(1.0, float(vertical_balance))),
            horizontal_balance=max(0.0, min(1.0, float(horizontal_balance))),
            pressure_intensity=max(0.0, min(1.0, float(pressure_intensity))),
            space_control=max(0.0, min(1.0, float(space_control))),
            transition_readiness=max(0.0, min(1.0, float(transition_readiness))),
            defensive_line_height=max(0.0, min(FIELD_WIDTH, float(defensive_line_height))),
            attacking_line_depth=max(0.0, min(FIELD_WIDTH, float(attacking_line_depth))),
            midfield_density=max(0.0, min(1.0, float(midfield_density))),
            wing_utilization=max(0.0, min(1.0, float(wing_utilization))),
            center_control=max(0.0, min(1.0, float(center_control))),
            tempo=max(0.0, min(1.0, float(tempo))),
            confidence=1.0 if len(player_positions) >= 10 else 0.7
        )
        
        # Create positioning dictionary
        positioning = {
            'compactness': metrics.compactness,
            'width': metrics.width,
            'depth': metrics.depth,
            'ball_attraction': metrics.ball_attraction,
            'center': (float(center_x), float(center_y)),
            'spread': float(std_distance),
            'vertical_balance': metrics.vertical_balance,
            'horizontal_balance': metrics.horizontal_balance
        }
        
        return positioning, metrics

    @staticmethod
    def _get_default_positioning() -> Dict:
        """Get default positioning values"""
        return {
            'compactness': 0.5,
            'width': 0.5,
            'depth': 0.5,
            'ball_attraction': 0.5,
            'center': (52.5, 34.0),
            'spread': 0.0,
            'vertical_balance': 0.5,
            'horizontal_balance': 0.5
        }
    
    @staticmethod
    def _get_default_metrics() -> TacticalMetrics:
        """Get default tactical metrics"""
        return TacticalMetrics(
            compactness=0.5,
            width=0.5,
            depth=0.5,
            ball_attraction=0.5,
            vertical_balance=0.5,
            horizontal_balance=0.5,
            pressure_intensity=0.0,
            space_control=0.5,
            transition_readiness=0.5,
            defensive_line_height=34.0,
            attacking_line_depth=34.0,
            midfield_density=0.5,
            wing_utilization=0.5,
            center_control=0.5,
            tempo=0.5,
            confidence=0.1
        )
