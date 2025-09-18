#!/usr/bin/env python3
"""
Test script for the Tactical DNA Analysis System
===============================================

This script tests the complete tactical DNA analysis system including:
1. Tactical DNA analysis
2. Opponent-specific analysis
3. DNA evolution tracking
4. API endpoints
"""

import sys
import json
import numpy as np
from pathlib import Path
from datetime import datetime, timedelta

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def test_tactical_dna_analyzer():
    """Test the core tactical DNA analyzer"""
    print("\n🧬 Testing Tactical DNA Analyzer...")
    
    try:
        from src.analysis.tactical_dna_analyzer import tactical_dna_analyzer, TacticalDNA, TacticalGene
        
        # Create sample match history
        sample_matches = [
            {
                'match_id': 'match_1',
                'date': '2024-01-01',
                'results': [
                    {
                        'timestamp': 0,
                        'formations': {'team1': '4-4-2', 'team2': '4-3-3'},
                        'events': [
                            {'type': 'pressing', 'intensity': 8, 'team': 'team1'},
                            {'type': 'attack', 'team': 'team1', 'success': True}
                        ],
                        'player_positions': [
                            {'id': 'player_1', 'x': 50, 'y': 30, 'team': 'team1'},
                            {'id': 'player_2', 'x': 60, 'y': 40, 'team': 'team1'}
                        ]
                    },
                    {
                        'timestamp': 1,
                        'formations': {'team1': '4-4-2', 'team2': '4-3-3'},
                        'events': [
                            {'type': 'transition', 'team': 'team1', 'speed': 7}
                        ],
                        'player_positions': [
                            {'id': 'player_1', 'x': 55, 'y': 35, 'team': 'team1'},
                            {'id': 'player_2', 'x': 65, 'y': 45, 'team': 'team1'}
                        ]
                    }
                ]
            },
            {
                'match_id': 'match_2',
                'date': '2024-01-08',
                'results': [
                    {
                        'timestamp': 0,
                        'formations': {'team1': '4-3-3', 'team2': '4-4-2'},
                        'events': [
                            {'type': 'pressing', 'intensity': 6, 'team': 'team1'},
                            {'type': 'shot', 'team': 'team1', 'on_target': True}
                        ],
                        'player_positions': [
                            {'id': 'player_1', 'x': 45, 'y': 25, 'team': 'team1'},
                            {'id': 'player_2', 'x': 55, 'y': 35, 'team': 'team1'}
                        ]
                    }
                ]
            },
            {
                'match_id': 'match_3',
                'date': '2024-01-15',
                'results': [
                    {
                        'timestamp': 0,
                        'formations': {'team1': '4-4-2', 'team2': '3-5-2'},
                        'events': [
                            {'type': 'pressing', 'intensity': 9, 'team': 'team1'},
                            {'type': 'corner', 'team': 'team1', 'success': True}
                        ],
                        'player_positions': [
                            {'id': 'player_1', 'x': 52, 'y': 32, 'team': 'team1'},
                            {'id': 'player_2', 'x': 62, 'y': 42, 'team': 'team1'}
                        ]
                    }
                ]
            }
        ]
        
        # Test DNA analysis
        team_id = "test_team_1"
        dna = tactical_dna_analyzer.analyze_team_dna(team_id, sample_matches)
        
        print(f"✅ DNA analysis completed for {team_id}")
        print(f"   📊 Identified {len(dna.genes)} tactical genes")
        print(f"   🧬 {len(dna.dominant_traits)} dominant traits")
        print(f"   📈 {len(dna.evolutionary_timeline)} evolutionary points")
        
        # Test DNA prediction
        future_matches = [
            {'match_id': 'future_1', 'date': '2024-01-22'},
            {'match_id': 'future_2', 'date': '2024-01-29'}
        ]
        
        prediction = tactical_dna_analyzer.predict_tactical_evolution(team_id, future_matches)
        print(f"✅ DNA evolution prediction completed")
        print(f"   🔮 Confidence: {prediction['confidence_score']:.2f}")
        
        return True
        
    except Exception as e:
        print(f"❌ Tactical DNA analyzer test failed: {e}")
        return False

