import pytest
import numpy as np
from backend.core.analysis.metrics.positioning import PositioningCalculator

class TestPositioningCalculator:
    
    def test_empty_input(self):
        """Test with no players or ball"""
        pos, metrics = PositioningCalculator.calculate([], None)
        assert metrics.confidence == 0.1
        assert metrics.compactness == 0.5  # Default
        assert pos['center'] == (52.5, 34.0)

    def test_basic_metrics(self):
        """Test with a simple 4-player box formation"""
        # 4 players in a 10x10 box centered at (50, 30)
        players = [
            (45.0, 25.0), # Top-left
            (55.0, 25.0), # Top-right
            (55.0, 35.0), # Bottom-right
            (45.0, 35.0)  # Bottom-left
        ]
        ball = (50.0, 30.0) # Center
        
        pos, metrics = PositioningCalculator.calculate(players, ball)
        
        # Geometry checks
        assert metrics.width == 10.0 / 105.0
        assert metrics.depth == 10.0 / 68.0
        assert pos['center'] == (50.0, 30.0)
        
        # Logic checks
        assert metrics.compactness > 0.8  # Should be very compact
        assert metrics.confidence == 0.7  # Low player count confidence

    def test_pressure_intensity(self):
        """Test pressure intensity calculation"""
        ball = (50.0, 50.0)
        # 5 players very close to ball
        players = [
            (51.0, 50.0), (49.0, 50.0), 
            (50.0, 51.0), (50.0, 49.0),
            (50.0, 50.0)
        ]
        
        _, metrics = PositioningCalculator.calculate(players, ball)
        assert metrics.pressure_intensity == 1.0 # Max pressure

    def test_defensive_line(self):
        """Test defensive line height calculation"""
        # Sorted by Y in code logic (though usually X is field length, let's stick to current logic implication)
        # Players at Y=10, 20, 30, 40, 50, 60...
        players = [(10, i*10) for i in range(1, 10)]
        ball = (50.0, 50.0)
        
        _, metrics = PositioningCalculator.calculate(players, ball)
        
        # Defensive line is approx mean of bottom 1/3
        # Bottom 1/3 of 9 players = 3 players -> Y=10, 20, 30 -> Mean=20
        assert 15.0 < metrics.defensive_line_height < 25.0 

if __name__ == "__main__":
    pytest.main([__file__])
