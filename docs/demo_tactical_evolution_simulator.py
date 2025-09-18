"""
Tactical Evolution Simulator Demo
=================================

This demonstration script showcases the key features of the Tactical Evolution Simulator,
including match simulation, what-if analysis, and real-time tactical advice.

Run this script to see the simulator in action!
"""

import sys
import os
import time
from datetime import datetime

# Add src to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from simulation.tactical_evolution_simulator import (
    TacticalEvolutionSimulator, 
    SimulationPhase, SimulationResult
)
from simulation.what_if_engine import (
    WhatIfEngine, 
    AnalysisType
)
from simulation.realtime_advice_engine import (
    RealTimeAdviceEngine, MatchContext, 
)

def print_header(title):
    """Print a formatted header"""
    print("\n" + "=" * 60)
    print(f"🎮 {title}")
    print("=" * 60)

def print_section(title):
    """Print a formatted section header"""
    print(f"\n📋 {title}")
    print("-" * 40)

def demo_scenario_creation():
    """Demonstrate tactical scenario creation"""
    print_section("Creating Tactical Scenarios")
    
    simulator = TacticalEvolutionSimulator()
    
    # Create a formation change scenario
    formation_scenario = simulator.create_custom_scenario(
        name="Attacking Formation Change",
        description="Switch from 4-4-2 to 4-3-3 for more attacking play",
        modifications=[
            {
                'type': 'formation_change',
                'team': 'team1',
                'to': '4-3-3',
                'reasoning': 'More attacking formation with wingers'
            }
        ],
        context={'opponent': 'defensive_team', 'home_advantage': True}
    )
    
    print(f"✅ Created scenario: {formation_scenario.name}")
    print(f"   ID: {formation_scenario.scenario_id}")
    print(f"   Modifications: {len(formation_scenario.modifications)}")
    
    # Create a pressing adjustment scenario
    pressing_scenario = simulator.create_custom_scenario(
        name="High Pressing Strategy",
        description="Increase pressing intensity to win ball back quickly",
        modifications=[
            {
                'type': 'pressing_adjustment',
                'team': 'team1',
                'intensity': 0.8,
                'triggers': ['high', 'midfield'],
                'reasoning': 'High pressure to disrupt opponent build-up'
            }
        ]
    )
    
    print(f"✅ Created scenario: {pressing_scenario.name}")
    print(f"   ID: {pressing_scenario.scenario_id}")
    
    templates = simulator.get_scenario_templates()
    print(f"\n📚 Available templates: {len(templates)}")
    for template_name in templates.keys():
        print(f"   - {template_name}")
    
    return formation_scenario, pressing_scenario

def demo_match_simulation():
    """Demonstrate match simulation"""
    print_section("Match Simulation")
    
    simulator = TacticalEvolutionSimulator()
    
    # Create test scenario
    scenario = simulator.create_custom_scenario(
        name="Demo Simulation",
        description="Demonstration of match simulation",
        modifications=[
            {
                'type': 'formation_change',
                'team': 'team1',
                'to': '4-3-3'
            },
            {
                'type': 'pressing_adjustment',
                'team': 'team1',
                'intensity': 0.7
            }
        ]
    )
    
    # Create base match data
    base_match_data = {
        'match_id': 'demo_match',
        'formations': {'team1': '4-4-2', 'team2': '4-4-2'},
        'results': [
            {
                'timestamp': 0,
                'events': [],
                'formations': {'team1': '4-4-2', 'team2': '4-4-2'}
            }
        ]
    }
    
    print("🏃 Running simulation...")
    start_time = time.time()
    
    # Run simulation
    result = simulator.simulate_tactical_scenario(
        scenario, base_match_data, "standard"
    )
    
    duration = time.time() - start_time
    
    print(f"✅ Simulation completed in {duration:.2f}s")
    print(f"   Simulation ID: {result.simulation_id}")
    print(f"   Final Score: {result.match_outcome}")
    print(f"   Confidence: {result.confidence_score:.2f}")
    print(f"   Key Moments: {len(result.key_moments)}")
    
    # Show tactical effectiveness
    print(f"\n📊 Tactical Effectiveness:")
    for mod_type, effectiveness in result.tactical_effectiveness.items():
        print(f"   {mod_type}: {effectiveness:.2f}")
    
    return result

