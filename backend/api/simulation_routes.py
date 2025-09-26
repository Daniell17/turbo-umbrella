"""
Tactical Evolution Simulator API Routes
========================================

This module provides REST API endpoints for the Tactical Evolution Simulator,
including:
1. Match simulation endpoints
2. What-if analysis endpoints  
3. Real-time tactical advice endpoints
4. Scenario management endpoints
5. Historical analysis endpoints

The API enables coaches to interact with the simulator through web interfaces
and integrate it with existing tactical analysis systems.
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse
from typing import Optional, List, Dict, Any
import json
import asyncio
import uuid
from datetime import datetime
from pathlib import Path

# Import our simulation modules
import sys
sys.path.append('..')
from backend.core.simulation.tactical_evolution_simulator import (
    TacticalEvolutionSimulator, TacticalScenario, SimulationResult, 
    TacticalModification, SimulationPhase
)
from backend.core.simulation.what_if_engine import (
    WhatIfEngine, WhatIfScenario, CounterfactualResult, 
    AnalysisType, CriticalMoment
)
from backend.core.simulation.realtime_advice_engine import (
    RealTimeAdviceEngine, TacticalAdvice, MatchContext, 
    AdviceSession, AdviceType, AdvicePriority
)

# Initialize simulation engines
simulator = TacticalEvolutionSimulator()
what_if_engine = WhatIfEngine(simulator)
realtime_engine = RealTimeAdviceEngine(simulator)

# Create router
router = APIRouter(prefix="/simulation", tags=["Tactical Evolution Simulator"])

# Storage for active simulations and sessions
active_simulations = {}
active_advice_sessions = {}
simulation_results = {}

# WebSocket connections for real-time updates
websocket_connections = {}

@router.post("/scenarios/create")
async def create_tactical_scenario(
    name: str,
    description: str,
    modifications: List[Dict[str, Any]],
    context: Optional[Dict[str, Any]] = None
):
    """Create a new tactical scenario for simulation"""
    try:
        scenario = simulator.create_custom_scenario(
            name=name,
            description=description,
            modifications=modifications,
            context=context or {}
        )
        
        return {
            "scenario_id": scenario.scenario_id,
            "name": scenario.name,
            "description": scenario.description,
            "modifications": scenario.modifications,
            "context": scenario.context,
            "created_at": scenario.created_at.isoformat(),
            "message": "Tactical scenario created successfully"
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to create scenario: {str(e)}")

@router.get("/scenarios/templates")
async def get_scenario_templates():
    """Get available scenario templates"""
    try:
        templates = simulator.get_scenario_templates()
        return {
            "templates": templates,
            "count": len(templates),
            "message": "Scenario templates retrieved successfully"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get templates: {str(e)}")

@router.post("/simulate")
async def simulate_match(
    scenario_id: str,
    base_match_data: Dict[str, Any],
    background_tasks: BackgroundTasks,
    simulation_depth: str = "standard"
):
    """Simulate a match with tactical modifications"""
    try:
        # Find scenario
        scenario = None
        for cached_scenario in simulator.simulation_cache.values():
            if isinstance(cached_scenario, TacticalScenario) and cached_scenario.scenario_id == scenario_id:
                scenario = cached_scenario
                break
        
        if not scenario:
            # Try to create from templates
            templates = simulator.get_scenario_templates()
            if scenario_id in templates:
                template = templates[scenario_id]
                scenario = simulator.create_custom_scenario(
                    name=template['name'],
                    description=template['description'],
                    modifications=template['modifications']
                )
            else:
                raise HTTPException(status_code=404, detail="Scenario not found")
        
        # Run simulation
        simulation_id = f"sim_{uuid.uuid4().hex[:8]}"
        
        if background_tasks:
            background_tasks.add_task(
                run_simulation_background,
                simulation_id,
                scenario,
                base_match_data,
                simulation_depth
            )
            
            return {
                "simulation_id": simulation_id,
                "scenario_name": scenario.name,
                "status": "started",
                "message": "Simulation started in background",
                "estimated_duration": "2-5 minutes"
            }
        else:
            # Run synchronously
            result = simulator.simulate_tactical_scenario(
                scenario, base_match_data, simulation_depth
            )
            
            simulation_results[simulation_id] = result
            
            return {
                "simulation_id": simulation_id,
                "status": "completed",
                "result": {
                    "match_outcome": result.match_outcome,
                    "tactical_effectiveness": result.tactical_effectiveness,
                    "confidence_score": result.confidence_score,
                    "simulation_duration": result.simulation_duration
                },
                "message": "Simulation completed successfully"
            }
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Simulation failed: {str(e)}")

@router.get("/simulate/{simulation_id}/status")
async def get_simulation_status(simulation_id: str):
    """Get status of a running simulation"""
    if simulation_id in active_simulations:
        return {
            "simulation_id": simulation_id,
            "status": "running",
            "progress": active_simulations[simulation_id].get("progress", 0),
            "message": "Simulation in progress"
        }
    elif simulation_id in simulation_results:
        return {
            "simulation_id": simulation_id,
            "status": "completed",
            "result_available": True,
            "message": "Simulation completed"
        }
    else:
        raise HTTPException(status_code=404, detail="Simulation not found")

@router.get("/simulate/{simulation_id}/result")
async def get_simulation_result(simulation_id: str):
    """Get detailed simulation results"""
    if simulation_id not in simulation_results:
        raise HTTPException(status_code=404, detail="Simulation result not found")
    
    result = simulation_results[simulation_id]
    
    return {
        "simulation_id": simulation_id,
        "scenario": {
            "name": result.scenario.name,
            "description": result.scenario.description,
            "modifications": result.scenario.modifications
        },
        "match_outcome": result.match_outcome,
        "tactical_effectiveness": result.tactical_effectiveness,
        "player_performance": result.player_performance,
        "key_moments": result.key_moments,
        "tactical_evolution": result.tactical_evolution,
        "confidence_score": result.confidence_score,
        "simulation_duration": result.simulation_duration,
        "created_at": result.created_at.isoformat()
    }

@router.post("/what-if/analyze")
async def analyze_historical_match(
    match_data: Dict[str, Any],
    background_tasks: BackgroundTasks,
    analysis_type: str = "counterfactual"
):
    """Perform what-if analysis on a historical match"""
    try:
        analysis_type_enum = AnalysisType(analysis_type)
        
        analysis_id = f"whatif_{uuid.uuid4().hex[:8]}"
        
        if background_tasks:
            background_tasks.add_task(
                run_what_if_analysis_background,
                analysis_id,
                match_data,
                analysis_type_enum
            )
            
            return {
                "analysis_id": analysis_id,
                "analysis_type": analysis_type,
                "status": "started",
                "message": "What-if analysis started in background",
                "estimated_duration": "3-7 minutes"
            }
        else:
            # Run synchronously
            result = what_if_engine.analyze_historical_match(match_data, analysis_type_enum)
            
            return {
                "analysis_id": analysis_id,
                "status": "completed",
                "result": {
                    "original_outcome": result.original_outcome,
                    "counterfactual_outcome": result.counterfactual_outcome,
                    "impact_analysis": result.impact_analysis,
                    "learning_insights": result.learning_insights,
                    "tactical_recommendations": result.tactical_recommendations,
                    "confidence_score": result.confidence_score
                },
                "message": "What-if analysis completed successfully"
            }
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"What-if analysis failed: {str(e)}")

@router.get("/what-if/{analysis_id}/result")
async def get_what_if_result(analysis_id: str):
    """Get what-if analysis results"""
    if analysis_id not in what_if_engine.analysis_cache:
        raise HTTPException(status_code=404, detail="Analysis result not found")
    
    result = what_if_engine.analysis_cache[analysis_id]
    
    return {
        "analysis_id": analysis_id,
        "original_outcome": result.original_outcome,
        "counterfactual_outcome": result.counterfactual_outcome,
        "impact_analysis": result.impact_analysis,
        "causal_factors": result.causal_factors,
        "learning_insights": result.learning_insights,
        "tactical_recommendations": result.tactical_recommendations,
        "confidence_score": result.confidence_score,
        "created_at": result.created_at.isoformat()
    }

@router.post("/advice/start-session")
async def start_advice_session(
    match_id: str,
    initial_context: Dict[str, Any]
):
    """Start a real-time tactical advice session"""
    try:
        # Create match context
        context = MatchContext(
            match_id=match_id,
            minute=initial_context.get('minute', 0),
            score=initial_context.get('score', {'team1': 0, 'team2': 0}),
            possession=initial_context.get('possession', {'team1': 0.5, 'team2': 0.5}),
            formations=initial_context.get('formations', {'team1': '4-4-2', 'team2': '4-4-2'}),
            momentum=initial_context.get('momentum', {'team1': 0.5, 'team2': 0.5}),
            recent_events=initial_context.get('recent_events', []),
            tactical_phase=initial_context.get('tactical_phase', 'first_half'),
            player_fatigue=initial_context.get('player_fatigue', {'team1': 0.0, 'team2': 0.0}),
            weather_conditions=initial_context.get('weather_conditions'),
            crowd_factor=initial_context.get('crowd_factor', 0.5)
        )
        
        # Start session
        session = realtime_engine.start_advice_session(match_id, context)
        
        return {
            "session_id": session.session_id,
            "match_id": match_id,
            "status": "active",
            "message": "Real-time advice session started"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start advice session: {str(e)}")

@router.post("/advice/{match_id}/update-context")
async def update_match_context(
    match_id: str,
    new_context: Dict[str, Any]
):
    """Update match context for real-time advice"""
    try:
        # Create updated context
        context = MatchContext(
            match_id=match_id,
            minute=new_context.get('minute', 0),
            score=new_context.get('score', {'team1': 0, 'team2': 0}),
            possession=new_context.get('possession', {'team1': 0.5, 'team2': 0.5}),
            formations=new_context.get('formations', {'team1': '4-4-2', 'team2': '4-4-2'}),
            momentum=new_context.get('momentum', {'team1': 0.5, 'team2': 0.5}),
            recent_events=new_context.get('recent_events', []),
            tactical_phase=new_context.get('tactical_phase', 'first_half'),
            player_fatigue=new_context.get('player_fatigue', {'team1': 0.0, 'team2': 0.0}),
            weather_conditions=new_context.get('weather_conditions'),
            crowd_factor=new_context.get('crowd_factor', 0.5)
        )
        
        # Update context
        realtime_engine.update_match_context(match_id, context)
        
        return {
            "match_id": match_id,
            "status": "updated",
            "message": "Match context updated successfully"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update context: {str(e)}")

@router.get("/advice/{match_id}/current")
async def get_current_advice(match_id: str):
    """Get current active tactical advice"""
    try:
        advice_list = realtime_engine.get_current_advice(match_id)
        
        advice_data = []
        for advice in advice_list:
            advice_data.append({
                "advice_id": advice.advice_id,
                "minute": advice.minute,
                "advice_type": advice.advice_type.value,
                "priority": advice.priority.value,
                "title": advice.title,
                "description": advice.description,
                "reasoning": advice.reasoning,
                "expected_impact": advice.expected_impact,
                "confidence": advice.confidence,
                "urgency_minutes": advice.urgency_minutes,
                "alternatives": advice.alternatives,
                "created_at": advice.created_at.isoformat()
            })
        
        return {
            "match_id": match_id,
            "active_advice": advice_data,
            "count": len(advice_data),
            "message": "Current advice retrieved successfully"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get current advice: {str(e)}")

@router.get("/advice/{match_id}/history")
async def get_advice_history(match_id: str):
    """Get advice history for a match"""
    try:
        history = realtime_engine.get_advice_history(match_id)
        
        history_data = []
        for advice in history:
            history_data.append({
                "advice_id": advice.advice_id,
                "minute": advice.minute,
                "advice_type": advice.advice_type.value,
                "priority": advice.priority.value,
                "title": advice.title,
                "description": advice.description,
                "reasoning": advice.reasoning,
                "expected_impact": advice.expected_impact,
                "confidence": advice.confidence,
                "created_at": advice.created_at.isoformat()
            })
        
        return {
            "match_id": match_id,
            "advice_history": history_data,
            "total_advice": len(history_data),
            "message": "Advice history retrieved successfully"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get advice history: {str(e)}")

@router.get("/advice/{match_id}/statistics")
async def get_advice_statistics(match_id: str):
    """Get statistics for advice given in a match"""
    try:
        stats = realtime_engine.get_advice_statistics(match_id)
        
        return {
            "match_id": match_id,
            "statistics": stats,
            "message": "Advice statistics retrieved successfully"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get advice statistics: {str(e)}")

@router.post("/advice/{match_id}/stop")
async def stop_advice_session(match_id: str):
    """Stop real-time tactical advice session"""
    try:
        realtime_engine.stop_advice_session(match_id)
        
        return {
            "match_id": match_id,
            "status": "stopped",
            "message": "Advice session stopped successfully"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to stop advice session: {str(e)}")

@router.websocket("/advice/{match_id}/stream")
async def websocket_advice_stream(websocket: WebSocket, match_id: str):
    """WebSocket endpoint for real-time advice streaming"""
    await websocket.accept()
    websocket_connections[match_id] = websocket
    
    try:
        while True:
            # Get current advice
            advice_list = realtime_engine.get_current_advice(match_id)
            
            # Send advice updates
            advice_data = []
            for advice in advice_list:
                advice_data.append({
                    "advice_id": advice.advice_id,
                    "minute": advice.minute,
                    "advice_type": advice.advice_type.value,
                    "priority": advice.priority.value,
                    "title": advice.title,
                    "description": advice.description,
                    "reasoning": advice.reasoning,
                    "expected_impact": advice.expected_impact,
                    "confidence": advice.confidence,
                    "urgency_minutes": advice.urgency_minutes,
                    "created_at": advice.created_at.isoformat()
                })
            
            await websocket.send_json({
                "type": "advice_update",
                "match_id": match_id,
                "advice": advice_data,
                "timestamp": datetime.now().isoformat()
            })
            
            await asyncio.sleep(30)  # Update every 30 seconds
            
    except WebSocketDisconnect:
        if match_id in websocket_connections:
            del websocket_connections[match_id]

@router.get("/scenarios/compare")
async def compare_scenarios(scenario_ids: List[str]):
    """Compare multiple tactical scenarios"""
    try:
        comparison = simulator.compare_scenarios(scenario_ids)
        
        return {
            "scenario_ids": scenario_ids,
            "comparison": comparison,
            "message": "Scenario comparison completed successfully"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Scenario comparison failed: {str(e)}")

@router.get("/simulation/history")
async def get_simulation_history():
    """Get history of all simulations"""
    try:
        history = simulator.get_simulation_history()
        
        history_data = []
        for result in history:
            history_data.append({
                "simulation_id": result.simulation_id,
                "scenario_name": result.scenario.name,
                "match_outcome": result.match_outcome,
                "confidence_score": result.confidence_score,
                "simulation_duration": result.simulation_duration,
                "created_at": result.created_at.isoformat()
            })
        
        return {
            "simulation_history": history_data,
            "total_simulations": len(history_data),
            "message": "Simulation history retrieved successfully"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get simulation history: {str(e)}")

@router.get("/what-if/knowledge-base")
async def get_knowledge_base_summary():
    """Get summary of tactical knowledge base"""
    try:
        summary = what_if_engine.get_knowledge_base_summary()
        
        return {
            "knowledge_base": summary,
            "message": "Knowledge base summary retrieved successfully"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get knowledge base: {str(e)}")

@router.post("/export/simulation/{simulation_id}")
async def export_simulation_data(simulation_id: str, format: str = "json"):
    """Export simulation data in specified format"""
    try:
        if simulation_id not in simulation_results:
            raise HTTPException(status_code=404, detail="Simulation not found")
        
        result = simulation_results[simulation_id]
        exported_data = simulator.export_simulation_data(simulation_id, format)
        
        return {
            "simulation_id": simulation_id,
            "format": format,
            "data": exported_data,
            "message": "Simulation data exported successfully"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Export failed: {str(e)}")

@router.post("/export/what-if/{analysis_id}")
async def export_what_if_data(analysis_id: str, format: str = "json"):
    """Export what-if analysis data in specified format"""
    try:
        if analysis_id not in what_if_engine.analysis_cache:
            raise HTTPException(status_code=404, detail="Analysis not found")
        
        exported_data = what_if_engine.export_analysis_data(analysis_id, format)
        
        return {
            "analysis_id": analysis_id,
            "format": format,
            "data": exported_data,
            "message": "What-if analysis data exported successfully"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Export failed: {str(e)}")

# Background task functions
async def run_simulation_background(simulation_id: str, scenario: TacticalScenario, base_match_data: Dict[str, Any], simulation_depth: str):
    """Run simulation in background"""
    try:
        active_simulations[simulation_id] = {"progress": 0, "status": "running"}
        
        # Update progress
        active_simulations[simulation_id]["progress"] = 25
        
        # Run simulation
        result = simulator.simulate_tactical_scenario(scenario, base_match_data, simulation_depth)
        
        # Update progress
        active_simulations[simulation_id]["progress"] = 100
        
        # Store result
        simulation_results[simulation_id] = result
        
        # Remove from active simulations
        del active_simulations[simulation_id]
        
    except Exception as e:
        print(f"Background simulation failed: {e}")
        if simulation_id in active_simulations:
            del active_simulations[simulation_id]

async def run_what_if_analysis_background(analysis_id: str, match_data: Dict[str, Any], analysis_type: AnalysisType):
    """Run what-if analysis in background"""
    try:
        # Run analysis
        result = what_if_engine.analyze_historical_match(match_data, analysis_type)
        
        # Store result with analysis_id
        what_if_engine.analysis_cache[analysis_id] = result
        
    except Exception as e:
        print(f"Background what-if analysis failed: {e}")

# Health check endpoint
@router.get("/health")
async def health_check():
    """Health check for simulation services"""
    return {
        "status": "healthy",
        "services": {
            "simulator": "active",
            "what_if_engine": "active", 
            "realtime_engine": "active"
        },
        "active_simulations": len(active_simulations),
        "active_advice_sessions": len(realtime_engine.active_sessions),
        "cached_results": len(simulation_results),
        "timestamp": datetime.now().isoformat()
    }
