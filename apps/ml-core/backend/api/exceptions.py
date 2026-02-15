"""
Custom exceptions for the API with standardized error codes.
"""
from typing import Any, Optional, Dict
from fastapi import HTTPException, status

class BaseAPIException(HTTPException):
    """Base class for all API exceptions"""
    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    default_code = "INTERNAL_ERROR"
    default_message = "An internal error occurred"

    def __init__(self, message: str = None, code: str = None, details: Any = None):
        self.code = code or self.default_code
        self.message = message or self.default_message
        self.details = details
        super().__init__(status_code=self.status_code, detail={
            "code": self.code,
            "message": self.message,
            "details": self.details
        })

# --- Resource Errors ---
class ResourceNotFoundError(BaseAPIException):
    status_code = status.HTTP_404_NOT_FOUND
    default_code = "RESOURCE_NOT_FOUND"
    default_message = "Requested resource not found"

class AnalysisNotFoundError(ResourceNotFoundError):
    default_code = "ANALYSIS_NOT_FOUND"
    def __init__(self, analysis_id: str):
        super().__init__(message=f"Analysis with ID {analysis_id} not found")

# --- Validation Errors ---
class ValidationError(BaseAPIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_code = "VALIDATION_ERROR"
    default_message = "Invalid request data"

class InvalidVideoFileError(ValidationError):
    default_code = "INVALID_VIDEO_FILE"
    def __init__(self, message: str = "Invalid video file format"):
        super().__init__(message=message)

# --- Processing Errors ---
class ProcessingError(BaseAPIException):
    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    default_code = "PROCESSING_ERROR"
    default_message = "Error processing request"

class VideoProcessingError(ProcessingError):
    default_code = "VIDEO_PROCESSING_ERROR"
    def __init__(self, message: str = "Video processing failed", details: Any = None):
        super().__init__(message=message, details=details)

class ModelLoadError(ProcessingError):
    default_code = "MODEL_LOAD_ERROR"
    def __init__(self, model_name: str, details: Any = None):
        super().__init__(
            message=f"Failed to load model: {model_name}",
            details=details
        )