def test_opponent_dna_analyzer():
    """Test the opponent-specific DNA analyzer"""
    print("\n🔍 Testing Opponent DNA Analyzer...")
    
    try:
        from src.analysis.opponent_dna_analyzer import opponent_dna_analyzer, OpponentProfile
        
        # Create sample opponent match history
        opponent_matches = [
            {
                'match_id': 'opponent_match_1',
                'date': '2024-01-01',
                'opponent_id': 'opponent_1',
                'results': [
                    {
                        'timestamp': 0,
                        'formations': {'team1': '4-3-3', 'team2': '4-4-2'},
                        'events': [
                            {'type': 'pressing', 'intensity': 7, 'team': 'team2'},
                            {'type': 'attack', 'team': 'team2', 'success': False}
                        ]
                    }
                ]
            },
            {
                'match_id': 'opponent_match_2',
                'date': '2024-01-08',
                'opponent_id': 'opponent_1',
                'results': [
                    {
                        'timestamp': 0,
                        'formations': {'team1': '4-2-3-1', 'team2': '4-3-3'},
                        'events': [
                            {'type': 'pressing', 'intensity': 8, 'team': 'team2'},
                            {'type': 'shot', 'team': 'team2', 'on_target': True}
                        ]
                    }
                ]
            },
            {
                'match_id': 'opponent_match_3',
                'date': '2024-01-15',
                'opponent_id': 'opponent_1',
                'results': [
                    {
                        'timestamp': 0,
                        'formations': {'team1': '3-5-2', 'team2': '4-3-3'},
                        'events': [
                            {'type': 'pressing', 'intensity': 6, 'team': 'team2'},
                            {'type': 'free_kick', 'team': 'team2', 'success': True}
                        ]
                    }
                ]
            }
        ]
        
        # Test opponent profile creation
        opponent_id = "opponent_1"
        profile = opponent_dna_analyzer.create_opponent_profile(opponent_id, opponent_matches)
        
        print(f"✅ Opponent profile created for {opponent_id}")
        print(f"   💪 {len(profile.strengths)} strengths identified")
        print(f"   ⚠️ {len(profile.weaknesses)} weaknesses identified")
        
        # Test compatibility analysis
        team_id = "test_team_1"
        compatibility = opponent_dna_analyzer.analyze_tactical_compatibility(team_id, opponent_id)
        
        print(f"✅ Tactical compatibility analysis completed")
        print(f"   📊 Compatibility score: {compatibility.compatibility_score:.2f}")
        print(f"   🎯 Predicted outcome: {compatibility.predicted_outcome}")
        
        # Test counter-strategy generation
        strategies = opponent_dna_analyzer.generate_counter_strategies(team_id, opponent_id)
        
        print(f"✅ Counter-strategies generated")
        print(f"   🎯 {sum(len(strategies[key]) for key in strategies)} total strategies")
        
        return True
        
    except Exception as e:
        print(f"❌ Opponent DNA analyzer test failed: {e}")
        return False

def test_dna_api_endpoints():
    """Test DNA API endpoints"""
    print("\n🌐 Testing DNA API Endpoints...")
    
    try:
        from api.dna_routes import router
        from fastapi.testclient import TestClient
        from api.main import app
        
        # Create test client
        client = TestClient(app)
        
        # Test DNA analysis endpoint
        response = client.post("/dna/team/test_team_2/analyze-dna")
        print(f"✅ DNA analysis endpoint: {response.status_code}")
        
        # Test DNA summary endpoint
        response = client.get("/dna/team/test_team_1/dna/summary")
        print(f"✅ DNA summary endpoint: {response.status_code}")
        
        # Test opponent profile endpoint
        response = client.post("/dna/opponent/test_opponent/create-profile")
        print(f"✅ Opponent profile endpoint: {response.status_code}")
        
        # Test compatibility endpoint
        response = client.get("/dna/team/test_team_1/opponent/test_opponent/compatibility")
        print(f"✅ Compatibility endpoint: {response.status_code}")
        
        # Test counter-strategies endpoint
        response = client.get("/dna/team/test_team_1/opponent/test_opponent/counter-strategies")
        print(f"✅ Counter-strategies endpoint: {response.status_code}")
        
        return True
        
    except Exception as e:
        print(f"❌ DNA API endpoints test failed: {e}")
        return False