def demo_what_if_analysis():
    """Demonstrate what-if analysis"""
    print_section("What-If Analysis")
    
    simulator = TacticalEvolutionSimulator()
    what_if_engine = WhatIfEngine(simulator)
    
    # Create historical match data
    match_data = {
        'match_id': 'demo_historical_match',
        'results': [
            {
                'timestamp': 0,
                'events': [
                    {'type': 'goal', 'team': 'team1', 'minute': 15, 'scorer': 'team1_player_9'},
                    {'type': 'formation_change', 'team': 'team2', 'minute': 30, 'formation': '4-3-3'},
                    {'type': 'substitution', 'team': 'team2', 'minute': 45, 'player_out': 'midfielder', 'player_in': 'attacker'},
                    {'type': 'goal', 'team': 'team2', 'minute': 60, 'scorer': 'team2_player_11'},
                    {'type': 'missed_chance', 'team': 'team1', 'minute': 75},
                    {'type': 'goal', 'team': 'team2', 'minute': 85, 'scorer': 'team2_player_7'}
                ],
                'formations': {'team1': '4-4-2', 'team2': '4-4-2'}
            }
        ]
    }
    
    print("🔍 Analyzing historical match...")
    start_time = time.time()
    
    # Run what-if analysis
    analysis = what_if_engine.analyze_historical_match(
        match_data, AnalysisType.COUNTERFACTUAL
    )
    
    duration = time.time() - start_time
    
    print(f"✅ Analysis completed in {duration:.2f}s")
    print(f"   Analysis ID: {analysis.analysis_id}")
    print(f"   Original Score: {analysis.original_outcome['final_score']}")
    print(f"   Confidence: {analysis.confidence_score:.2f}")
    print(f"   Causal Factors: {len(analysis.causal_factors)}")
    
    # Show learning insights
    print(f"\n💡 Learning Insights:")
    for i, insight in enumerate(analysis.learning_insights[:3], 1):
        print(f"   {i}. {insight}")
    
    # Show tactical recommendations
    print(f"\n🎯 Tactical Recommendations:")
    for i, rec in enumerate(analysis.tactical_recommendations[:3], 1):
        print(f"   {i}. {rec}")
    
    return analysis

