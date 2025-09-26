#!/usr/bin/env python3
"""
Environment setup script for Football Tactical Analysis Platform
"""
import os
import shutil
from pathlib import Path

def setup_environment():
    """Set up environment files from examples"""
    project_root = Path(__file__).parent
    
    # Copy root .env.example to .env if it doesn't exist
    env_example = project_root / "env.example"
    env_file = project_root / ".env"
    
    if env_example.exists() and not env_file.exists():
        shutil.copy2(env_example, env_file)
        print(f"✅ Created {env_file}")
        print("📝 Please edit .env file with your actual database credentials")
    elif env_file.exists():
        print(f"⚠️  {env_file} already exists, skipping...")
    
    # Copy NestJS .env.example to .env if it doesn't exist
    nestjs_env_example = project_root / "nestjs" / "env.example"
    nestjs_env_file = project_root / "nestjs" / ".env"
    
    if nestjs_env_example.exists() and not nestjs_env_file.exists():
        shutil.copy2(nestjs_env_example, nestjs_env_file)
        print(f"✅ Created {nestjs_env_file}")
        print("📝 Please edit nestjs/.env file with your actual database credentials")
    elif nestjs_env_file.exists():
        print(f"⚠️  {nestjs_env_file} already exists, skipping...")
    
    print("\n🔧 Environment setup complete!")
    print("📋 Next steps:")
    print("1. Edit .env file with your database credentials")
    print("2. Edit nestjs/.env file with your database credentials")
    print("3. Run: python init_database.py")
    print("4. Start the applications")

if __name__ == "__main__":
    setup_environment()
