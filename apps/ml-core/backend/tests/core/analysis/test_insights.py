import pytest
from backend.core.analysis.metrics.insights import InsightGenerator
from backend.core.analysis.models import TacticalMetrics

class TestInsightGenerator:
    
    def _create_mock_analysis(self, **metric_overrides):
        """Helper to create analysis dict with overridden metrics"""
        metrics = TacticalMetrics(
            compactness=0.5, width=0.5, depth=0.5, ball_attraction=0.5,
            vertical_balance=0.5, horizontal_balance=0.5, pressure_intensity=0.0,
            space_control=0.5, transition_readiness=0.5, defensive_line_height=30.0,
            attacking_line_depth=70.0, midfield_density=0.5, wing_utilization=0.5,
            center_control=0.5, tempo=0.5, confidence=0.8
        )
        for k, v in metric_overrides.items():
            setattr(metrics, k, v)
            
        return {'tactical_metrics': metrics, 'formations': {}}

    def test_high_pressure_insight(self):
        """Test generation of high pressure insight"""
        analysis = self._create_mock_analysis(pressure_intensity=0.9)
        insights = InsightGenerator.generate(analysis, [], None, 0.0)
        
        assert len(insights) >= 1
        assert insights[0]['type'] == 'pressure'
        assert insights[0]['priority'] == 'high'

    def test_compact_formation_insight(self):
        """Test compact formation insight"""
        analysis = self._create_mock_analysis(compactness=0.9)
        insights = InsightGenerator.generate(analysis, [], None, 0.0)
        
        types = [i['type'] for i in insights]
        assert 'formation' in types

    def test_wing_utilization_insight(self):
        """Test wing utilization insight"""
        analysis = self._create_mock_analysis(wing_utilization=0.8)
        insights = InsightGenerator.generate(analysis, [], None, 0.0)
        
        types = [i['type'] for i in insights]
        assert 'tactical' in types
        assert any("wide attacking play" in i['description'] for i in insights)

if __name__ == "__main__":
    pytest.main([__file__])