def demo_real_time_advice():
    """Demonstrate real-time tactical advice"""
    print_section("Real-Time Tactical Advice")
    
    simulator = TacticalEvolutionSimulator()
    realtime_engine = RealTimeAdviceEngine(simulator)
    
    # Create match context that should trigger advice
    context = MatchContext(
        match_id='demo_live_match',
        minute=60,
        score={'team1': 0, 'team2': 1},
        possession={'team1': 0.3, 'team2': 0.7},
        formations={'team1': '5-4-1', 'team2': '4-4-2'},
        momentum={'team1': 0.2, 'team2': 0.8},
        recent_events=[
            {'type': 'goal', 'team': 'team2', 'minute': 45},
            {'type': 'missed_chance', 'team': 'team1', 'minute': 55}
        ],
        tactical_phase='second_half',
        player_fatigue={'team1': 0.7, 'team2': 0.5}
    )
    
    print("⚡ Starting real-time advice session...")
    
    # Start advice session
    session = realtime_engine.start_advice_session('demo_live_match', context)
    print(f"✅ Session started: {session.session_id}")
    
    # Wait for advice generation
    print("⏳ Generating tactical advice...")
    time.sleep(2)
    
    # Get current advice
    advice_list = realtime_engine.get_current_advice('demo_live_match')
    
    if advice_list:
        print(f"💡 Generated {len(advice_list)} pieces of advice:")
        for i, advice in enumerate(advice_list, 1):
            priority_icon = {
                'critical': '🚨',
                'high': '⚠️',
                'medium': '💡',
                'low': '📝'
            }.get(advice.priority.value, '💡')
            
            print(f"\n   {priority_icon} {i}. {advice.title}")
            print(f"      Priority: {advice.priority.value.upper()}")
            print(f"      Description: {advice.description}")
            print(f"      Reasoning: {advice.reasoning}")
            print(f"      Confidence: {advice.confidence:.2f}")
            print(f"      Urgency: {advice.urgency_minutes} minutes")
            
            if advice.alternatives:
                print(f"      Alternatives: {len(advice.alternatives)} options")
    else:
        print("ℹ️ No advice generated for current situation")
    
    # Update context to trigger more advice
    print("\n🔄 Updating match context...")
    new_context = MatchContext(
        match_id='demo_live_match',
        minute=65,
        score={'team1': 0, 'team2': 2},
        possession={'team1': 0.2, 'team2': 0.8},
        formations={'team1': '5-4-1', 'team2': '4-4-2'},
        momentum={'team1': 0.1, 'team2': 0.9},
        recent_events=[
            {'type': 'goal', 'team': 'team2', 'minute': 62}
        ],
        tactical_phase='second_half',
        player_fatigue={'team1': 0.8, 'team2': 0.6}
    )
    
    realtime_engine.update_match_context('demo_live_match', new_context)
    time.sleep(1)
    
    # Get updated advice
    updated_advice = realtime_engine.get_current_advice('demo_live_match')
    print(f"💡 Updated advice count: {len(updated_advice)}")
    
    # Get advice statistics
    stats = realtime_engine.get_advice_statistics('demo_live_match')
    print(f"\n📊 Advice Statistics:")
    print(f"   Total advice: {stats.get('total_advice', 0)}")
    print(f"   Active advice: {stats.get('active_advice', 0)}")
    print(f"   Average confidence: {stats.get('average_confidence', 0):.2f}")
    
    # Stop session
    realtime_engine.stop_advice_session('demo_live_match')
    print("✅ Advice session stopped")
    
    return advice_list

def demo_scenario_comparison():
    """Demonstrate scenario comparison"""
    print_section("Scenario Comparison")
    
    simulator = TacticalEvolutionSimulator()
    
    # Create multiple scenarios
    scenarios = []
    scenario_names = [
        "Conservative Approach",
        "Balanced Strategy", 
        "Attacking Formation"
    ]
    
    scenario_configs = [
        {
            'modifications': [
                {'type': 'formation_change', 'team': 'team1', 'to': '5-4-1'},
                {'type': 'pressing_adjustment', 'team': 'team1', 'intensity': 0.3}
            ]
        },
        {
            'modifications': [
                {'type': 'formation_change', 'team': 'team1', 'to': '4-4-2'},
                {'type': 'pressing_adjustment', 'team': 'team1', 'intensity': 0.5}
            ]
        },
        {
            'modifications': [
                {'type': 'formation_change', 'team': 'team1', 'to': '4-3-3'},
                {'type': 'pressing_adjustment', 'team': 'team1', 'intensity': 0.8}
            ]
        }
    ]
    
    base_match_data = {
        'match_id': 'comparison_test',
        'formations': {'team1': '4-4-2', 'team2': '4-4-2'},
        'results': []
    }
    
    print("🏃 Running multiple simulations for comparison...")
    
    for i, (name, config) in enumerate(zip(scenario_names, scenario_configs)):
        scenario = simulator.create_custom_scenario(
            name=name,
            description=f"Testing {name.lower()}",
            modifications=config['modifications']
        )
        
        result = simulator.simulate_tactical_scenario(
            scenario, base_match_data, "quick"
        )
        
        scenarios.append(result)
        print(f"✅ {name}: Score {result.match_outcome}, Confidence {result.confidence_score:.2f}")
    
    # Compare scenarios
    scenario_ids = [s.simulation_id for s in scenarios]
    comparison = simulator.compare_scenarios(scenario_ids)
    
    print(f"\n📊 Scenario Comparison:")
    for comparison_id, comp_data in comparison.items():
        scenario1 = comp_data['scenario1']
        scenario2 = comp_data['scenario2']
        score_diff = comp_data['outcome_difference']
        
        print(f"\n   {scenario1} vs {scenario2}:")
        print(f"   Score difference: Team1 {score_diff['team1']:+d}, Team2 {score_diff['team2']:+d}")
        print(f"   Confidence difference: {comp_data['confidence_difference']:+.2f}")
    
    return scenarios, comparison

