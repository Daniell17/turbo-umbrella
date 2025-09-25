#!/usr/bin/env python3
"""
Quick Start Script for Enhanced Football Tactical Analysis System
"""

import os
import sys
import subprocess
import webbrowser
from pathlib import Path

def print_banner():
    """Print system banner"""
    print("=" * 70)
    print("🏆 ENHANCED FOOTBALL TACTICAL ANALYSIS SYSTEM")
    print("=" * 70)
    print("🚀 Advanced AI-Powered Tactical Intelligence Platform")
    print("💡 Real-time Formation Detection & Strategic Insights")
    print("📊 Comprehensive Match Analysis & Performance Metrics")
    print("=" * 70)

def check_dependencies():
    """Check if all dependencies are available"""
    print("\n🔍 Checking System Dependencies...")
    
    required_files = [
        "backend/core/detection/detector.py",
        "backend/core/tracking/tracker.py", 
        "backend/core/analysis/tactical_analyzer.py",
        "backend/core/analysis/heatmap_analyzer.py",
        "backend/core/analysis/pass_analyzer.py",
        "backend/core/analysis/attack_analyzer.py",
        "backend/core/analysis/defense_analyzer.py",
        "backend/core/analysis/tactical_insights_engine.py",
        "backend/api/main.py",
        "backend/api/advanced_routes.py",
        "main.py"
    ]
    
    missing_files = []
    for file in required_files:
        if not Path(file).exists():
            missing_files.append(file)
        else:
            print(f"✅ {file}")
    
    if missing_files:
        print(f"\n❌ Missing files: {missing_files}")
        return False
    
    print("\n🎉 All core files present!")
    return True

def show_features():
    """Display available features"""
    print("\n🎯 AVAILABLE FEATURES:")
    print("=" * 50)
    
    features = [
        ("🏃 Real-time Player Detection", "YOLO-based player and ball tracking"),
        ("⚽ Formation Analysis", "Automatic tactical formation recognition"),
        ("🔥 Heatmap Generation", "Player positioning and movement patterns"),
        ("🎯 Pass Network Analysis", "Team passing patterns and key players"),
        ("⚡ Attack Pattern Recognition", "Offensive threat assessment"),
        ("🛡️ Defensive Analysis", "Defensive structure and solidity"),
        ("🧠 AI Tactical Insights", "Strategic recommendations and analysis"),
        ("📊 Performance Metrics", "Comprehensive team performance scoring"),
        ("📈 Live Match Analysis", "Real-time tactical intelligence"),
        ("🌐 REST API", "Full API access for integrations"),
        ("📱 Web Dashboard", "React-based frontend interface")
    ]
    
    for feature, description in features:
        print(f"{feature:<30} {description}")
    
    print("=" * 50)

def show_usage_options():
    """Show different ways to use the system"""
    print("\n🎮 USAGE OPTIONS:")
    print("=" * 40)
    print("1. 🎬 Video Analysis Mode")
    print("   Analyze pre-recorded match footage")
    print("   Command: python main.py")
    print()
    print("2. 🌐 API Server Mode") 
    print("   Start REST API for web integration")
    print("   Command: python -m uvicorn api.main:app --reload")
    print()
    print("3. 🧪 Test Advanced Features")
    print("   Run comprehensive system tests")
    print("   Command: python test_advanced_features.py")
    print()
    print("4. 📊 Interactive Dashboard")
    print("   Access web interface at http://localhost:3000")
    print("   (Requires separate frontend setup)")
    print("=" * 40)

def run_video_analysis():
    """Run video analysis"""
    print("\n🎬 Starting Video Analysis Mode...")
    print("Press 'q' in the video window to quit")
    
    if not Path("data/match.mp4").exists():
        print("⚠️  Sample video not found at data/match.mp4")
        print("Please place your football match video in the data/ directory")
        return
    
    try:
        subprocess.run([sys.executable, "main.py"], cwd=Path.cwd())
    except KeyboardInterrupt:
        print("\n👋 Video analysis stopped by user")

