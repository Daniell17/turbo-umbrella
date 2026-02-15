#!/usr/bin/env python3
"""
Database initialization script for Football Tactical Analysis Platform
"""
import sys
import os
import logging
from pathlib import Path

# Add the ml-core to Python path
project_root = Path(__file__).parent.parent
ml_core_path = project_root / "apps" / "ml-core"
sys.path.insert(0, str(ml_core_path))

from backend.database.database import init_database, db_manager
from backend.config.database import get_database_settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def main():
    """Initialize the database and create all tables"""
    try:
        settings = get_database_settings()
        logger.info(f"Initializing database connection to {settings.host}:{settings.port}/{settings.name}")
        
        # Initialize database tables
        init_database()
        logger.info("Database initialization completed successfully!")
        
        # Test the connection
        with db_manager.get_session() as session:
            # Simple query to test connection
            from sqlalchemy import text
            result = session.execute(text("SELECT 1")).scalar()
            if result == 1:
                logger.info("Database connection test successful!")
            else:
                logger.error("Database connection test failed!")
                return 1
                
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
