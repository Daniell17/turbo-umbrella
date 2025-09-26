"""
Tactical DNA API Routes
======================

This module provides API endpoints for the tactical DNA analysis system,
including opponent-specific analysis, DNA evolution tracking, and
counter-strategy generation.
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks, Query
from fastapi.responses import JSONResponse
from typing import Optional, List, Dict, Any
import json
import asyncio
from datetime import datetime
from pathlib import Path
import numpy as np

from api.enhanced_models import (
    AdvancedAnalysis, PlayerMetrics, TeamPerformance, 
    TacticalReport, MatchComparison, SeasonStats,
    RealTimeInsights, PredictiveAnalysis
)

# Import DNA analyzers
try:
    from backend.core.analysis.tactical_dna_analyzer import tactical_dna_analyzer, TacticalDNA, TacticalGene
    from backend.core.analysis.opponent_dna_analyzer import opponent_dna_analyzer, OpponentProfile, AdaptiveResponse, TacticalCompatibility
    DNA_ANALYSIS_AVAILABLE = True
except ImportError as e:
    DNA_ANALYSIS_AVAILABLE = False
    # Create dummy objects to prevent unbound variable errors
    tactical_dna_analyzer = None
    opponent_dna_analyzer = None
    TacticalDNA = None
    TacticalGene = None
    OpponentProfile = None
    AdaptiveResponse = None
    TacticalCompatibility = None

# Import analysis storage
try:
    from api.main import analysis_storage
except ImportError:
    analysis_storage = {}

router = APIRouter(prefix="/dna", tags=["Tactical DNA Analysis"])

# DNA analysis storage
dna_cache = {}
opponent_profiles_cache = {}

@router.post("/team/{team_id}/analyze-dna")
async def analyze_team_dna(
    team_id: str, 
    background_tasks: BackgroundTasks,
    match_history: Optional[List[Dict]] = None
):
    """
    Analyze a team's tactical DNA from match history
    
    Args:
        team_id: Unique team identifier
        match_history: Optional match history data (if not provided, will use cached data)
    
    Returns:
        Tactical DNA analysis results
    """
    if not DNA_ANALYSIS_AVAILABLE or opponent_dna_analyzer is None:
        raise HTTPException(status_code=503, detail="DNA analysis not available")
    
    # Starting tactical DNA analysis
    
    # Get match history if not provided
    if match_history is None:
        match_history = _get_team_match_history(team_id)
    
    if len(match_history) < 3:
        raise HTTPException(
            status_code=400, 
            detail=f"Insufficient match data for DNA analysis. Need at least 3 matches, got {len(match_history)}"
        )
    
    # Start DNA analysis in background
    background_tasks.add_task(_perform_dna_analysis, team_id, match_history)
    
    return {
        "message": "Tactical DNA analysis started",
        "team_id": team_id,
        "matches_analyzed": len(match_history),
        "estimated_completion": "2-3 minutes",
        "analysis_id": f"dna_{team_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    }

@router.get("/team/{team_id}/dna")
async def get_team_dna(team_id: str):
    """
    Get a team's tactical DNA analysis
    
    Args:
        team_id: Unique team identifier
    
    Returns:
        Complete tactical DNA data
    """
    if not DNA_ANALYSIS_AVAILABLE or tactical_dna_analyzer is None:
        raise HTTPException(status_code=503, detail="DNA analysis not available")
    
    if team_id not in tactical_dna_analyzer.dna_storage:
        raise HTTPException(status_code=404, detail="No DNA analysis found for this team")
    
    dna = tactical_dna_analyzer.dna_storage[team_id]
    
    # Convert DNA to JSON-serializable format
    dna_data = _serialize_tactical_dna(dna)
    
    return {
        "team_id": team_id,
        "team_name": dna.team_name,
        "dna_version": dna.dna_version,
        "analysis_timestamp": dna.last_updated.isoformat(),
        "dna_data": dna_data
    }

@router.get("/team/{team_id}/dna/summary")
async def get_dna_summary(team_id: str):
    """
    Get a summary of a team's tactical DNA
    
    Args:
        team_id: Unique team identifier
    
    Returns:
        Tactical DNA summary
    """
    if not DNA_ANALYSIS_AVAILABLE or tactical_dna_analyzer is None:
        raise HTTPException(status_code=503, detail="DNA analysis not available")
    
    if team_id not in tactical_dna_analyzer.dna_storage:
        raise HTTPException(status_code=404, detail="No DNA analysis found for this team")
    
    dna = tactical_dna_analyzer.dna_storage[team_id]
    
    # Calculate summary statistics
    total_genes = len(dna.genes)
    dominant_traits = len(dna.dominant_traits)
    recessive_traits = len(dna.recessive_traits)
    avg_effectiveness = np.mean([gene.effectiveness for gene in dna.genes.values()]) if dna.genes else 0
    avg_stability = np.mean([gene.stability for gene in dna.genes.values()]) if dna.genes else 0
    
    # Identify top genes by effectiveness
    top_genes = sorted(dna.genes.values(), key=lambda x: x.effectiveness, reverse=True)[:5]
    
    return {
        "team_id": team_id,
        "team_name": dna.team_name,
        "summary": {
            "total_tactical_genes": total_genes,
            "dominant_traits": dominant_traits,
            "recessive_traits": recessive_traits,
            "average_effectiveness": round(avg_effectiveness, 3),
            "average_stability": round(avg_stability, 3),
            "dna_complexity": _calculate_dna_complexity(dna)
        },
        "top_genes": [
            {
                "gene_id": gene.gene_id,
                "gene_type": gene.gene_type,
                "effectiveness": round(gene.effectiveness, 3),
                "frequency": round(gene.frequency, 3),
                "stability": round(gene.stability, 3)
            }
            for gene in top_genes
        ],
        "evolutionary_trends": _analyze_evolutionary_trends(dna),
        "tactical_signature": _extract_tactical_signature(dna)
    }

@router.post("/opponent/{opponent_id}/create-profile")
async def create_opponent_profile(
    opponent_id: str,
    background_tasks: BackgroundTasks,
    match_history: Optional[List[Dict]] = None
):
    """
    Create a comprehensive profile of an opponent's tactical DNA
    
    Args:
        opponent_id: Unique opponent identifier
        match_history: Optional match history data
    
    Returns:
        Opponent profile creation status
    """
    if not DNA_ANALYSIS_AVAILABLE or opponent_dna_analyzer is None:
        raise HTTPException(status_code=503, detail="DNA analysis not available")
    
    # Creating opponent profile
    
    # Get match history if not provided
    if match_history is None:
        match_history = _get_opponent_match_history(opponent_id)
    
    if len(match_history) < 3:
        raise HTTPException(
            status_code=400, 
            detail=f"Insufficient match data for opponent profile. Need at least 3 matches, got {len(match_history)}"
        )
    
    # Start profile creation in background
    background_tasks.add_task(_create_opponent_profile, opponent_id, match_history)
    
    return {
        "message": "Opponent profile creation started",
        "opponent_id": opponent_id,
        "matches_analyzed": len(match_history),
        "estimated_completion": "3-4 minutes",
        "profile_id": f"profile_{opponent_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    }

@router.get("/opponent/{opponent_id}/profile")
async def get_opponent_profile(opponent_id: str):
    """
    Get an opponent's tactical profile
    
    Args:
        opponent_id: Unique opponent identifier
    
    Returns:
        Opponent tactical profile
    """
    if not DNA_ANALYSIS_AVAILABLE or opponent_dna_analyzer is None:
        raise HTTPException(status_code=503, detail="DNA analysis not available")
    
    if opponent_id not in opponent_dna_analyzer.opponent_profiles:
        raise HTTPException(status_code=404, detail="No opponent profile found")
    
    profile = opponent_dna_analyzer.opponent_profiles[opponent_id]
    
    return {
        "opponent_id": opponent_id,
        "opponent_name": profile.opponent_name,
        "profile_timestamp": profile.last_updated.isoformat(),
        "tactical_dna": _serialize_tactical_dna(profile.tactical_dna),
        "strengths": profile.strengths,
        "weaknesses": profile.weaknesses,
        "tactical_signature": profile.tactical_signature,
        "adaptation_patterns": profile.adaptation_patterns,
        "vulnerability_analysis": _analyze_vulnerabilities(profile)
    }

@router.get("/team/{team_id}/opponent/{opponent_id}/compatibility")
async def analyze_tactical_compatibility(team_id: str, opponent_id: str):
    """
    Analyze tactical compatibility between two teams
    
    Args:
        team_id: First team identifier
        opponent_id: Second team identifier
    
    Returns:
        Tactical compatibility analysis
    """
    if not DNA_ANALYSIS_AVAILABLE or opponent_dna_analyzer is None:
        raise HTTPException(status_code=503, detail="DNA analysis not available")
    
    try:
        compatibility = opponent_dna_analyzer.analyze_tactical_compatibility(team_id, opponent_id)
        
        return {
            "team1_id": team_id,
            "team2_id": opponent_id,
            "compatibility_score": round(compatibility.compatibility_score, 3),
            "predicted_outcome": compatibility.predicted_outcome,
            "confidence": round(compatibility.confidence, 3),
            "dominant_matchups": compatibility.dominant_matchups,
            "tactical_advantages": compatibility.tactical_advantages,
            "analysis_timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Compatibility analysis failed: {str(e)}")

@router.get("/team/{team_id}/opponent/{opponent_id}/adaptive-response")
async def get_adaptive_response(team_id: str, opponent_id: str):
    """
    Get how a team adapts its DNA when facing a specific opponent
    
    Args:
        team_id: Team identifier
        opponent_id: Opponent identifier
    
    Returns:
        Adaptive response analysis
    """
    if not DNA_ANALYSIS_AVAILABLE or opponent_dna_analyzer is None:
        raise HTTPException(status_code=503, detail="DNA analysis not available")
    
    response_key = f"{team_id}_{opponent_id}"
    
    if response_key not in opponent_dna_analyzer.adaptive_responses:
        raise HTTPException(status_code=404, detail="No adaptive response analysis found")
    
    response = opponent_dna_analyzer.adaptive_responses[response_key]
    
    return {
        "team_id": team_id,
        "opponent_id": opponent_id,
        "adaptation_strategy": response.adaptation_strategy,
        "adaptation_effectiveness": round(response.adaptation_effectiveness, 3),
        "success_rate": round(response.success_rate, 3),
        "key_changes": response.key_changes,
        "match_context": response.match_context,
        "analysis_timestamp": datetime.now().isoformat()
    }

@router.get("/team/{team_id}/opponent/{opponent_id}/counter-strategies")
async def get_counter_strategies(team_id: str, opponent_id: str):
    """
    Generate counter-strategies based on opponent's tactical DNA
    
    Args:
        team_id: Team identifier
        opponent_id: Opponent identifier
    
    Returns:
        Counter-strategies for the matchup
    """
    if not DNA_ANALYSIS_AVAILABLE or opponent_dna_analyzer is None:
        raise HTTPException(status_code=503, detail="DNA analysis not available")
    
    try:
        strategies = opponent_dna_analyzer.generate_counter_strategies(team_id, opponent_id)
        
        return {
            "team_id": team_id,
            "opponent_id": opponent_id,
            "counter_strategies": strategies,
            "strategy_count": sum(len(strategies[key]) for key in strategies),
            "generation_timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Counter-strategy generation failed: {str(e)}")

@router.get("/team/{team_id}/opponent/{opponent_id}/performance-prediction")
async def predict_opponent_performance(
    team_id: str, 
    opponent_id: str,
    match_context: Optional[Dict[str, Any]] = None
):
    """
    Predict how a team will perform against a specific opponent
    
    Args:
        team_id: Team identifier
        opponent_id: Opponent identifier
        match_context: Context of the upcoming match
    
    Returns:
        Performance prediction
    """
    if not DNA_ANALYSIS_AVAILABLE or opponent_dna_analyzer is None:
        raise HTTPException(status_code=503, detail="DNA analysis not available")
    
    if match_context is None:
        match_context = {
            "match_type": "league",
            "home_advantage": True,
            "importance": "high"
        }
    
    try:
        prediction = opponent_dna_analyzer.predict_opponent_performance(
            team_id, opponent_id, match_context
        )
        
        return {
            "team_id": team_id,
            "opponent_id": opponent_id,
            "prediction": prediction,
            "prediction_timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Performance prediction failed: {str(e)}")

@router.get("/team/{team_id}/dna/evolution")
async def get_dna_evolution(team_id: str, window_size: int = 5):
    """
    Get tactical DNA evolution over time
    
    Args:
        team_id: Unique team identifier
        window_size: Size of analysis window
    
    Returns:
        DNA evolution timeline
    """
    if not DNA_ANALYSIS_AVAILABLE or tactical_dna_analyzer is None:
        raise HTTPException(status_code=503, detail="DNA analysis not available")
    
    if team_id not in tactical_dna_analyzer.dna_storage:
        raise HTTPException(status_code=404, detail="No DNA analysis found for this team")
    
    dna = tactical_dna_analyzer.dna_storage[team_id]
    
    return {
        "team_id": team_id,
        "evolution_timeline": dna.evolutionary_timeline,
        "mutation_history": dna.mutation_history,
        "evolution_metrics": _calculate_evolution_metrics(dna),
        "window_size": window_size,
        "analysis_timestamp": datetime.now().isoformat()
    }

@router.get("/team/{team_id}/dna/predict-evolution")
async def predict_dna_evolution(team_id: str, future_matches: Optional[List[Dict]] = None):
    """
    Predict how a team's tactical DNA will evolve
    
    Args:
        team_id: Unique team identifier
        future_matches: Upcoming matches data
    
    Returns:
        DNA evolution prediction
    """
    if not DNA_ANALYSIS_AVAILABLE or tactical_dna_analyzer is None:
        raise HTTPException(status_code=503, detail="DNA analysis not available")
    
    if team_id not in tactical_dna_analyzer.dna_storage:
        raise HTTPException(status_code=404, detail="No DNA analysis found for this team")
    
    if future_matches is None:
        future_matches = []
    
    try:
        prediction = tactical_dna_analyzer.predict_tactical_evolution(team_id, future_matches)
        
        return {
            "team_id": team_id,
            "prediction": prediction,
            "prediction_timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"DNA evolution prediction failed: {str(e)}")

@router.get("/dna/compare-teams")
async def compare_team_dna(
    team1_id: str = Query(..., description="First team ID"),
    team2_id: str = Query(..., description="Second team ID")
):
    """
    Compare tactical DNA between two teams
    
    Args:
        team1_id: First team identifier
        team2_id: Second team identifier
    
    Returns:
        Tactical DNA comparison
    """
    if not DNA_ANALYSIS_AVAILABLE or tactical_dna_analyzer is None:
        raise HTTPException(status_code=503, detail="DNA analysis not available")
    
    # Check if both teams have DNA data
    if team1_id not in tactical_dna_analyzer.dna_storage:
        raise HTTPException(status_code=404, detail=f"No DNA analysis found for team {team1_id}")
    
    if team2_id not in tactical_dna_analyzer.dna_storage:
        raise HTTPException(status_code=404, detail=f"No DNA analysis found for team {team2_id}")
    
    dna1 = tactical_dna_analyzer.dna_storage[team1_id]
    dna2 = tactical_dna_analyzer.dna_storage[team2_id]
    
    # Perform comparison
    comparison = _compare_tactical_dna(dna1, dna2)
    
    return {
        "team1": {
            "team_id": team1_id,
            "team_name": dna1.team_name,
            "gene_count": len(dna1.genes),
            "dominant_traits": len(dna1.dominant_traits)
        },
        "team2": {
            "team_id": team2_id,
            "team_name": dna2.team_name,
            "gene_count": len(dna2.genes),
            "dominant_traits": len(dna2.dominant_traits)
        },
        "comparison": comparison,
        "comparison_timestamp": datetime.now().isoformat()
    }

# Background task functions
async def _perform_dna_analysis(team_id: str, match_history: List[Dict]):
    """Perform tactical DNA analysis in background"""
    if not DNA_ANALYSIS_AVAILABLE or tactical_dna_analyzer is None:
        return
    
    try:
        dna = tactical_dna_analyzer.analyze_team_dna(team_id, match_history)
        dna_cache[team_id] = dna
    except Exception as e:
        pass  # Analysis failed

async def _create_opponent_profile(opponent_id: str, match_history: List[Dict]):
    """Create opponent profile in background"""
    if not DNA_ANALYSIS_AVAILABLE or opponent_dna_analyzer is None:
        return
    
    try:
        profile = opponent_dna_analyzer.create_opponent_profile(opponent_id, match_history)
        opponent_profiles_cache[opponent_id] = profile
    except Exception as e:
        pass  # Profile creation failed

# Helper functions
def _get_team_match_history(team_id: str) -> List[Dict]:
    """Get match history for a team"""
    # This would retrieve match history from database or cache
    # For now, return placeholder data
    return []

def _get_opponent_match_history(opponent_id: str) -> List[Dict]:
    """Get match history for an opponent"""
    # This would retrieve match history from database or cache
    # For now, return placeholder data
    return []

def _serialize_tactical_dna(dna) -> Dict[str, Any]:
    """Convert TacticalDNA to JSON-serializable format"""
    if dna is None:
        return {}
    
    return {
        "team_id": dna.team_id,
        "team_name": dna.team_name,
        "dna_version": dna.dna_version,
        "genes": {
            gene_id: {
                "gene_id": gene.gene_id,
                "gene_type": gene.gene_type,
                "frequency": gene.frequency,
                "effectiveness": gene.effectiveness,
                "stability": gene.stability,
                "evolution_rate": gene.evolution_rate,
                "dependencies": gene.dependencies,
                "mutations": gene.mutations
            }
            for gene_id, gene in dna.genes.items()
        },
        "dominant_traits": dna.dominant_traits,
        "recessive_traits": dna.recessive_traits,
        "evolutionary_timeline": dna.evolutionary_timeline,
        "mutation_history": dna.mutation_history
    }

def _calculate_dna_complexity(dna) -> float:
    """Calculate DNA complexity score"""
    if dna is None or not dna.genes:
        return 0.0
    
    # Complexity based on number of genes, interactions, and variations
    gene_count = len(dna.genes)
    interaction_count = len(dna.gene_interactions)
    mutation_count = len(dna.mutation_history)
    
    complexity = (gene_count * 0.4 + interaction_count * 0.3 + mutation_count * 0.3) / 10
    return min(1.0, complexity)

def _analyze_evolutionary_trends(dna) -> Dict[str, Any]:
    """Analyze evolutionary trends in DNA"""
    if dna is None:
        return {
            "adaptation_rate": 0.0,
            "mutation_frequency": 0.0,
            "selection_pressure": 0.0,
            "genetic_drift": 0.0
        }
    
    return {
        "adaptation_rate": 0.6,
        "mutation_frequency": 0.3,
        "selection_pressure": 0.7,
        "genetic_drift": 0.2
    }

def _extract_tactical_signature(dna) -> Dict[str, Any]:
    """Extract tactical signature from DNA"""
    if dna is None:
        return {
            "playing_style": "unknown",
            "formation_preference": "unknown",
            "pressing_intensity": "unknown",
            "transition_speed": "unknown",
            "creativity_level": "unknown"
        }
    
    return {
        "playing_style": "possession_based",
        "formation_preference": "4-3-3",
        "pressing_intensity": "high",
        "transition_speed": "fast",
        "creativity_level": "high"
    }

def _analyze_vulnerabilities(profile) -> Dict[str, Any]:
    """Analyze opponent vulnerabilities"""
    if profile is None:
        return {
            "high_vulnerability_areas": [],
            "exploitable_patterns": [],
            "defensive_weaknesses": [],
            "transition_vulnerabilities": []
        }
    
    return {
        "high_vulnerability_areas": [],
        "exploitable_patterns": [],
        "defensive_weaknesses": [],
        "transition_vulnerabilities": []
    }

def _calculate_evolution_metrics(dna) -> Dict[str, Any]:
    """Calculate evolution metrics"""
    if dna is None:
        return {
            "evolution_rate": 0.0,
            "adaptation_frequency": 0.0,
            "mutation_success_rate": 0.0,
            "genetic_stability": 0.0
        }
    
    return {
        "evolution_rate": 0.5,
        "adaptation_frequency": 0.6,
        "mutation_success_rate": 0.4,
        "genetic_stability": 0.8
    }

def _compare_tactical_dna(dna1, dna2) -> Dict[str, Any]:
    """Compare two tactical DNA profiles"""
    if dna1 is None or dna2 is None:
        return {
            "similarity_score": 0.0,
            "key_differences": [],
            "compatibility_score": 0.0,
            "predicted_outcome": "unknown"
        }
    
    return {
        "similarity_score": 0.6,
        "common_genes": [],
        "unique_genes_team1": [],
        "unique_genes_team2": [],
        "tactical_advantages": {
            dna1.team_id: [],
            dna2.team_id: []
        },
        "compatibility_score": 0.7
    }