def start_api_server():
    """Start API server"""
    print("\n🌐 Starting API Server...")
    print("API will be available at: http://localhost:8000")
    print("API Documentation: http://localhost:8000/docs")
    print("Press Ctrl+C to stop the server")
    
    try:
        subprocess.run([
            sys.executable, "-m", "uvicorn", 
            "api.main:app", "--reload", "--host", "0.0.0.0", "--port", "8000"
        ], cwd=Path.cwd())
    except KeyboardInterrupt:
        print("\n👋 API server stopped by user")

def run_system_test():
    """Run system tests"""
    print("\n🧪 Running Comprehensive System Tests...")
    
    try:
        subprocess.run([sys.executable, "test_advanced_features.py"], cwd=Path.cwd())
    except Exception as e:
        print(f"❌ Test failed: {e}")

def open_documentation():
    """Open documentation"""
    print("\n📚 Opening Documentation...")
    
    # Create a quick documentation file if it doesn't exist
    doc_file = Path("DOCUMENTATION.md")
    if not doc_file.exists():
        create_documentation()
    
    try:
        if os.name == 'nt':  # Windows
            os.startfile(str(doc_file))
        else:  # macOS and Linux
            subprocess.run(['open' if sys.platform == 'darwin' else 'xdg-open', str(doc_file)])
    except:
        print(f"📄 Please open {doc_file} manually")

def create_documentation():
    """Create quick documentation"""
    doc_content = """# Enhanced Football Tactical Analysis System

## Overview
This system provides comprehensive AI-powered tactical analysis for football matches using computer vision and machine learning.

## Features
- Real-time player and ball detection
- Formation recognition and analysis
- Tactical event detection
- Advanced analytics (heatmaps, pass networks, attack patterns)
- Performance metrics and insights
- REST API for integration
- Web dashboard interface

## Quick Start
1. Place your match video in `data/match.mp4`
2. Run video analysis: `python main.py`
3. Start API server: `python -m uvicorn api.main:app --reload`
4. Access API docs: http://localhost:8000/docs

## API Endpoints
### Basic Analysis
- POST `/analyze-video` - Upload and analyze video
- GET `/analysis/{id}/status` - Check analysis status
- GET `/analysis/{id}/results` - Get analysis results

### Advanced Analysis
- GET `/advanced/analysis/{id}/heatmaps` - Get heatmap data
- GET `/advanced/analysis/{id}/pass-network` - Get pass network analysis
- GET `/advanced/analysis/{id}/attack-analysis` - Get attack pattern analysis
- GET `/advanced/analysis/{id}/defense-analysis` - Get defensive analysis
- GET `/advanced/analysis/{id}/tactical-insights` - Get AI insights
- GET `/advanced/analysis/{id}/comprehensive` - Get complete analysis

## Performance
- Optimized for 60 FPS processing
- Real-time tactical analysis
- Advanced features computed every 5 seconds
- Frame skipping for optimal performance

## Integration
The system provides RESTful APIs for easy integration with web applications, mobile apps, or other analysis tools.
"""
    
    Path("DOCUMENTATION.md").write_text(doc_content)

def main_menu():
    """Display main menu and handle user choice"""
    while True:
        print("\n🎯 SELECT AN OPTION:")
        print("=" * 30)
        print("1. 🎬 Run Video Analysis")
        print("2. 🌐 Start API Server") 
        print("3. 🧪 Run System Tests")
        print("4. 📚 View Documentation")
        print("5. 🎯 Show Features")
        print("6. 👋 Exit")
        print("=" * 30)
        
        try:
            choice = input("\nEnter your choice (1-6): ").strip()
            
            if choice == "1":
                run_video_analysis()
            elif choice == "2":
                start_api_server()
            elif choice == "3":
                run_system_test()
            elif choice == "4":
                open_documentation()
            elif choice == "5":
                show_features()
            elif choice == "6":
                print("\n👋 Thank you for using the Enhanced Football Tactical Analysis System!")
                break
            else:
                print("❌ Invalid choice. Please enter 1-6.")
                
        except KeyboardInterrupt:
            print("\n\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"❌ Error: {e}")

def main():
    """Main function"""
    print_banner()
    
    if not check_dependencies():
        print("\n❌ System check failed. Please ensure all files are present.")
        return
    
    show_features()
    show_usage_options()
    main_menu()

if __name__ == "__main__":
    main()
