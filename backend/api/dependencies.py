"""
Dependencies for dependency injection
"""
from functools import lru_cache
from backend.config.settings import Settings, get_settings

@lru_cache()
def get_app_settings() -> Settings:
    """Get application settings (cached)"""
    return get_settings()

