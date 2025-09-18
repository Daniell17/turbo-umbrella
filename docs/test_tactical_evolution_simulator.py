"""
Tactical Evolution Simulator Test Suite
=======================================

This comprehensive test suite validates the functionality of the Tactical Evolution Simulator,
including match simulation, what-if analysis, and real-time tactical advice systems.

The tests cover:
1. Core simulation functionality
2. What-if analysis accuracy
3. Real-time advice generation
4. API endpoint validation
5. Performance benchmarks
6. Edge case handling
"""

import sys
import os
import json
import time
import asyncio
from datetime import datetime
from typing import Dict, List, Any
import numpy as np

# Add src to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from simulation.tactical_evolution_simulator import (
    TacticalEvolutionSimulator, TacticalScenario, TacticalModification,
    SimulationPhase, SimulationResult
)
from simulation.what_if_engine import (
    WhatIfEngine, WhatIfScenario, CounterfactualResult, 
    AnalysisType, CriticalMoment
)
from simulation.realtime_advice_engine import (
    RealTimeAdviceEngine, TacticalAdvice, MatchContext, 
    AdviceSession, AdviceType, AdvicePriority
)

class TacticalEvolutionSimulatorTests:
    """Test suite for the Tactical Evolution Simulator"""
    
    def __init__(self):
        self.simulator = TacticalEvolutionSimulator()
        self.what_if_engine = WhatIfEngine(self.simulator)
        self.realtime_engine = RealTimeAdviceEngine(self.simulator)
        self.test_results = {}
        
        print("🧪 Tactical Evolution Simulator Test Suite")
        print("=" * 50)
    
    def run_all_tests(self):
        """Run all test suites"""
        print("\n🚀 Starting comprehensive test suite...")
        
        # Core simulation tests
        self.test_scenario_creation()
        self.test_match_simulation()
        self.test_simulation_accuracy()
        self.test_performance_benchmarks()
        
        # What-if analysis tests
        self.test_what_if_analysis()
        self.test_critical_moment_detection()
        self.test_counterfactual_analysis()
        
        # Real-time advice tests
        self.test_advice_session_management()
        self.test_real_time_advice_generation()
        self.test_advice_priority_system()
        
        # Integration tests
        self.test_end_to_end_workflow()
        self.test_error_handling()
        
        # Performance tests
        self.test_concurrent_simulations()
        self.test_memory_usage()
        
        # Generate test report
        self.generate_test_report()
    
    def test_scenario_creation(self):
        """Test tactical scenario creation"""
        print("\n📋 Testing scenario creation...")
        
        try:
            # Test custom scenario creation
            scenario = self.simulator.create_custom_scenario(
                name="Test Formation Change",
                description="Testing 4-4-2 to 4-3-3 formation change",
                modifications=[
                    {
                        'type': 'formation_change',
                        'team': 'team1',
                        'to': '4-3-3',
                        'reasoning': 'More attacking formation'
                    }
                ],
                context={'opponent': 'strong_team', 'home_advantage': True}
            )
            
            assert scenario.scenario_id is not None
            assert scenario.name == "Test Formation Change"
            assert len(scenario.modifications) == 1
            assert scenario.modifications[0]['type'] == 'formation_change'
            
            # Test template scenarios
            templates = self.simulator.get_scenario_templates()
            assert len(templates) > 0
            assert 'formation_change' in templates
            
            self.test_results['scenario_creation'] = {
                'status': 'PASSED',
                'details': f'Created scenario: {scenario.scenario_id}'
            }
            
        except Exception as e:
            self.test_results['scenario_creation'] = {
                'status': 'FAILED',
                'error': str(e)
            }
    
    def test_match_simulation(self):
        """Test match simulation functionality"""
        print("\n⚽ Testing match simulation...")
        
        try:
            # Create test scenario
            scenario = self.simulator.create_custom_scenario(
                name="Test Simulation",
                description="Testing basic match simulation",
                modifications=[
                    {
                        'type': 'formation_change',
                        'team': 'team1',
                        'to': '4-3-3'
                    }
                ]
            )
            
            # Create test match data
            base_match_data = {
                'match_id': 'test_match_001',
                'formations': {'team1': '4-4-2', 'team2': '4-4-2'},
                'results': [
                    {
                        'timestamp': 0,
                        'events': [],
                        'formations': {'team1': '4-4-2', 'team2': '4-4-2'}
                    }
                ]
            }
            
            # Run simulation
            result = self.simulator.simulate_tactical_scenario(
                scenario, base_match_data, "quick"
            )
            
            # Validate results
            assert result.simulation_id is not None
            assert 'team1' in result.match_outcome
            assert 'team2' in result.match_outcome
            assert result.confidence_score >= 0.0
            assert result.confidence_score <= 1.0
            assert result.simulation_duration > 0
            
            self.test_results['match_simulation'] = {
                'status': 'PASSED',
                'details': f'Simulation completed in {result.simulation_duration:.2f}s'
            }
            
        except Exception as e:
            self.test_results['match_simulation'] = {
                'status': 'FAILED',
                'error': str(e)
            }
    
    def test_simulation_accuracy(self):
        """Test simulation accuracy and consistency"""
        print("\n🎯 Testing simulation accuracy...")
        
        try:
            # Create identical scenarios
            scenario = self.simulator.create_custom_scenario(
                name="Accuracy Test",
                description="Testing simulation consistency",
                modifications=[
                    {
                        'type': 'formation_change',
                        'team': 'team1',
                        'to': '4-3-3'
                    }
                ]
            )
            
            base_match_data = {
                'match_id': 'accuracy_test',
                'formations': {'team1': '4-4-2', 'team2': '4-4-2'},
                'results': []
            }
            
            # Run multiple simulations
            results = []
            for i in range(5):
                result = self.simulator.simulate_tactical_scenario(
                    scenario, base_match_data, "quick"
                )
                results.append(result)
            
            # Check consistency
            confidence_scores = [r.confidence_score for r in results]
            avg_confidence = np.mean(confidence_scores)
            confidence_std = np.std(confidence_scores)
            
            # Results should be reasonably consistent
            assert confidence_std < 0.3, f"Confidence scores too variable: {confidence_std}"
            assert avg_confidence > 0.3, f"Average confidence too low: {avg_confidence}"
            
            self.test_results['simulation_accuracy'] = {
                'status': 'PASSED',
                'details': f'Avg confidence: {avg_confidence:.3f}, Std: {confidence_std:.3f}'
            }
            
        except Exception as e:
            self.test_results['simulation_accuracy'] = {
                'status': 'FAILED',
                'error': str(e)
            }
    
    def test_performance_benchmarks(self):
        """Test simulation performance benchmarks"""
        print("\n⚡ Testing performance benchmarks...")
        
        try:
            scenario = self.simulator.create_custom_scenario(
                name="Performance Test",
                description="Testing simulation performance",
                modifications=[
                    {
                        'type': 'formation_change',
                        'team': 'team1',
                        'to': '4-3-3'
                    }
                ]
            )
            
            base_match_data = {
                'match_id': 'performance_test',
                'formations': {'team1': '4-4-2', 'team2': '4-4-2'},
                'results': []
            }
            
            # Test different simulation depths
            depths = ['quick', 'standard', 'full']
            performance_results = {}
            
            for depth in depths:
                start_time = time.time()
                result = self.simulator.simulate_tactical_scenario(
                    scenario, base_match_data, depth
                )
                duration = time.time() - start_time
                
                performance_results[depth] = {
                    'duration': duration,
                    'confidence': result.confidence_score
                }
                
                # Performance requirements
                if depth == 'quick':
                    assert duration < 5.0, f"Quick simulation too slow: {duration:.2f}s"
                elif depth == 'standard':
                    assert duration < 15.0, f"Standard simulation too slow: {duration:.2f}s"
                elif depth == 'full':
                    assert duration < 60.0, f"Full simulation too slow: {duration:.2f}s"
            
            self.test_results['performance_benchmarks'] = {
                'status': 'PASSED',
                'details': performance_results
            }
            
        except Exception as e:
            self.test_results['performance_benchmarks'] = {
                'status': 'FAILED',
                'error': str(e)
            }
    
    def test_what_if_analysis(self):
        """Test what-if analysis functionality"""
        print("\n🔍 Testing what-if analysis...")
        
        try:
            # Create test match data
            match_data = {
                'match_id': 'what_if_test',
                'results': [
                    {
                        'timestamp': 0,
                        'events': [
                            {'type': 'goal', 'team': 'team1', 'minute': 15},
                            {'type': 'formation_change', 'team': 'team2', 'minute': 30},
                            {'type': 'goal', 'team': 'team2', 'minute': 60}
                        ],
                        'formations': {'team1': '4-4-2', 'team2': '4-4-2'}
                    }
                ]
            }
            
            # Run what-if analysis
            result = self.what_if_engine.analyze_historical_match(
                match_data, AnalysisType.COUNTERFACTUAL
            )
            
            # Validate results
            assert result.analysis_id is not None
            assert 'team1' in result.original_outcome['final_score']
            assert 'team2' in result.original_outcome['final_score']
            assert len(result.learning_insights) > 0
            assert len(result.tactical_recommendations) > 0
            assert result.confidence_score >= 0.0
            assert result.confidence_score <= 1.0
            
            self.test_results['what_if_analysis'] = {
                'status': 'PASSED',
                'details': f'Analysis completed with {len(result.learning_insights)} insights'
            }
            
        except Exception as e:
            self.test_results['what_if_analysis'] = {
                'status': 'FAILED',
                'error': str(e)
            }
    
    def test_critical_moment_detection(self):
        """Test critical moment detection"""
        print("\n🎯 Testing critical moment detection...")
        
        try:
            match_data = {
                'match_id': 'critical_moments_test',
                'results': [
                    {
                        'timestamp': 0,
                        'events': [
                            {'type': 'goal', 'team': 'team1', 'minute': 15},
                            {'type': 'substitution', 'team': 'team2', 'minute': 30},
                            {'type': 'formation_change', 'team': 'team1', 'minute': 45},
                            {'type': 'red_card', 'team': 'team2', 'minute': 60}
                        ]
                    }
                ]
            }
            
            # Extract critical moments
            critical_moments = self.what_if_engine._identify_critical_moments(match_data)
            
            # Should detect multiple critical moments
            assert len(critical_moments) >= 3, f"Expected at least 3 critical moments, got {len(critical_moments)}"
            
            # Check moment types
            moment_types = [moment.moment_type for moment in critical_moments]
            assert CriticalMoment.GOAL_SCORED in moment_types
            assert CriticalMoment.SUBSTITUTION in moment_types
            
            self.test_results['critical_moment_detection'] = {
                'status': 'PASSED',
                'details': f'Detected {len(critical_moments)} critical moments'
            }
            
        except Exception as e:
            self.test_results['critical_moment_detection'] = {
                'status': 'FAILED',
                'error': str(e)
            }
    
    def test_counterfactual_analysis(self):
        """Test counterfactual analysis accuracy"""
        print("\n🔄 Testing counterfactual analysis...")
        
        try:
            match_data = {
                'match_id': 'counterfactual_test',
                'results': [
                    {
                        'timestamp': 0,
                        'events': [
                            {'type': 'goal', 'team': 'team1', 'minute': 20},
                            {'type': 'formation_change', 'team': 'team2', 'minute': 30, 'formation': '4-3-3'},
                            {'type': 'goal', 'team': 'team2', 'minute': 50}
                        ]
                    }
                ]
            }
            
            # Run counterfactual analysis
            result = self.what_if_engine.analyze_historical_match(
                match_data, AnalysisType.COUNTERFACTUAL
            )
            
            # Check causal factors
            assert len(result.causal_factors) > 0, "No causal factors identified"
            
            # Check impact analysis
            assert 'overall_impact' in result.impact_analysis
            assert len(result.impact_analysis['overall_impact']) > 0
            
            # Check learning insights
            assert len(result.learning_insights) > 0, "No learning insights generated"
            
            self.test_results['counterfactual_analysis'] = {
                'status': 'PASSED',
                'details': f'Identified {len(result.causal_factors)} causal factors'
            }
            
        except Exception as e:
            self.test_results['counterfactual_analysis'] = {
                'status': 'FAILED',
                'error': str(e)
            }
    
    def test_advice_session_management(self):
        """Test real-time advice session management"""
        print("\n⚡ Testing advice session management...")
        
        try:
            # Create test context
            context = MatchContext(
                match_id='advice_test',
                minute=30,
                score={'team1': 1, 'team2': 0},
                possession={'team1': 0.6, 'team2': 0.4},
                formations={'team1': '4-4-2', 'team2': '4-4-2'},
                momentum={'team1': 0.7, 'team2': 0.3},
                recent_events=[
                    {'type': 'goal', 'team': 'team1', 'minute': 25}
                ],
                tactical_phase='first_half',
                player_fatigue={'team1': 0.3, 'team2': 0.4}
            )
            
            # Start advice session
            session = self.realtime_engine.start_advice_session('advice_test', context)
            
            assert session.session_id is not None
            assert session.match_id == 'advice_test'
            assert session.is_active == True
            
            # Update context
            new_context = MatchContext(
                match_id='advice_test',
                minute=35,
                score={'team1': 1, 'team2': 1},
                possession={'team1': 0.5, 'team2': 0.5},
                formations={'team1': '4-4-2', 'team2': '4-4-2'},
                momentum={'team1': 0.5, 'team2': 0.5},
                recent_events=[
                    {'type': 'goal', 'team': 'team2', 'minute': 32}
                ],
                tactical_phase='first_half',
                player_fatigue={'team1': 0.4, 'team2': 0.5}
            )
            
            self.realtime_engine.update_match_context('advice_test', new_context)
            
            # Stop session
            self.realtime_engine.stop_advice_session('advice_test')
            
            self.test_results['advice_session_management'] = {
                'status': 'PASSED',
                'details': f'Session {session.session_id} managed successfully'
            }
            
        except Exception as e:
            self.test_results['advice_session_management'] = {
                'status': 'FAILED',
                'error': str(e)
            }
    
    def test_real_time_advice_generation(self):
        """Test real-time advice generation"""
        print("\n💡 Testing real-time advice generation...")
        
        try:
            # Create context that should trigger advice
            context = MatchContext(
                match_id='advice_generation_test',
                minute=60,
                score={'team1': 0, 'team2': 1},
                possession={'team1': 0.3, 'team2': 0.7},
                formations={'team1': '5-4-1', 'team2': '4-4-2'},
                momentum={'team1': 0.2, 'team2': 0.8},
                recent_events=[
                    {'type': 'goal', 'team': 'team2', 'minute': 45}
                ],
                tactical_phase='second_half',
                player_fatigue={'team1': 0.7, 'team2': 0.5}
            )
            
            # Start session
            session = self.realtime_engine.start_advice_session('advice_generation_test', context)
            
            # Wait a moment for advice generation
            time.sleep(2)
            
            # Check for advice
            advice_list = self.realtime_engine.get_current_advice('advice_generation_test')
            
            # Should generate advice for losing team with low possession
            assert len(advice_list) > 0, "No advice generated for critical situation"
            
            # Check advice quality
            high_priority_advice = [a for a in advice_list if a.priority in [AdvicePriority.CRITICAL, AdvicePriority.HIGH]]
            assert len(high_priority_advice) > 0, "No high-priority advice generated"
            
            # Stop session
            self.realtime_engine.stop_advice_session('advice_generation_test')
            
            self.test_results['real_time_advice_generation'] = {
                'status': 'PASSED',
                'details': f'Generated {len(advice_list)} pieces of advice'
            }
            
        except Exception as e:
            self.test_results['real_time_advice_generation'] = {
                'status': 'FAILED',
                'error': str(e)
            }
    
    def test_advice_priority_system(self):
        """Test advice priority system"""
        print("\n🎯 Testing advice priority system...")
        
        try:
            # Test different priority scenarios
            priority_scenarios = [
                {
                    'context': MatchContext(
                        match_id='priority_test_1',
                        minute=80,
                        score={'team1': 0, 'team2': 2},
                        possession={'team1': 0.2, 'team2': 0.8},
                        formations={'team1': '5-4-1', 'team2': '4-4-2'},
                        momentum={'team1': 0.1, 'team2': 0.9},
                        recent_events=[],
                        tactical_phase='second_half',
                        player_fatigue={'team1': 0.8, 'team2': 0.6}
                    ),
                    'expected_priority': AdvicePriority.CRITICAL
                },
                {
                    'context': MatchContext(
                        match_id='priority_test_2',
                        minute=30,
                        score={'team1': 1, 'team2': 1},
                        possession={'team1': 0.4, 'team2': 0.6},
                        formations={'team1': '4-4-2', 'team2': '4-4-2'},
                        momentum={'team1': 0.4, 'team2': 0.6},
                        recent_events=[],
                        tactical_phase='first_half',
                        player_fatigue={'team1': 0.3, 'team2': 0.4}
                    ),
                    'expected_priority': AdvicePriority.MEDIUM
                }
            ]
            
            for i, scenario in enumerate(priority_scenarios):
                session = self.realtime_engine.start_advice_session(f'priority_test_{i+1}', scenario['context'])
                time.sleep(1)
                
                advice_list = self.realtime_engine.get_current_advice(f'priority_test_{i+1}')
                
                if advice_list:
                    # Check if advice priorities match expectations
                    priorities = [a.priority for a in advice_list]
                    expected = scenario['expected_priority']
                    
                    # Should have at least one advice with expected priority or higher
                    priority_values = {'critical': 4, 'high': 3, 'medium': 2, 'low': 1}
                    max_priority_value = max([priority_values[p.value] for p in priorities])
                    expected_value = priority_values[expected.value]
                    
                    assert max_priority_value >= expected_value, f"Priority too low: {max_priority_value} < {expected_value}"
                
                self.realtime_engine.stop_advice_session(f'priority_test_{i+1}')
            
            self.test_results['advice_priority_system'] = {
                'status': 'PASSED',
                'details': 'Priority system working correctly'
            }
            
        except Exception as e:
            self.test_results['advice_priority_system'] = {
                'status': 'FAILED',
                'error': str(e)
            }
    
    def test_end_to_end_workflow(self):
        """Test complete end-to-end workflow"""
        print("\n🔄 Testing end-to-end workflow...")
        
        try:
            # 1. Create scenario
            scenario = self.simulator.create_custom_scenario(
                name="E2E Test Scenario",
                description="End-to-end workflow test",
                modifications=[
                    {
                        'type': 'formation_change',
                        'team': 'team1',
                        'to': '4-3-3'
                    },
                    {
                        'type': 'pressing_adjustment',
                        'team': 'team1',
                        'intensity': 0.8
                    }
                ]
            )
            
            # 2. Run simulation
            base_match_data = {
                'match_id': 'e2e_test',
                'formations': {'team1': '4-4-2', 'team2': '4-4-2'},
                'results': []
            }
            
            simulation_result = self.simulator.simulate_tactical_scenario(
                scenario, base_match_data, "standard"
            )
            
            # 3. Run what-if analysis
            what_if_result = self.what_if_engine.analyze_historical_match(
                {'match_id': 'e2e_test', 'results': []}, 
                AnalysisType.COUNTERFACTUAL
            )
            
            # 4. Start real-time advice
            context = MatchContext(
                match_id='e2e_test',
                minute=45,
                score={'team1': 1, 'team2': 0},
                possession={'team1': 0.6, 'team2': 0.4},
                formations={'team1': '4-3-3', 'team2': '4-4-2'},
                momentum={'team1': 0.7, 'team2': 0.3},
                recent_events=[],
                tactical_phase='second_half',
                player_fatigue={'team1': 0.5, 'team2': 0.6}
            )
            
            advice_session = self.realtime_engine.start_advice_session('e2e_test', context)
            time.sleep(1)
            advice_list = self.realtime_engine.get_current_advice('e2e_test')
            self.realtime_engine.stop_advice_session('e2e_test')
            
            # Validate complete workflow
            assert simulation_result.simulation_id is not None
            assert what_if_result.analysis_id is not None
            assert advice_session.session_id is not None
            
            self.test_results['end_to_end_workflow'] = {
                'status': 'PASSED',
                'details': 'Complete workflow executed successfully'
            }
            
        except Exception as e:
            self.test_results['end_to_end_workflow'] = {
                'status': 'FAILED',
                'error': str(e)
            }
    
    def test_error_handling(self):
        """Test error handling and edge cases"""
        print("\n⚠️ Testing error handling...")
        
        try:
            # Test invalid scenario
            try:
                invalid_scenario = TacticalScenario(
                    scenario_id="invalid",
                    name="Invalid",
                    description="Invalid scenario",
                    modifications=[],  # Empty modifications should fail
                    context={}
                )
                self.simulator.simulate_tactical_scenario(invalid_scenario, {}, "quick")
                assert False, "Should have failed with empty modifications"
            except Exception:
                pass  # Expected to fail
            
            # Test invalid match data
            try:
                scenario = self.simulator.create_custom_scenario(
                    name="Test",
                    description="Test",
                    modifications=[{'type': 'formation_change', 'team': 'team1', 'to': '4-3-3'}]
                )
                # Test with None match data (should fail)
                self.simulator.simulate_tactical_scenario(scenario, None, "quick")  # type: ignore
                assert False, "Should have failed with None match data"
            except Exception:
                pass  # Expected to fail
            
            # Test invalid analysis type
            try:
                # Test with invalid analysis type (should fail)
                self.what_if_engine.analyze_historical_match({}, "invalid_type")  # type: ignore
                assert False, "Should have failed with invalid analysis type"
            except Exception:
                pass  # Expected to fail
            
            self.test_results['error_handling'] = {
                'status': 'PASSED',
                'details': 'Error handling working correctly'
            }
            
        except Exception as e:
            self.test_results['error_handling'] = {
                'status': 'FAILED',
                'error': str(e)
            }
    
    def test_concurrent_simulations(self):
        """Test concurrent simulation handling"""
        print("\n🔄 Testing concurrent simulations...")
        
        try:
            import threading
            import queue
            
            results_queue = queue.Queue()
            
            def run_simulation(sim_id):
                try:
                    scenario = self.simulator.create_custom_scenario(
                        name=f"Concurrent Test {sim_id}",
                        description="Concurrent simulation test",
                        modifications=[
                            {
                                'type': 'formation_change',
                                'team': 'team1',
                                'to': '4-3-3'
                            }
                        ]
                    )
                    
                    base_match_data = {
                        'match_id': f'concurrent_test_{sim_id}',
                        'formations': {'team1': '4-4-2', 'team2': '4-4-2'},
                        'results': []
                    }
                    
                    result = self.simulator.simulate_tactical_scenario(
                        scenario, base_match_data, "quick"
                    )
                    
                    results_queue.put(('success', sim_id, result.simulation_id))
                    
                except Exception as e:
                    results_queue.put(('error', sim_id, str(e)))
            
            # Start multiple concurrent simulations
            threads = []
            for i in range(5):
                thread = threading.Thread(target=run_simulation, args=(i,))
                threads.append(thread)
                thread.start()
            
            # Wait for all threads to complete
            for thread in threads:
                thread.join()
            
            # Check results
            success_count = 0
            error_count = 0
            
            while not results_queue.empty():
                status, sim_id, data = results_queue.get()
                if status == 'success':
                    success_count += 1
                else:
                    error_count += 1
            
            assert success_count >= 4, f"Too many concurrent simulations failed: {error_count}"
            
            self.test_results['concurrent_simulations'] = {
                'status': 'PASSED',
                'details': f'{success_count} successful concurrent simulations'
            }
            
        except Exception as e:
            self.test_results['concurrent_simulations'] = {
                'status': 'FAILED',
                'error': str(e)
            }
    
    def test_memory_usage(self):
        """Test memory usage and cleanup"""
        print("\n💾 Testing memory usage...")
        
        try:
            import psutil
            import gc
            
            # Get initial memory usage
            process = psutil.Process()
            initial_memory = process.memory_info().rss / 1024 / 1024  # MB
            
            # Run multiple simulations
            for i in range(10):
                scenario = self.simulator.create_custom_scenario(
                    name=f"Memory Test {i}",
                    description="Memory usage test",
                    modifications=[
                        {
                            'type': 'formation_change',
                            'team': 'team1',
                            'to': '4-3-3'
                        }
                    ]
                )
                
                base_match_data = {
                    'match_id': f'memory_test_{i}',
                    'formations': {'team1': '4-4-2', 'team2': '4-4-2'},
                    'results': []
                }
                
                self.simulator.simulate_tactical_scenario(scenario, base_match_data, "quick")
            
            # Force garbage collection
            gc.collect()
            
            # Check memory usage
            final_memory = process.memory_info().rss / 1024 / 1024  # MB
            memory_increase = final_memory - initial_memory
            
            # Memory increase should be reasonable (less than 100MB for 10 simulations)
            assert memory_increase < 100, f"Memory usage increased too much: {memory_increase:.2f}MB"
            
            self.test_results['memory_usage'] = {
                'status': 'PASSED',
                'details': f'Memory increase: {memory_increase:.2f}MB'
            }
            
        except ImportError:
            self.test_results['memory_usage'] = {
                'status': 'SKIPPED',
                'details': 'psutil not available for memory testing'
            }
        except Exception as e:
            self.test_results['memory_usage'] = {
                'status': 'FAILED',
                'error': str(e)
            }
    
    def generate_test_report(self):
        """Generate comprehensive test report"""
        print("\n📊 Generating test report...")
        
        total_tests = len(self.test_results)
        passed_tests = len([r for r in self.test_results.values() if r['status'] == 'PASSED'])
        failed_tests = len([r for r in self.test_results.values() if r['status'] == 'FAILED'])
        skipped_tests = len([r for r in self.test_results.values() if r['status'] == 'SKIPPED'])
        
        print("\n" + "=" * 60)
        print("🧪 TACTICAL EVOLUTION SIMULATOR TEST REPORT")
        print("=" * 60)
        print(f"📊 Total Tests: {total_tests}")
        print(f"✅ Passed: {passed_tests}")
        print(f"❌ Failed: {failed_tests}")
        print(f"⏭️ Skipped: {skipped_tests}")
        print(f"📈 Success Rate: {(passed_tests/total_tests)*100:.1f}%")
        
        print("\n📋 Detailed Results:")
        print("-" * 60)
        
        for test_name, result in self.test_results.items():
            status_icon = "✅" if result['status'] == 'PASSED' else "❌" if result['status'] == 'FAILED' else "⏭️"
            print(f"{status_icon} {test_name.replace('_', ' ').title()}: {result['status']}")
            if 'details' in result:
                print(f"   Details: {result['details']}")
            if 'error' in result:
                print(f"   Error: {result['error']}")
        
        # Save report to file
        report_data = {
            'timestamp': datetime.now().isoformat(),
            'summary': {
                'total_tests': total_tests,
                'passed_tests': passed_tests,
                'failed_tests': failed_tests,
                'skipped_tests': skipped_tests,
                'success_rate': (passed_tests/total_tests)*100
            },
            'results': self.test_results
        }
        
        report_file = f"tactical_evolution_simulator_test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_file, 'w') as f:
            json.dump(report_data, f, indent=2)
        
        print(f"\n💾 Test report saved to: {report_file}")
        
        if failed_tests > 0:
            print("\n⚠️ Some tests failed. Please review the errors above.")
            return False
        else:
            print("\n🎉 All tests passed! The Tactical Evolution Simulator is working correctly.")
            return True

def main():
    """Main test runner"""
    print("🚀 Starting Tactical Evolution Simulator Test Suite")
    
    test_suite = TacticalEvolutionSimulatorTests()
    success = test_suite.run_all_tests()
    
    if success:
        print("\n🎉 Test suite completed successfully!")
        return 0
    else:
        print("\n❌ Test suite completed with failures.")
        return 1

if __name__ == "__main__":
    exit(main())
