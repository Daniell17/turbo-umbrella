"""
Application constants and enums
"""
from enum import Enum

class AnalysisStatus(str, Enum):
    """Analysis status enumeration"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class TacticalEventType(str, Enum):
    """Tactical event types"""
    PASS = "pass"
    SHOT = "shot"
    TACKLE = "tackle"
    INTERCEPTION = "interception"
    FORMATION_CHANGE = "formation_change"
    SUBSTITUTION = "substitution"
    GOAL = "goal"
    OFFSIDE = "offside"
    FOUL = "foul"

class FormationType(str, Enum):
    """Formation types"""
    FOUR_FOUR_TWO = "4-4-2"
    FOUR_THREE_THREE = "4-3-3"
    THREE_FIVE_TWO = "3-5-2"
    FIVE_THREE_TWO = "5-3-2"
    FOUR_FIVE_ONE = "4-5-1"
    THREE_FOUR_THREE = "3-4-3"

class PlayerPosition(str, Enum):
    """Player positions"""
    GOALKEEPER = "goalkeeper"
    DEFENDER = "defender"
    MIDFIELDER = "midfielder"
    FORWARD = "forward"
    WINGER = "winger"
    STRIKER = "striker"

# API Response Messages
MESSAGES = {
    "ANALYSIS_STARTED": "Analysis started successfully",
    "ANALYSIS_COMPLETED": "Analysis completed successfully",
    "ANALYSIS_FAILED": "Analysis failed",
    "FILE_TOO_LARGE": "File size exceeds maximum allowed size",
    "INVALID_FILE_TYPE": "Invalid file type. Only video files are allowed",
    "ANALYSIS_NOT_FOUND": "Analysis not found",
    "UPLOAD_SUCCESS": "File uploaded successfully",
    "UPLOAD_FAILED": "File upload failed"
}

# Default values
DEFAULT_ANALYSIS_TIMEOUT = 300  # 5 minutes
DEFAULT_MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB
DEFAULT_BATCH_SIZE = 32
DEFAULT_CONFIDENCE_THRESHOLD = 0.5
