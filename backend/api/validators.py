"""
Request validation utilities
"""
from pathlib import Path
from typing import Optional
from backend.config.settings import MAX_FILE_SIZE, ALLOWED_EXTENSIONS
from backend.api.exceptions import InvalidVideoFileError

def validate_video_file(filename: Optional[str], file_size: Optional[int] = None) -> None:
    """Validate uploaded video file"""
    if not filename:
        raise InvalidVideoFileError("Video filename is required")
    
    file_extension = Path(filename).suffix.lower()
    if file_extension not in ALLOWED_EXTENSIONS:
        raise InvalidVideoFileError(
            f"File type {file_extension} not allowed. "
            f"Allowed types: {', '.join(ALLOWED_EXTENSIONS)}"
        )
    
    if file_size and file_size > MAX_FILE_SIZE:
        raise InvalidVideoFileError(
            f"File size ({file_size / 1024 / 1024:.2f}MB) exceeds maximum allowed size "
            f"of {MAX_FILE_SIZE / 1024 / 1024}MB"
        )

def validate_analysis_id(analysis_id: str) -> None:
    """Validate analysis ID format"""
    if not analysis_id or len(analysis_id) < 10:
        raise InvalidVideoFileError("Invalid analysis ID format")

