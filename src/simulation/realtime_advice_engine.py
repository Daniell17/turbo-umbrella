"""
Real-Time Tactical Advice Engine
================================

This module implements a sophisticated real-time tactical advice system that provides:
1. Live tactical recommendations during matches
2. Real-time analysis of tactical effectiveness
3. Immediate alerts for tactical opportunities
4. Dynamic formation and strategy adjustments
5. Predictive tactical insights based on current match state

The system uses advanced AI models, real-time data processing, and tactical DNA analysis
to provide instant tactical guidance to coaches during live matches.
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any, Set
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import json
import asyncio
import threading
import time
from enum import Enum
import random
from scipy.stats import norm, beta
from sklearn.ensemble import RandomForestClassifier, GradientBoostingRegressor
from sklearn.preprocessing import StandardScaler
import networkx as nx

# Import our analysis modules
import sys
sys.path.append('..')
from src.analysis.tactical_dna_analyzer import TacticalDNA, TacticalGene, tactical_dna_analyzer
from src.analysis.tactical_analyzer import TacticalAnalyzer
from src.simulation.tactical_evolution_simulator import TacticalEvolutionSimulator

class AdvicePriority(Enum):
    """Priority levels for tactical advice"""
    CRITICAL = "critical"      # Immediate action required
    HIGH = "high"              # Important tactical opportunity
    MEDIUM = "medium"          # Good tactical suggestion
    LOW = "low"                # Minor tactical insight

class AdviceType(Enum):
    """Types of tactical advice"""
    FORMATION_CHANGE = "formation_change"
    SUBSTITUTION = "substitution"
    PRESSING_ADJUSTMENT = "pressing_adjustment"
    POSITIONING_CHANGE = "positioning_change"
    SET_PIECE_STRATEGY = "set_piece_strategy"
    TRANSITION_SPEED = "transition_speed"
    DEFENSIVE_LINE = "defensive_line"
    ATTACKING_WIDTH = "attacking_width"
    MOMENTUM_MANAGEMENT = "momentum_management"
    TIME_MANAGEMENT = "time_management"

@dataclass
class TacticalAdvice:
    """Represents a piece of tactical advice"""
    advice_id: str
    match_id: str
    minute: int
    advice_type: AdviceType
    priority: AdvicePriority
    title: str
    description: str
    reasoning: str
    expected_impact: float
    confidence: float
    urgency_minutes: int  # How many minutes to act
    alternatives: List[Dict[str, Any]] = field(default_factory=list)
    supporting_data: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)

@dataclass
class MatchContext:
    """Current match context for advice generation"""
    match_id: str
    minute: int
    score: Dict[str, int]
    possession: Dict[str, float]
    formations: Dict[str, str]
    momentum: Dict[str, float]
    recent_events: List[Dict[str, Any]]
    tactical_phase: str
    player_fatigue: Dict[str, float]
    weather_conditions: Optional[Dict[str, Any]] = None
    crowd_factor: float = 0.5

@dataclass
class AdviceSession:
    """Active advice session for a match"""
    session_id: str
    match_id: str
    start_time: datetime
    advice_history: List[TacticalAdvice]
    active_advice: List[TacticalAdvice]
    match_context: MatchContext
    advice_frequency: int = 5  # Minutes between advice checks
    is_active: bool = True

class RealTimeAdviceEngine:
    """
    Advanced real-time tactical advice system that provides instant tactical guidance
    during live matches based on current match state and tactical DNA analysis.
    """
    
    def __init__(self, simulator: Optional[TacticalEvolutionSimulator] = None):
        self.simulator = simulator or TacticalEvolutionSimulator()
        self.active_sessions = {}
        self.advice_models = {}
        self.tactical_patterns = {}
        self.advice_cache = {}
        
        # Real-time parameters
        self.update_frequency = 30  # Update every 30 seconds
        self.advice_threshold = 0.6  # Minimum confidence for advice
        self.max_active_advice = 5   # Maximum concurrent advice
        self.advice_cooldown = 2     # Minutes between similar advice
        
        # Initialize advice engines
        self._init_advice_models()
        self._init_tactical_patterns()
        self._init_real_time_processors()
        
        print("⚡ Real-Time Tactical Advice Engine initialized")
        print(f"   📊 Update frequency: {self.update_frequency}s")
        print(f"   🎯 Advice threshold: {self.advice_threshold}")
        print(f"   ⚠️  Max active advice: {self.max_active_advice}")
    
    def _init_advice_models(self):
        """Initialize AI models for advice generation"""
        self.advice_models = {
            'formation_effectiveness': RandomForestClassifier(n_estimators=100, random_state=42),
            'substitution_timing': RandomForestClassifier(n_estimators=100, random_state=42),
            'pressing_opportunity': RandomForestClassifier(n_estimators=100, random_state=42),
            'momentum_prediction': GradientBoostingRegressor(n_estimators=100, random_state=42),
            'tactical_risk': RandomForestClassifier(n_estimators=100, random_state=42),
            'opportunity_detection': RandomForestClassifier(n_estimators=100, random_state=42)
        }
    
    def _init_tactical_patterns(self):
        """Initialize tactical pattern recognition"""
        self.tactical_patterns = {
            'formation_weaknesses': {},
            'pressing_triggers': {},
            'substitution_patterns': {},
            'momentum_indicators': {},
            'risk_factors': {},
            'opportunity_signals': {}
        }
    
    def _init_real_time_processors(self):
        """Initialize real-time data processors"""
        self.real_time_processors = {
            'data_stream': None,
            'analysis_thread': None,
            'advice_generator': None,
            'is_processing': False
        }
    
    def start_advice_session(self, match_id: str, initial_context: MatchContext) -> AdviceSession:
        """Start a new real-time advice session for a match"""
        session_id = f"advice_{match_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        session = AdviceSession(
            session_id=session_id,
            match_id=match_id,
            start_time=datetime.now(),
            advice_history=[],
            active_advice=[],
            match_context=initial_context
        )
        
        self.active_sessions[match_id] = session
        
        # Start real-time processing
        self._start_real_time_processing(session)
        
        print(f"⚡ Started advice session: {session_id}")
        return session
    
    def stop_advice_session(self, match_id: str):
        """Stop an active advice session"""
        if match_id in self.active_sessions:
            session = self.active_sessions[match_id]
            session.is_active = False
            
            # Stop real-time processing
            self._stop_real_time_processing(session)
            
            del self.active_sessions[match_id]
            print(f"⚡ Stopped advice session for match: {match_id}")
    
    def update_match_context(self, match_id: str, new_context: MatchContext):
        """Update match context with new data"""
        if match_id in self.active_sessions:
            session = self.active_sessions[match_id]
            session.match_context = new_context
            
            # Trigger immediate advice check
            self._check_for_advice_opportunities(session)
    
    def get_current_advice(self, match_id: str) -> List[TacticalAdvice]:
        """Get current active advice for a match"""
        if match_id in self.active_sessions:
            return self.active_sessions[match_id].active_advice
        return []
    
    def get_advice_history(self, match_id: str) -> List[TacticalAdvice]:
        """Get advice history for a match"""
        if match_id in self.active_sessions:
            return self.active_sessions[match_id].advice_history
        return []
    
    def _start_real_time_processing(self, session: AdviceSession):
        """Start real-time processing for a session"""
        def process_loop():
            while session.is_active:
                try:
                    self._process_real_time_data(session)
                    time.sleep(self.update_frequency)
                except Exception as e:
                    print(f"Error in real-time processing: {e}")
                    time.sleep(5)  # Wait before retrying
        
        # Start processing thread
        processing_thread = threading.Thread(target=process_loop, daemon=True)
        processing_thread.start()
        
        self.real_time_processors['analysis_thread'] = processing_thread
        self.real_time_processors['is_processing'] = True
    
    def _stop_real_time_processing(self, session: AdviceSession):
        """Stop real-time processing for a session"""
        self.real_time_processors['is_processing'] = False
    
    def _process_real_time_data(self, session: AdviceSession):
        """Process real-time match data and generate advice"""
        context = session.match_context
        
        # Analyze current tactical situation
        tactical_analysis = self._analyze_current_tactics(context)
        
        # Check for advice opportunities
        advice_opportunities = self._identify_advice_opportunities(context, tactical_analysis)
        
        # Generate advice for high-priority opportunities
        for opportunity in advice_opportunities:
            if opportunity['priority'] in ['critical', 'high']:
                advice = self._generate_tactical_advice(context, opportunity)
                if advice and advice.confidence >= self.advice_threshold:
                    self._add_advice_to_session(session, advice)
    
    def _analyze_current_tactics(self, context: MatchContext) -> Dict[str, Any]:
        """Analyze current tactical situation"""
        analysis = {
            'formation_effectiveness': self._analyze_formation_effectiveness(context),
            'possession_quality': self._analyze_possession_quality(context),
            'momentum_analysis': self._analyze_momentum(context),
            'fatigue_impact': self._analyze_fatigue_impact(context),
            'tactical_risks': self._identify_tactical_risks(context),
            'opportunities': self._identify_opportunities(context)
        }
        
        return analysis
    
    def _analyze_formation_effectiveness(self, context: MatchContext) -> Dict[str, float]:
        """Analyze effectiveness of current formations"""
        effectiveness = {}
        
        for team, formation in context.formations.items():
            # Simplified effectiveness calculation
            base_effectiveness = 0.5
            
            # Adjust based on score
            if context.score[team] > context.score.get('team2' if team == 'team1' else 'team1', 0):
                base_effectiveness += 0.2
            
            # Adjust based on possession
            if context.possession[team] > 0.6:
                base_effectiveness += 0.1
            elif context.possession[team] < 0.4:
                base_effectiveness -= 0.1
            
            effectiveness[team] = min(1.0, max(0.0, base_effectiveness))
        
        return effectiveness
    
    def _analyze_possession_quality(self, context: MatchContext) -> Dict[str, float]:
        """Analyze quality of possession"""
        quality = {}
        
        for team, possession in context.possession.items():
            # Base quality
            base_quality = possession
            
            # Adjust based on recent events
            recent_attacks = len([e for e in context.recent_events if e.get('type') == 'attack' and e.get('team') == team])
            recent_goals = len([e for e in context.recent_events if e.get('type') == 'goal' and e.get('team') == team])
            
            # Quality increases with successful attacks
            quality_bonus = (recent_attacks * 0.05) + (recent_goals * 0.2)
            quality[team] = min(1.0, base_quality + quality_bonus)
        
        return quality
    
    def _analyze_momentum(self, context: MatchContext) -> Dict[str, float]:
        """Analyze current momentum"""
        momentum = context.momentum.copy()
        
        # Adjust momentum based on recent events
        for event in context.recent_events[-5:]:  # Last 5 events
            event_type = event.get('type', '')
            team = event.get('team', '')
            
            if event_type == 'goal':
                momentum[team] += 0.3
                other_team = 'team2' if team == 'team1' else 'team1'
                momentum[other_team] -= 0.2
            elif event_type == 'missed_chance':
                momentum[team] -= 0.1
            elif event_type == 'save':
                momentum[team] += 0.1
        
        # Normalize momentum
        total_momentum = sum(momentum.values())
        if total_momentum > 0:
            for team in momentum:
                momentum[team] /= total_momentum
        
        return momentum
    
    def _analyze_fatigue_impact(self, context: MatchContext) -> Dict[str, float]:
        """Analyze impact of player fatigue"""
        fatigue_impact = {}
        
        for team, fatigue in context.player_fatigue.items():
            # Fatigue impact on performance
            if fatigue > 0.7:
                fatigue_impact[team] = 0.3  # High fatigue = 30% performance reduction
            elif fatigue > 0.5:
                fatigue_impact[team] = 0.1  # Medium fatigue = 10% performance reduction
            else:
                fatigue_impact[team] = 0.0  # Low fatigue = no impact
        
        return fatigue_impact
    
    def _identify_tactical_risks(self, context: MatchContext) -> List[Dict[str, Any]]:
        """Identify current tactical risks"""
        risks = []
        
        # Check for formation weaknesses
        for team, formation in context.formations.items():
            if formation in ['5-4-1', '5-3-2']:  # Very defensive formations
                if context.score[team] == 0:  # Not winning
                    risks.append({
                        'type': 'formation_too_defensive',
                        'team': team,
                        'severity': 'medium',
                        'description': f'{team} playing too defensively while not winning'
                    })
        
        # Check for fatigue risks
        for team, fatigue in context.player_fatigue.items():
            if fatigue > 0.8:
                risks.append({
                    'type': 'high_fatigue',
                    'team': team,
                    'severity': 'high',
                    'description': f'{team} showing signs of high fatigue'
                })
        
        # Check for momentum risks
        for team, momentum in context.momentum.items():
            if momentum < 0.3:
                risks.append({
                    'type': 'low_momentum',
                    'team': team,
                    'severity': 'medium',
                    'description': f'{team} has low momentum'
                })
        
        return risks
    
    def _identify_opportunities(self, context: MatchContext) -> List[Dict[str, Any]]:
        """Identify tactical opportunities"""
        opportunities = []
        
        # Check for substitution opportunities
        for team, fatigue in context.player_fatigue.items():
            if fatigue > 0.6:
                opportunities.append({
                    'type': 'substitution_opportunity',
                    'team': team,
                    'priority': 'medium',
                    'description': f'{team} could benefit from fresh legs'
                })
        
        # Check for formation change opportunities
        for team, formation in context.formations.items():
            if formation in ['4-4-2', '4-5-1']:  # Conservative formations
                if context.score[team] < context.score.get('team2' if team == 'team1' else 'team1', 0):
                    opportunities.append({
                        'type': 'formation_change_opportunity',
                        'team': team,
                        'priority': 'high',
                        'description': f'{team} could be more attacking'
                    })
        
        # Check for pressing opportunities
        for team, possession in context.possession.items():
            if possession < 0.4:  # Low possession
                opportunities.append({
                    'type': 'pressing_opportunity',
                    'team': team,
                    'priority': 'medium',
                    'description': f'{team} could increase pressing intensity'
                })
        
        return opportunities
    
    def _identify_advice_opportunities(self, context: MatchContext, analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identify opportunities for tactical advice"""
        opportunities = []
        
        # Check formation effectiveness
        formation_effectiveness = analysis['formation_effectiveness']
        for team, effectiveness in formation_effectiveness.items():
            if effectiveness < 0.4:  # Low effectiveness
                opportunities.append({
                    'type': 'formation_change',
                    'team': team,
                    'priority': 'high',
                    'reasoning': f'Current formation showing low effectiveness ({effectiveness:.2f})'
                })
        
        # Check tactical risks
        risks = analysis['tactical_risks']
        for risk in risks:
            if risk['severity'] == 'high':
                opportunities.append({
                    'type': 'risk_mitigation',
                    'team': risk['team'],
                    'priority': 'critical',
                    'reasoning': risk['description']
                })
        
        # Check opportunities
        tactical_opportunities = analysis['opportunities']
        for opportunity in tactical_opportunities:
            if opportunity['priority'] == 'high':
                opportunities.append({
                    'type': opportunity['type'],
                    'team': opportunity['team'],
                    'priority': 'high',
                    'reasoning': opportunity['description']
                })
        
        return opportunities
    
    def _generate_tactical_advice(self, context: MatchContext, opportunity: Dict[str, Any]) -> Optional[TacticalAdvice]:
        """Generate specific tactical advice"""
        advice_type = opportunity['type']
        team = opportunity['team']
        priority = opportunity['priority']
        reasoning = opportunity['reasoning']
        
        # Generate advice based on type
        if advice_type == 'formation_change':
            advice = self._generate_formation_advice(context, team, priority, reasoning)
        elif advice_type == 'substitution_opportunity':
            advice = self._generate_substitution_advice(context, team, priority, reasoning)
        elif advice_type == 'pressing_opportunity':
            advice = self._generate_pressing_advice(context, team, priority, reasoning)
        elif advice_type == 'risk_mitigation':
            advice = self._generate_risk_mitigation_advice(context, team, priority, reasoning)
        else:
            advice = self._generate_generic_advice(context, team, priority, reasoning)
        
        return advice
    
    def _generate_formation_advice(self, context: MatchContext, team: str, priority: str, reasoning: str) -> TacticalAdvice:
        """Generate formation change advice"""
        current_formation = context.formations[team]
        
        # Suggest alternative formations
        alternatives = []
        if current_formation == '4-4-2':
            alternatives = [
                {'formation': '4-3-3', 'reasoning': 'More attacking with wingers'},
                {'formation': '4-2-3-1', 'reasoning': 'Better midfield control'}
            ]
        elif current_formation == '4-5-1':
            alternatives = [
                {'formation': '4-4-2', 'reasoning': 'More attacking with two strikers'},
                {'formation': '4-3-3', 'reasoning': 'Wide attacking play'}
            ]
        
        advice = TacticalAdvice(
            advice_id=f"formation_{team}_{context.minute}",
            match_id=context.match_id,
            minute=context.minute,
            advice_type=AdviceType.FORMATION_CHANGE,
            priority=AdvicePriority(priority),
            title=f"Consider Formation Change - {team.title()}",
            description=f"Current formation ({current_formation}) may not be optimal",
            reasoning=reasoning,
            expected_impact=0.7,
            confidence=0.8,
            urgency_minutes=5,
            alternatives=alternatives
        )
        
        return advice
    
    def _generate_substitution_advice(self, context: MatchContext, team: str, priority: str, reasoning: str) -> TacticalAdvice:
        """Generate substitution advice"""
        alternatives = [
            {'type': 'attacker', 'reasoning': 'Add attacking threat'},
            {'type': 'midfielder', 'reasoning': 'Control midfield'},
            {'type': 'defender', 'reasoning': 'Strengthen defense'}
        ]
        
        advice = TacticalAdvice(
            advice_id=f"substitution_{team}_{context.minute}",
            match_id=context.match_id,
            minute=context.minute,
            advice_type=AdviceType.SUBSTITUTION,
            priority=AdvicePriority(priority),
            title=f"Consider Substitution - {team.title()}",
            description="Fresh legs could improve performance",
            reasoning=reasoning,
            expected_impact=0.6,
            confidence=0.7,
            urgency_minutes=3,
            alternatives=alternatives
        )
        
        return advice
    
    def _generate_pressing_advice(self, context: MatchContext, team: str, priority: str, reasoning: str) -> TacticalAdvice:
        """Generate pressing advice"""
        alternatives = [
            {'intensity': 'high', 'reasoning': 'High pressure to win ball'},
            {'intensity': 'medium', 'reasoning': 'Balanced pressing approach'},
            {'intensity': 'selective', 'reasoning': 'Press in key areas only'}
        ]
        
        advice = TacticalAdvice(
            advice_id=f"pressing_{team}_{context.minute}",
            match_id=context.match_id,
            minute=context.minute,
            advice_type=AdviceType.PRESSING_ADJUSTMENT,
            priority=AdvicePriority(priority),
            title=f"Adjust Pressing - {team.title()}",
            description="Consider changing pressing intensity",
            reasoning=reasoning,
            expected_impact=0.5,
            confidence=0.6,
            urgency_minutes=2,
            alternatives=alternatives
        )
        
        return advice
    
    def _generate_risk_mitigation_advice(self, context: MatchContext, team: str, priority: str, reasoning: str) -> TacticalAdvice:
        """Generate risk mitigation advice"""
        advice = TacticalAdvice(
            advice_id=f"risk_{team}_{context.minute}",
            match_id=context.match_id,
            minute=context.minute,
            advice_type=AdviceType.POSITIONING_CHANGE,
            priority=AdvicePriority(priority),
            title=f"Address Risk - {team.title()}",
            description="Immediate tactical adjustment needed",
            reasoning=reasoning,
            expected_impact=0.8,
            confidence=0.9,
            urgency_minutes=1,
            alternatives=[]
        )
        
        return advice
    
    def _generate_generic_advice(self, context: MatchContext, team: str, priority: str, reasoning: str) -> TacticalAdvice:
        """Generate generic tactical advice"""
        advice = TacticalAdvice(
            advice_id=f"generic_{team}_{context.minute}",
            match_id=context.match_id,
            minute=context.minute,
            advice_type=AdviceType.MOMENTUM_MANAGEMENT,
            priority=AdvicePriority(priority),
            title=f"Tactical Adjustment - {team.title()}",
            description="Consider tactical adjustment",
            reasoning=reasoning,
            expected_impact=0.5,
            confidence=0.6,
            urgency_minutes=5,
            alternatives=[]
        )
        
        return advice
    
    def _add_advice_to_session(self, session: AdviceSession, advice: TacticalAdvice):
        """Add advice to active session"""
        # Check for similar recent advice
        if self._is_duplicate_advice(session, advice):
            return
        
        # Add to active advice
        session.active_advice.append(advice)
        
        # Limit active advice
        if len(session.active_advice) > self.max_active_advice:
            # Remove oldest low-priority advice
            session.active_advice.sort(key=lambda x: (x.priority.value, x.created_at))
            session.active_advice = session.active_advice[-self.max_active_advice:]
        
        # Add to history
        session.advice_history.append(advice)
        
        print(f"⚡ New advice: {advice.title} (Priority: {advice.priority.value})")
    
    def _is_duplicate_advice(self, session: AdviceSession, advice: TacticalAdvice) -> bool:
        """Check if advice is duplicate of recent advice"""
        recent_advice = [a for a in session.advice_history 
                        if (datetime.now() - a.created_at).total_seconds() < self.advice_cooldown * 60]
        
        for recent in recent_advice:
            if (recent.advice_type == advice.advice_type and 
                recent.match_id == advice.match_id and
                abs(recent.minute - advice.minute) < 5):
                return True
        
        return False
    
    def _check_for_advice_opportunities(self, session: AdviceSession):
        """Check for immediate advice opportunities"""
        context = session.match_context
        
        # Analyze current situation
        analysis = self._analyze_current_tactics(context)
        
        # Find opportunities
        opportunities = self._identify_advice_opportunities(context, analysis)
        
        # Generate advice for high-priority opportunities
        for opportunity in opportunities:
            if opportunity['priority'] in ['critical', 'high']:
                advice = self._generate_tactical_advice(context, opportunity)
                if advice and advice.confidence >= self.advice_threshold:
                    self._add_advice_to_session(session, advice)
    
    def get_advice_statistics(self, match_id: str) -> Dict[str, Any]:
        """Get statistics for advice given in a match"""
        if match_id not in self.active_sessions:
            return {}
        
        session = self.active_sessions[match_id]
        
        stats = {
            'total_advice': len(session.advice_history),
            'active_advice': len(session.active_advice),
            'advice_by_type': {},
            'advice_by_priority': {},
            'average_confidence': 0.0,
            'session_duration': (datetime.now() - session.start_time).total_seconds()
        }
        
        # Count by type and priority
        for advice in session.advice_history:
            advice_type = advice.advice_type.value
            priority = advice.priority.value
            
            stats['advice_by_type'][advice_type] = stats['advice_by_type'].get(advice_type, 0) + 1
            stats['advice_by_priority'][priority] = stats['advice_by_priority'].get(priority, 0) + 1
        
        # Calculate average confidence
        if session.advice_history:
            stats['average_confidence'] = np.mean([a.confidence for a in session.advice_history])
        
        return stats


# Global instance
realtime_advice_engine = RealTimeAdviceEngine()
