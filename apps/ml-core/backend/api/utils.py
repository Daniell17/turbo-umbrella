"""
Utility functions for the API
"""
import json
from pathlib import Path
from typing import Dict, Optional, List, Any

def save_analysis_results(analysis_id: str, results: List[Any], summary: Dict, metadata: Dict) -> None:
    """Save analysis results to disk"""
    results_dir = Path("results")
    results_dir.mkdir(exist_ok=True)
    
    results_file = results_dir / f"{analysis_id}.json"
    
    results_data = []
    for result in results:
        if hasattr(result, 'dict'):
            results_data.append(result.dict())
        else:
            results_data.append(result)
    
    with open(results_file, 'w') as f:
        json.dump({
            "analysis_id": analysis_id,
            "results": results_data,
            "summary": summary,
            "metadata": metadata
        }, f, indent=2)

def load_analysis_results(analysis_id: str) -> Optional[Dict]:
    """Load analysis results from disk"""
    results_file = Path("results") / f"{analysis_id}.json"
    if results_file.exists():
        try:
            with open(results_file, 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading analysis {analysis_id}: {e}")
    return None

def get_all_analysis_ids() -> List[str]:
    """Get all available analysis IDs from saved files"""
    results_dir = Path("results")
    if not results_dir.exists():
        return []
    
    return [f.stem for f in results_dir.glob("*.json")]

