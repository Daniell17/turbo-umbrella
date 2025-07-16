import numpy as np
from typing import List, Dict, Tuple, Optional, Any
from collections import defaultdict
import json

class TacticalInsightsEngine:
    def __init__(self):
        self.insights_history = []
        self.pattern_library = self._load_tactical_patterns()
        self.contextual_insights = []
        
    def _load_tactical_patterns(self):
        """Load tactical pattern recognition library"""
        return {
            'tiki_taka': {
                'indicators': ['high_pass_accuracy', 'short_pass_dominance', 'high_possession'],
                'threshold': 0.7
            },
            'counter_attacking': {
                'indicators': ['fast_tempo_attacks', 'long_passes', 'low_possession'],
                'threshold': 0.6
            },
            'pressing_game': {
                'indicators': ['high_pressure_intensity', 'defensive_third_pressing', 'quick_transitions'],
                'threshold': 0.65
            },
            'possession_play': {
                'indicators': ['high_pass_count', 'patient_buildup', 'wide_play'],
                'threshold': 0.6
            },
            'direct_play': {
                'indicators': ['long_ball_frequency', 'aerial_duels', 'quick_attacks'],
                'threshold': 0.55
            },
            'parking_the_bus': {
                'indicators': ['deep_defensive_line', 'compact_defense', 'counter_only'],
                'threshold': 0.7
            }
        }
    
    def generate_advanced_insights(self, match_data):
        """Generate comprehensive tactical insights from match data"""
        insights = {
            'tactical_style_analysis': self._analyze_tactical_styles(match_data),
            'momentum_analysis': self._analyze_momentum_shifts(match_data),
            'weakness_exploitation': self._identify_tactical_weaknesses(match_data),
            'key_battles': self._identify_key_battles(match_data),
            'tactical_adjustments': self._suggest_tactical_adjustments(match_data),
            'performance_metrics': self._calculate_advanced_metrics(match_data),
            'prediction_insights': self._generate_predictions(match_data)
        }
        
        self.insights_history.append(insights)
        return insights
    
    def _analyze_tactical_styles(self, match_data):
        """Identify and analyze tactical styles being employed"""
        styles = {}
        
        for team in ['team1', 'team2']:
            team_style_scores = {}
            
            # Calculate style indicators
            for style, pattern in self.pattern_library.items():
                score = self._calculate_style_score(match_data, team, pattern)
                team_style_scores[style] = score
            
            # Identify dominant style
            dominant_style = max(team_style_scores.items(), key=lambda x: x[1])
            
            styles[team] = {
                'primary_style': dominant_style[0] if dominant_style[1] > self.pattern_library[dominant_style[0]]['threshold'] else 'mixed',
                'style_confidence': dominant_style[1],
                'all_scores': team_style_scores,
                'style_evolution': self._track_style_evolution(team)
            }
        
        return styles
    
    def _calculate_style_score(self, match_data, team, pattern):
        """Calculate how well a team matches a tactical style pattern"""
        score = 0.0
        indicator_count = len(pattern['indicators'])
        
        # This would be expanded based on actual data analysis
        # For now, simplified calculation based on available metrics
        
        if 'pass_accuracy' in match_data.get(team, {}):
            if 'high_pass_accuracy' in pattern['indicators']:
                score += match_data[team]['pass_accuracy'] / 100
                
        if 'possession_percentage' in match_data.get(team, {}):
            possession = match_data[team]['possession_percentage']
            if 'high_possession' in pattern['indicators'] and possession > 60:
                score += 0.3
            elif 'low_possession' in pattern['indicators'] and possession < 40:
                score += 0.3
                
        return score / indicator_count if indicator_count > 0 else 0
    
    def _track_style_evolution(self, team):
        """Track how tactical style has evolved during the match"""
        if len(self.insights_history) < 3:
            return "insufficient_data"
            
        recent_styles = [
            insight['tactical_style_analysis'][team]['primary_style']
            for insight in self.insights_history[-3:]
            if team in insight['tactical_style_analysis']
        ]
        
        if len(set(recent_styles)) == 1:
            return "consistent"
        elif len(set(recent_styles)) == len(recent_styles):
            return "constantly_changing"
        else:
            return "adaptive"
    
    def _analyze_momentum_shifts(self, match_data):
        """Analyze momentum changes throughout the match"""
        momentum_indicators = {
            'team1': [],
            'team2': []
        }
        
        # Analyze various momentum indicators
        for team in ['team1', 'team2']:
            team_data = match_data.get(team, {})
            
            # Attack momentum
            recent_attacks = team_data.get('recent_attacks', 0)
            scoring_chances = team_data.get('scoring_chances', 0)
            
            # Defensive momentum
            successful_tackles = team_data.get('successful_tackles', 0)
            interceptions = team_data.get('interceptions', 0)
            
            # Calculate momentum score
            momentum_score = (recent_attacks * 0.3 + 
                            scoring_chances * 0.4 + 
                            successful_tackles * 0.2 + 
                            interceptions * 0.1)
            
            momentum_indicators[team] = {
                'current_momentum': momentum_score,
                'trend': self._calculate_momentum_trend(team),
                'key_factors': self._identify_momentum_factors(team_data)
            }
        
        return momentum_indicators
    
    def _calculate_momentum_trend(self, team):
        """Calculate momentum trend over recent periods"""
        if len(self.insights_history) < 2:
            return "stable"
            
        current_momentum = self.insights_history[-1].get('momentum_analysis', {}).get(team, {}).get('current_momentum', 0)
        previous_momentum = self.insights_history[-2].get('momentum_analysis', {}).get(team, {}).get('current_momentum', 0)
        
        if current_momentum > previous_momentum * 1.2:
            return "increasing"
        elif current_momentum < previous_momentum * 0.8:
            return "decreasing"
        else:
            return "stable"
    
    def _identify_momentum_factors(self, team_data):
        """Identify what's driving momentum changes"""
        factors = []
        
        if team_data.get('scoring_chances', 0) > 2:
            factors.append("creating_chances")
        if team_data.get('pass_accuracy', 0) > 85:
            factors.append("controlling_possession")
        if team_data.get('pressure_intensity', 0) > 3:
            factors.append("defensive_pressure")
        if team_data.get('counter_attacks', 0) > 1:
            factors.append("counter_attacking")
            
        return factors
    
    def _identify_tactical_weaknesses(self, match_data):
        """Identify tactical weaknesses and vulnerabilities"""
        weaknesses = {}
        
        for team in ['team1', 'team2']:
            opponent = 'team2' if team == 'team1' else 'team1'
            team_weaknesses = []
            
            team_data = match_data.get(team, {})
            opponent_data = match_data.get(opponent, {})
            
            # Defensive weaknesses
            if team_data.get('defensive_compactness', 100) > 30:
                team_weaknesses.append({
                    'type': 'defensive',
                    'issue': 'defense_too_spread',
                    'severity': 'medium',
                    'recommendation': 'Reduce space between defensive lines'
                })
            
            if opponent_data.get('wing_attacks', 0) > 3:
                team_weaknesses.append({
                    'type': 'defensive',
                    'issue': 'vulnerable_to_wide_attacks',
                    'severity': 'high',
                    'recommendation': 'Strengthen wing defense'
                })
            
            # Attacking weaknesses
            if team_data.get('scoring_chances', 0) < 2 and team_data.get('possession_percentage', 0) > 55:
                team_weaknesses.append({
                    'type': 'attacking',
                    'issue': 'possession_without_penetration',
                    'severity': 'medium',
                    'recommendation': 'Increase directness in final third'
                })
            
            weaknesses[team] = team_weaknesses
        
        return weaknesses
    
    def _identify_key_battles(self, match_data):
        """Identify key tactical battles happening in the match"""
        battles = []
        
        # Midfield battle
        team1_midfield_control = match_data.get('team1', {}).get('midfield_dominance', 0)
        team2_midfield_control = match_data.get('team2', {}).get('midfield_dominance', 0)
        
        if abs(team1_midfield_control - team2_midfield_control) < 0.2:
            battles.append({
                'type': 'midfield_control',
                'description': 'Intense midfield battle for control',
                'status': 'contested',
                'key_players': self._identify_key_midfield_players(match_data)
            })
        
        # Wing battles
        for side in ['left', 'right']:
            team1_wing = match_data.get('team1', {}).get(f'{side}_wing_effectiveness', 0)
            team2_wing = match_data.get('team2', {}).get(f'{side}_wing_effectiveness', 0)
            
            if max(team1_wing, team2_wing) > 0.6:
                battles.append({
                    'type': f'{side}_wing_battle',
                    'description': f'Key battle developing on the {side} flank',
                    'dominant_team': 'team1' if team1_wing > team2_wing else 'team2',
                    'effectiveness_gap': abs(team1_wing - team2_wing)
                })
        
        return battles
    
    def _identify_key_midfield_players(self, match_data):
        """Identify players controlling midfield battle"""
        # This would require player-specific data
        # For now, return placeholder
        return {
            'team1': ['midfielder_1', 'midfielder_2'],
            'team2': ['midfielder_3', 'midfielder_4']
        }
    
    def _suggest_tactical_adjustments(self, match_data):
        """Suggest tactical adjustments based on current match state"""
        suggestions = {}
        
        for team in ['team1', 'team2']:
            team_suggestions = []
            team_data = match_data.get(team, {})
            
            # Formation adjustments
            if team_data.get('defensive_vulnerability', 0) > 0.7:
                team_suggestions.append({
                    'type': 'formation',
                    'adjustment': 'Add defensive midfielder',
                    'reason': 'Defensive vulnerability detected',
                    'priority': 'high'
                })
            
            # Tactical adjustments
            if team_data.get('possession_percentage', 0) > 65 and team_data.get('scoring_chances', 0) < 2:
                team_suggestions.append({
                    'type': 'tactical',
                    'adjustment': 'Increase attacking directness',
                    'reason': 'High possession but low threat',
                    'priority': 'medium'
                })
            
            # Player role adjustments
            if team_data.get('wing_attacks', 0) < 1 and team_data.get('central_attacks', 0) > 5:
                team_suggestions.append({
                    'type': 'player_role',
                    'adjustment': 'Push fullbacks higher',
                    'reason': 'Lacking width in attack',
                    'priority': 'medium'
                })
            
            suggestions[team] = team_suggestions
        
        return suggestions
    
    def _calculate_advanced_metrics(self, match_data):
        """Calculate advanced tactical metrics"""
        metrics = {}
        
        for team in ['team1', 'team2']:
            team_data = match_data.get(team, {})
            
            # Expected threat (xT) - simplified calculation
            attacking_actions = team_data.get('attacking_actions', 0)
            final_third_entries = team_data.get('final_third_entries', 0)
            expected_threat = (attacking_actions * 0.1 + final_third_entries * 0.3)
            
            # Defensive solidity
            defensive_actions = team_data.get('defensive_actions', 0)
            pressure_success = team_data.get('pressure_success_rate', 0)
            defensive_solidity = (defensive_actions * 0.2 + pressure_success * 0.8)
            
            # Tactical flexibility
            formation_changes = team_data.get('formation_adaptations', 0)
            tactical_flexibility = min(formation_changes * 0.25, 1.0)
            
            metrics[team] = {
                'expected_threat': expected_threat,
                'defensive_solidity': defensive_solidity,
                'tactical_flexibility': tactical_flexibility,
                'overall_performance': (expected_threat + defensive_solidity + tactical_flexibility) / 3
            }
        
        return metrics
    
    def _generate_predictions(self, match_data):
        """Generate tactical predictions for match progression"""
        predictions = []
        
        # Predict likely next tactical moves
        for team in ['team1', 'team2']:
            team_data = match_data.get(team, {})
            
            if team_data.get('scoring_chances', 0) > team_data.get('goals', 0) * 3:
                predictions.append({
                    'team': team,
                    'prediction': 'likely_to_score_soon',
                    'confidence': 0.7,
                    'reasoning': 'High chance creation rate'
                })
            
            if team_data.get('defensive_pressure', 0) > 0.8:
                predictions.append({
                    'team': team,
                    'prediction': 'fatigue_induced_drop',
                    'confidence': 0.6,
                    'reasoning': 'Unsustainable high pressing intensity'
                })
        
        return predictions
    
    def get_match_narrative(self, match_data):
        """Generate a narrative description of the tactical match"""
        insights = self.generate_advanced_insights(match_data)
        
        narrative_elements = []
        
        # Tactical styles
        styles = insights['tactical_style_analysis']
        for team, style_data in styles.items():
            if style_data['primary_style'] != 'mixed':
                narrative_elements.append(
                    f"{team} is employing a {style_data['primary_style'].replace('_', ' ')} approach"
                )
        
        # Key battles
        for battle in insights['key_battles']:
            narrative_elements.append(battle['description'])
        
        # Momentum
        momentum = insights['momentum_analysis']
        for team, momentum_data in momentum.items():
            if momentum_data['trend'] == 'increasing':
                narrative_elements.append(f"{team} is gaining momentum")
        
        return '. '.join(narrative_elements) + '.'