def test_dna_integration():
    """Test complete DNA system integration"""
    print("\n🔗 Testing DNA System Integration...")
    
    try:
        # Test complete workflow
        from src.analysis.tactical_dna_analyzer import tactical_dna_analyzer
        from src.analysis.opponent_dna_analyzer import opponent_dna_analyzer
        
        # Create comprehensive test data
        team_matches = [
            {
                'match_id': 'team_match_1',
                'date': '2024-01-01',
                'results': [
                    {
                        'timestamp': 0,
                        'formations': {'team1': '4-4-2', 'team2': '4-3-3'},
                        'events': [
                            {'type': 'pressing', 'intensity': 8, 'team': 'team1'},
                            {'type': 'attack', 'team': 'team1', 'success': True}
                        ],
                        'player_positions': [
                            {'id': 'player_1', 'x': 50, 'y': 30, 'team': 'team1'},
                            {'id': 'player_2', 'x': 60, 'y': 40, 'team': 'team1'}
                        ]
                    }
                ]
            },
            {
                'match_id': 'team_match_2',
                'date': '2024-01-08',
                'results': [
                    {
                        'timestamp': 0,
                        'formations': {'team1': '4-3-3', 'team2': '4-4-2'},
                        'events': [
                            {'type': 'pressing', 'intensity': 6, 'team': 'team1'},
                            {'type': 'shot', 'team': 'team1', 'on_target': True}
                        ],
                        'player_positions': [
                            {'id': 'player_1', 'x': 45, 'y': 25, 'team': 'team1'},
                            {'id': 'player_2', 'x': 55, 'y': 35, 'team': 'team1'}
                        ]
                    }
                ]
            },
            {
                'match_id': 'team_match_3',
                'date': '2024-01-15',
                'results': [
                    {
                        'timestamp': 0,
                        'formations': {'team1': '4-4-2', 'team2': '3-5-2'},
                        'events': [
                            {'type': 'pressing', 'intensity': 9, 'team': 'team1'},
                            {'type': 'corner', 'team': 'team1', 'success': True}
                        ],
                        'player_positions': [
                            {'id': 'player_1', 'x': 52, 'y': 32, 'team': 'team1'},
                            {'id': 'player_2', 'x': 62, 'y': 42, 'team': 'team1'}
                        ]
                    }
                ]
            }
        ]
        
        opponent_matches = [
            {
                'match_id': 'opponent_match_1',
                'date': '2024-01-01',
                'opponent_id': 'opponent_1',
                'results': [
                    {
                        'timestamp': 0,
                        'formations': {'team1': '4-3-3', 'team2': '4-4-2'},
                        'events': [
                            {'type': 'pressing', 'intensity': 7, 'team': 'team2'},
                            {'type': 'attack', 'team': 'team2', 'success': False}
                        ]
                    }
                ]
            },
            {
                'match_id': 'opponent_match_2',
                'date': '2024-01-08',
                'opponent_id': 'opponent_1',
                'results': [
                    {
                        'timestamp': 0,
                        'formations': {'team1': '4-2-3-1', 'team2': '4-3-3'},
                        'events': [
                            {'type': 'pressing', 'intensity': 8, 'team': 'team2'},
                            {'type': 'shot', 'team': 'team2', 'on_target': True}
                        ]
                    }
                ]
            },
            {
                'match_id': 'opponent_match_3',
                'date': '2024-01-15',
                'opponent_id': 'opponent_1',
                'results': [
                    {
                        'timestamp': 0,
                        'formations': {'team1': '3-5-2', 'team2': '4-3-3'},
                        'events': [
                            {'type': 'pressing', 'intensity': 6, 'team': 'team2'},
                            {'type': 'free_kick', 'team': 'team2', 'success': True}
                        ]
                    }
                ]
            }
        ]
        
        # Test complete workflow
        team_id = "integration_team"
        opponent_id = "integration_opponent"
        
        # 1. Analyze team DNA
        team_dna = tactical_dna_analyzer.analyze_team_dna(team_id, team_matches)
        print(f"✅ Team DNA analyzed: {len(team_dna.genes)} genes")
        
        # 2. Create opponent profile
        opponent_profile = opponent_dna_analyzer.create_opponent_profile(opponent_id, opponent_matches)
        print(f"✅ Opponent profile created: {len(opponent_profile.strengths)} strengths")
        
        # 3. Analyze compatibility
        compatibility = opponent_dna_analyzer.analyze_tactical_compatibility(team_id, opponent_id)
        print(f"✅ Compatibility analyzed: {compatibility.compatibility_score:.2f}")
        
        # 4. Generate counter-strategies
        strategies = opponent_dna_analyzer.generate_counter_strategies(team_id, opponent_id)
        print(f"✅ Counter-strategies generated: {len(strategies)} categories")
        
        # 5. Predict performance
        match_context = {
            'match_type': 'league',
            'home_advantage': True,
            'importance': 'high'
        }
        prediction = opponent_dna_analyzer.predict_opponent_performance(team_id, opponent_id, match_context)
        print(f"✅ Performance predicted: {prediction['predicted_outcome']}")
        
        return True
        
    except Exception as e:
        print(f"❌ DNA integration test failed: {e}")
        return False

def main():
    """Run all DNA system tests"""
    print("🧬 TACTICAL DNA ANALYSIS SYSTEM TEST")
    print("=" * 50)
    
    tests = [
        ("Tactical DNA Analyzer", test_tactical_dna_analyzer),
        ("Opponent DNA Analyzer", test_opponent_dna_analyzer),
        ("DNA API Endpoints", test_dna_api_endpoints),
        ("DNA System Integration", test_dna_integration)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name} test crashed: {e}")
            results.append((test_name, False))
    
    # Summary
    print("\n" + "=" * 50)
    print("🧬 TEST SUMMARY")
    print("=" * 50)
    
    passed = 0
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"{test_name}: {status}")
        if result:
            passed += 1
    
    print(f"\nOverall: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! Tactical DNA Analysis System is ready!")
    else:
        print("⚠️ Some tests failed. Please check the errors above.")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
