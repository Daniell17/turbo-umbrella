"""
Common utility functions and helpers
"""
import json
import uuid
from pathlib import Path
from typing import Dict, List, Optional, Any
import logging

def generate_analysis_id() -> str:
    """Generate a unique analysis ID"""
    return str(uuid.uuid4())

def save_analysis_result(analysis_id: str, result: Dict[str, Any], results_dir: Path) -> bool:
    """Save analysis result to disk"""
    try:
        results_dir.mkdir(exist_ok=True)
        result_file = results_dir / f"{analysis_id}.json"
        
        with open(result_file, 'w') as f:
            json.dump(result, f, indent=2)
        return True
    except Exception as e:
        logging.error(f"Failed to save analysis result {analysis_id}: {e}")
        return False

def load_analysis_result(analysis_id: str, results_dir: Path) -> Optional[Dict[str, Any]]:
    """Load analysis result from disk"""
    try:
        result_file = results_dir / f"{analysis_id}.json"
        if result_file.exists():
            with open(result_file, 'r') as f:
                return json.load(f)
    except Exception as e:
        logging.error(f"Failed to load analysis result {analysis_id}: {e}")
    return None

def get_all_analysis_ids(results_dir: Path) -> List[str]:
    """Get all available analysis IDs from saved files"""
    analysis_ids = []
    try:
        if results_dir.exists():
            for file_path in results_dir.glob("*.json"):
                analysis_ids.append(file_path.stem)
    except Exception as e:
        logging.error(f"Failed to get analysis IDs: {e}")
    return sorted(analysis_ids)

def validate_video_file(file_path: Path, max_size: int = 100 * 1024 * 1024) -> bool:
    """Validate video file"""
    if not file_path.exists():
        return False
    
    if file_path.stat().st_size > max_size:
        return False
    
    allowed_extensions = [".mp4", ".avi", ".mov", ".mkv"]
    return file_path.suffix.lower() in allowed_extensions

def format_file_size(size_bytes: int) -> str:
    """Format file size in human readable format"""
    if size_bytes == 0:
        return "0B"
    
    size_names = ["B", "KB", "MB", "GB"]
    i = 0
    size_float = float(size_bytes)
    while size_float >= 1024 and i < len(size_names) - 1:
        size_float /= 1024.0
        i += 1
    
    return f"{size_float:.1f}{size_names[i]}"
