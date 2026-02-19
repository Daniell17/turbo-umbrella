"""
Database configuration and connection management
"""
import os
from pathlib import Path
from urllib.parse import urlparse
from dotenv import load_dotenv

# Load environment variables from .env file (current dir or parent for ml-core)
load_dotenv()
# Also try repo root .env when running from apps/ml-core
_load_root = Path(__file__).resolve().parent
for _ in range(5):
    _load_root = _load_root.parent
    _env = _load_root / ".env"
    if _env.exists():
        load_dotenv(_env)
        break

# Database Configuration
DATABASE_URL = os.getenv("DATABASE_URL")
DATABASE_HOST = os.getenv("DATABASE_HOST")
DATABASE_PORT = int(os.getenv("DATABASE_PORT", "5432"))
DATABASE_NAME = os.getenv("DATABASE_NAME")
DATABASE_USER = os.getenv("DATABASE_USER")
DATABASE_PASSWORD = os.getenv("DATABASE_PASSWORD")

# Support DATABASE_URL-only (e.g. Neon); otherwise require individual vars
if DATABASE_URL:
    parsed = urlparse(DATABASE_URL)
    if not DATABASE_HOST:
        DATABASE_HOST = parsed.hostname or "neon"
    if not DATABASE_NAME:
        DATABASE_NAME = (parsed.path or "/").lstrip("/") or "neondb"
    if not DATABASE_USER and parsed.username:
        DATABASE_USER = parsed.username
    if not DATABASE_PASSWORD and parsed.password is not None:
        DATABASE_PASSWORD = parsed.password
    if parsed.port is not None:
        DATABASE_PORT = parsed.port
elif not all([DATABASE_HOST, DATABASE_NAME, DATABASE_USER, DATABASE_PASSWORD]):
    raise ValueError(
        "Missing required database configuration: set DATABASE_URL or "
        "DATABASE_HOST, DATABASE_NAME, DATABASE_USER, DATABASE_PASSWORD"
    )
else:
    DATABASE_URL = f"postgresql://{DATABASE_USER}:{DATABASE_PASSWORD}@{DATABASE_HOST}:{DATABASE_PORT}/{DATABASE_NAME}"

# Settings class for dependency injection
class DatabaseSettings:
    def __init__(self):
        self.host = DATABASE_HOST
        self.port = DATABASE_PORT
        self.name = DATABASE_NAME
        self.user = DATABASE_USER
        self.password = DATABASE_PASSWORD
        self.url = DATABASE_URL
        self.debug = os.getenv("DEBUG", "false").lower() == "true"

def get_database_settings():
    """Get database settings instance"""
    return DatabaseSettings()
