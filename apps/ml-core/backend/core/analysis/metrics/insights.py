from typing import List, Dict, Any, Optional, Tuple
from backend.core.analysis.models import TacticalInsight, TacticalMetrics

class InsightGenerator:
    """
    Generates tactical insights based on analysis metrics.
    """
    
    @staticmethod
    def generate(analysis: Dict, player_positions: List[Tuple[float, float]], 
                ball_position: Optional[Tuple[float, float]], 
                timestamp: float) -> List[Dict[str, Any]]:
        """Generate sophisticated tactical insights with priority and confidence"""
        insights = []
        
        metrics = analysis.get('tactical_metrics')
        if not metrics:
            return insights
        
        # High-priority insights
        if metrics.pressure_intensity > 0.8:
            insights.append(TacticalInsight(
                type='pressure',
                priority='high',
                description=f"High pressure detected (intensity: {metrics.pressure_intensity:.2f})",
                confidence=0.9,
                supporting_data={'pressure_intensity': metrics.pressure_intensity},
                timestamp=timestamp
            ).__dict__)
        
        if metrics.compactness > 0.8:
            insights.append(TacticalInsight(
                type='formation',
                priority='high',
                description="Team playing very compact - potential vulnerability to wide attacks",
                confidence=0.85,
                supporting_data={'compactness': metrics.compactness},
                timestamp=timestamp
            ).__dict__)
        
        # Medium-priority insights
        if metrics.wing_utilization > 0.6:
            insights.append(TacticalInsight(
                type='tactical',
                priority='medium',
                description="Strong wing utilization - wide attacking play",
                confidence=0.75,
                supporting_data={'wing_utilization': metrics.wing_utilization},
                timestamp=timestamp
            ).__dict__)
        
        if metrics.midfield_density > 0.7:
            insights.append(TacticalInsight(
                type='tactical',
                priority='medium',
                description="High midfield density - controlling center of pitch",
                confidence=0.8,
                supporting_data={'midfield_density': metrics.midfield_density},
                timestamp=timestamp
            ).__dict__)
        
        # Formation insights
        if analysis.get('formations'):
            for team, formation in analysis['formations'].items():
                if formation != 'unknown':
                    insights.append(TacticalInsight(
                        type='formation',
                        priority='medium',
                        description=f"{team} using {formation} formation",
                        confidence=0.7,
                        supporting_data={'team': team, 'formation': formation},
                        timestamp=timestamp
                    ).__dict__)
        
        return insights
