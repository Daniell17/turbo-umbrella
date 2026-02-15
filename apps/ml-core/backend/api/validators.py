"""
Request validation utilities with security enhancements
"""
import re
from pathlib import Path
from typing import Optional, BinaryIO
from backend.config.settings import MAX_FILE_SIZE, ALLOWED_EXTENSIONS
from backend.api.exceptions import InvalidVideoFileError

# Allowed characters in filenames: A-Z, a-z, 0-9, dot, underscore, dash
FILENAME_PATTERN = re.compile(r'[^A-Za-z0-9._-]')

def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename to prevent path traversal and shell injection.
    Only allows alphanumeric, '.', '_', and '-' characters.
    """
    if not filename:
        return "unnamed_video"
    
    # Remove path components
    filename = Path(filename).name
    
    # Replace invalid chars with underscore
    clean_name = FILENAME_PATTERN.sub('_', filename)
    
    # Ensure not empty and not just dots
    if not clean_name or all(c == '.' for c in clean_name):
        return "video_file"
        
    return clean_name

def validate_video_header(file_object: BinaryIO) -> None:
    """
    Validate video content using magic bytes (file signature).
    Reads the first 32 bytes to check for known signatures.
    """
    try:
        # Read first 32 bytes
        header = file_object.read(32)
        file_object.seek(0)  # Reset pointer
        
        if len(header) < 4:
            raise InvalidVideoFileError("File too small")

        # Hex signatures
        # MP4/MOV: ftyp at offset 4 usually
        # AVI: RIFF at 0, AVI at 8
        # MKV: 1A 45 DF A3
        
        is_valid = False
        
        # Check MP4/MOV (ftyp box)
        if b'ftyp' in header:
            is_valid = True
            
        # Check AVI (RIFF....AVI)
        elif header.startswith(b'RIFF') and b'AVI' in header[8:12]:
            is_valid = True
            
        # Check MKV/WebM
        elif header.startswith(b'\x1a\x45\xdf\xa3'):
            is_valid = True
            
        if not is_valid:
            raise InvalidVideoFileError("Invalid file signature. File may be corrupted or not a valid video.")
            
    except Exception as e:
        if isinstance(e, InvalidVideoFileError):
            raise
        raise InvalidVideoFileError(f"Could not verify file content: {str(e)}")

def validate_video_file(filename: Optional[str], file_size: Optional[int] = None) -> None:
    """Validate uploaded video file metadata"""
    if not filename:
        raise InvalidVideoFileError("Video filename is required")
    
    # Check extension
    file_extension = Path(filename).suffix.lower()
    if file_extension not in ALLOWED_EXTENSIONS:
        raise InvalidVideoFileError(
            f"File type {file_extension} not allowed. "
            f"Allowed types: {', '.join(ALLOWED_EXTENSIONS)}"
        )
    
    # Check size
    if file_size and file_size > MAX_FILE_SIZE:
        size_mb = file_size / (1024 * 1024)
        limit_mb = MAX_FILE_SIZE / (1024 * 1024)
        raise InvalidVideoFileError(
            f"File size ({size_mb:.2f}MB) exceeds limit of {limit_mb}MB"
        )

def validate_analysis_id(analysis_id: str) -> None:
    """Validate analysis ID format (UUID or similar)"""
    if not analysis_id or not re.match(r'^[a-zA-Z0-9-]+$', analysis_id):
        raise InvalidVideoFileError("Invalid analysis ID format")