def demo_knowledge_base():
    """Demonstrate tactical knowledge base"""
    print_section("Tactical Knowledge Base")
    
    simulator = TacticalEvolutionSimulator()
    what_if_engine = WhatIfEngine(simulator)
    
    # Get knowledge base summary
    kb_summary = what_if_engine.get_knowledge_base_summary()
    
    print("📚 Knowledge Base Summary:")
    for category, data in kb_summary.items():
        if isinstance(data, dict):
            print(f"   {category}:")
            print(f"     Patterns: {data.get('patterns_count', 0)}")
            print(f"     Insights: {data.get('total_insights', 0)}")
        else:
            print(f"   {category}: {data}")
    
    # Show simulation history
    history = simulator.get_simulation_history()
    print(f"\n📈 Simulation History:")
    print(f"   Total simulations: {len(history)}")
    
    if history:
        recent_simulations = history[-3:]  # Last 3 simulations
        print(f"   Recent simulations:")
        for sim in recent_simulations:
            print(f"     - {sim.scenario.name}: {sim.match_outcome} (Confidence: {sim.confidence_score:.2f})")

def main():
    """Main demonstration function"""
    print_header("TACTICAL EVOLUTION SIMULATOR DEMO")
    print("🎮⚽ Revolutionary 'What-If' Engine for Football Tactics")
    print("\nThis demo showcases the key features of the Tactical Evolution Simulator:")
    print("• Match simulation with tactical modifications")
    print("• What-if analysis of historical matches")
    print("• Real-time tactical advice during matches")
    print("• Scenario comparison and tactical knowledge base")
    
    try:
        # Run demonstrations
        formation_scenario, pressing_scenario = demo_scenario_creation()
        simulation_result = demo_match_simulation()
        what_if_analysis = demo_what_if_analysis()
        real_time_advice = demo_real_time_advice()
        scenarios, comparison = demo_scenario_comparison()
        demo_knowledge_base()
        
        # Summary
        print_header("DEMO SUMMARY")
        print("🎉 Tactical Evolution Simulator Demo Completed Successfully!")
        print("\nKey Features Demonstrated:")
        print("✅ Tactical scenario creation and management")
        print("✅ Match simulation with tactical modifications")
        print("✅ What-if analysis of historical matches")
        print("✅ Real-time tactical advice generation")
        print("✅ Scenario comparison and analysis")
        print("✅ Tactical knowledge base integration")
        
        print(f"\n📊 Demo Statistics:")
        print(f"   Scenarios created: 2")
        print(f"   Simulations run: 4")
        print(f"   What-if analyses: 1")
        print(f"   Real-time advice pieces: {len(real_time_advice)}")
        print(f"   Scenario comparisons: {len(comparison)}")
        
        print(f"\n🚀 Ready to revolutionize your tactical approach!")
        print(f"   • Test strategies before implementing them")
        print(f"   • Get real-time tactical advice during matches")
        print(f"   • Learn from historical 'what-if' scenarios")
        print(f"   • Build comprehensive tactical knowledge")
        
    except Exception as e:
        print(f"\n❌ Demo failed with error: {e}")
        print("Please check your installation and try again.")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())
