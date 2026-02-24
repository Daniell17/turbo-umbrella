#!/usr/bin/env python3
"""
Environment setup script for Football Tactical Analysis Platform
"""
import os
import shutil
from pathlib import Path

def setup_environment():
    """Set up environment files from examples"""
    project_root = Path(__file__).parent.parent
    
    # Copy root .env.example to .env if it doesn't exist
    env_example = project_root / ".env.example"
    env_file = project_root / ".env"
    
    if env_example.exists() and not env_file.exists():
        shutil.copy2(env_example, env_file)
        print(f"✅ Created {env_file}")
        print("📝 Please edit .env file with your actual database credentials")
    elif env_file.exists():
        print(f"⚠️  {env_file} already exists, skipping...")
    
    # Copy API Gateway .env.example to .env if it doesn't exist
    gateway_env_example = project_root / "apps" / "api-gateway" / "nestjs" / ".env.example"
    gateway_env_file = project_root / "apps" / "api-gateway" / "nestjs" / ".env"
    
    if gateway_env_example.exists() and not gateway_env_file.exists():
        shutil.copy2(gateway_env_example, gateway_env_file)
        print(f"✅ Created {gateway_env_file}")
        print("📝 Please edit apps/api-gateway/.env file with your actual database credentials")
    elif gateway_env_file.exists():
        print(f"⚠️  {gateway_env_file} already exists, skipping...")
    
    # Copy ML Core .env to apps/ml-core if needed
    ml_core_env = project_root / "apps" / "ml-core" / ".env"
    if env_file.exists() and not ml_core_env.exists():
        shutil.copy2(env_file, ml_core_env)
        print(f"✅ Created {ml_core_env}")
    
    print("\n🔧 Environment setup complete!")
    print("📋 Next steps:")
    print("1. Edit .env file with your database credentials")
    print("2. Edit apps/api-gateway/.env file with your database credentials")
    print("3. Run: python scripts/init_database.py")
    print("4. Start the applications")

if __name__ == "__main__":
    setup_environment()
