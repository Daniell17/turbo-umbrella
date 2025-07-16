#!/usr/bin/env python3
"""
Test script to verify the tactical analysis system works
"""
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def test_basic_analysis():
    """Test basic tactical analysis components"""
    try:
        from src.detection.detector import YOLODetector
        from src.tracking.tracker import PlayerTracker
        from src.analysis.field_analyzer import FieldAnalyzer
        from src.analysis.formation_analyzer import FormationAnalyzer
        from src.analysis.tactical_events import TacticalEventDetector
        from src.analysis.tactical_analyzer import TacticalAnalyzer
        
        print("✅ All tactical analysis components imported successfully")
        
        # Test initialization
        detector = YOLODetector()
        tracker = PlayerTracker()
        field_analyzer = FieldAnalyzer()
        formation_analyzer = FormationAnalyzer()
        event_detector = TacticalEventDetector()
        tactical_analyzer = TacticalAnalyzer(field_analyzer, formation_analyzer, event_detector)
        
        print("✅ All components initialized successfully")
        print("🎯 Backend tactical analysis is ready!")
        
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_api_dependencies():
    """Test if API dependencies are available"""
    try:
        import fastapi
        import uvicorn
        import pydantic
        print("✅ API dependencies available")
        return True
    except ImportError as e:
        print(f"⚠️  API dependency missing: {e}")
        print("💡 Install with: pip install fastapi uvicorn pydantic")
        return False

if __name__ == "__main__":
    print("🧪 Testing Football Analysis Backend...\n")
    
    # Test core analysis
    analysis_ok = test_basic_analysis()
    print()
    
    # Test API dependencies
    api_ok = test_api_dependencies()
    print()
    
    if analysis_ok and api_ok:
        print("🎉 Everything looks good! You can now:")
        print("   1. Run: python start_api.py (to start the API)")
        print("   2. Run: python main.py (to test video analysis)")
        print("   3. Start your frontend: npm run dev")
    elif analysis_ok:
        print("📊 Core analysis works! Install API dependencies to enable web interface:")
        print("   pip install -r requirements.txt")
    else:
        print("🔧 Please fix the issues above before proceeding")
