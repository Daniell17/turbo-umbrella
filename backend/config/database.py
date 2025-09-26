"""
Database configuration and connection management
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Database Configuration
DATABASE_HOST = os.getenv("DATABASE_HOST")
DATABASE_PORT = int(os.getenv("DATABASE_PORT", "5432"))
DATABASE_NAME = os.getenv("DATABASE_NAME")
DATABASE_USER = os.getenv("DATABASE_USER")
DATABASE_PASSWORD = os.getenv("DATABASE_PASSWORD")
DATABASE_URL = os.getenv("DATABASE_URL")

# Validate required environment variables
if not all([DATABASE_HOST, DATABASE_NAME, DATABASE_USER, DATABASE_PASSWORD]):
    raise ValueError(
        "Missing required database environment variables: "
        "DATABASE_HOST, DATABASE_NAME, DATABASE_USER, DATABASE_PASSWORD"
    )

# Construct DATABASE_URL if not provided
if not DATABASE_URL:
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
