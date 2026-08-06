"""
Application configuration settings
"""
import os
from pathlib import Path

# Base paths
BASE_DIR = Path(__file__).parent.parent.parent
BACKEND_DIR = BASE_DIR / "backend"
UPLOAD_DIR = BASE_DIR / "uploads"
RESULTS_DIR = BASE_DIR / "results"

# API Configuration
API_HOST = os.getenv("API_HOST", "0.0.0.0")
# Render uses PORT, local dev often uses API_PORT
API_PORT = int(os.getenv("PORT", os.getenv("API_PORT", "8000")))
API_RELOAD = os.getenv("API_RELOAD", "true").lower() == "true"

# CORS Configuration
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000,http://localhost:3002,http://127.0.0.1:3002").split(",")

# Service mesh token (required in production; optional in local when unset)
ML_SERVICE_TOKEN = os.getenv("ML_SERVICE_TOKEN", os.getenv("PYTHON_SERVICE_TOKEN", ""))

# Redis Configuration
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_PASSWORD = os.getenv("REDIS_PASSWORD")
REDIS_DB = int(os.getenv("REDIS_DB", "0"))

# Analysis Configuration
MAX_FILE_SIZE = int(os.getenv("MAX_FILE_SIZE", "104857600"))  # 100MB default
ALLOWED_EXTENSIONS = os.getenv("ALLOWED_EXTENSIONS", ".mp4,.avi,.mov,.mkv").split(",")
ANALYSIS_TIMEOUT = int(os.getenv("ANALYSIS_TIMEOUT", "300"))  # 5 minutes default

# Database configuration is now in backend/config/database.py

# Logging Configuration
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

# Settings class for dependency injection
class Settings:
    def __init__(self):
        self.debug = os.getenv("DEBUG", "false").lower() == "true"

def get_settings():
    return Settings()
