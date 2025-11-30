"""
Custom exceptions for the API
"""
from fastapi import HTTPException, status

class AnalysisNotFoundError(HTTPException):
    def __init__(self, analysis_id: str):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Analysis with ID {analysis_id} not found"
        )

class AnalysisProcessingError(HTTPException):
    def __init__(self, message: str = "Analysis processing failed"):
        super().__init__(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=message
        )

class InvalidVideoFileError(HTTPException):
    def __init__(self, message: str = "Invalid video file format"):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=message
        )

class VideoProcessingError(HTTPException):
    def __init__(self, message: str = "Video processing failed"):
        super().__init__(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=message
        )

