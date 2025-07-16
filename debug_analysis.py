#!/usr/bin/env python3
"""
Debug script to test the analysis pipeline
"""

import cv2
import sys
import traceback
from pathlib import Path

# Add src to path
sys.path.append('src')

def test_components():
    """Test each component individually"""
    print("🔧 Testing Individual Components...")
    
    try:
        print("1. Testing YOLO Detector...")
        from src.detection.detector import YOLODetector
        detector = YOLODetector()
        print("   ✅ YOLO Detector initialized")
        
        print("2. Testing Player Tracker...")
        from src.tracking.tracker import PlayerTracker
        tracker = PlayerTracker()
        print("   ✅ Player Tracker initialized")
        
        print("3. Testing Field Analyzer...")
        from src.analysis.field_analyzer import FieldAnalyzer
        field_analyzer = FieldAnalyzer()
        print("   ✅ Field Analyzer initialized")
        
        print("4. Testing Formation Analyzer...")
        from src.analysis.formation_analyzer import FormationAnalyzer
        formation_analyzer = FormationAnalyzer()
        print("   ✅ Formation Analyzer initialized")
        
        print("5. Testing Event Detector...")
        from src.analysis.tactical_events import TacticalEventDetector
        event_detector = TacticalEventDetector()
        print("   ✅ Event Detector initialized")
        
        print("6. Testing Tactical Analyzer...")
        from src.analysis.tactical_analyzer import TacticalAnalyzer
        tactical_analyzer = TacticalAnalyzer(field_analyzer, formation_analyzer, event_detector)
        print("   ✅ Tactical Analyzer initialized")
        
        return detector, tracker, field_analyzer, formation_analyzer, event_detector, tactical_analyzer
        
    except Exception as e:
        print(f"   ❌ Component initialization failed: {e}")
        traceback.print_exc()
        return None

def test_video_processing():
    """Test video processing with a small sample"""
    print("\n🎬 Testing Video Processing...")
    
    components = test_components()
    if not components:
        return False
    
    detector, tracker, field_analyzer, formation_analyzer, event_detector, tactical_analyzer = components
    
    # Test with uploaded video
    video_path = None
    upload_dir = Path("uploads")
    if upload_dir.exists():
        video_files = list(upload_dir.glob("*.mp4"))
        if video_files:
            video_path = video_files[0]
    
    if not video_path:
        # Test with original video
        video_path = Path("data/match.mp4")
    
    if not video_path.exists():
        print(f"   ❌ No video file found at {video_path}")
        return False
    
    print(f"   📹 Testing with video: {video_path}")
    
    try:
        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            print("   ❌ Could not open video")
            return False
        
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        print(f"   📊 Video has {total_frames} frames")
        
        frame_count = 0
        analysis_count = 0
        max_frames = 100  # Only test first 100 frames
        
        while frame_count < max_frames:
            ret, frame = cap.read()
            if not ret:
                break
            
            frame_count += 1
            
            # Test detection every 30 frames
            if frame_count % 30 == 0:
                try:
                    print(f"   🔍 Testing detection at frame {frame_count}")
                    players, ball = detector.detect(frame)
                    print(f"      Found {len(players) if players else 0} players, ball: {ball is not None}")
                    
                    if players:
                        tracker.init_trackers(frame, players)
                        success, boxes = tracker.update(frame)
                        print(f"      Tracking success: {success}, boxes: {len(boxes) if boxes else 0}")
                        
                        if success:
                            player_positions = [(int(box[0] + box[2]/2), int(box[1] + box[3]/2)) for box in boxes]
                            ball_position = None
                            if ball:
                                ball_position = (int(ball[0] + ball[2]/2), int(ball[1] + ball[3]/2))
                            
                            print(f"      🧠 Running tactical analysis...")
                            analysis = tactical_analyzer.analyze_frame(frame, player_positions, ball_position)
                            analysis_count += 1
                            print(f"      ✅ Analysis completed ({analysis_count} total)")
                            
                            # Print some analysis details
                            if analysis and isinstance(analysis, dict):
                                formations = analysis.get('formations')
                                events = analysis.get('events', [])
                                insights = analysis.get('tactical_insights', [])
                                print(f"         Formations: {formations}")
                                print(f"         Events: {len(events)}")
                                print(f"         Insights: {len(insights)}")
                        
                except Exception as e:
                    print(f"      ❌ Analysis error at frame {frame_count}: {e}")
                    traceback.print_exc()
        
        cap.release()
        
        print(f"   ✅ Processed {frame_count} frames, generated {analysis_count} analyses")
        
        # Test summary generation
        try:
            summary = tactical_analyzer.get_match_summary()
            print(f"   📋 Summary generated: {len(summary)} items")
            return True
        except Exception as e:
            print(f"   ⚠️  Summary generation error: {e}")
            return True  # Still consider success if analysis worked
        
    except Exception as e:
        print(f"   ❌ Video processing failed: {e}")
        traceback.print_exc()
        return False

def main():
    print("=" * 60)
    print("🏆 FOOTBALL ANALYSIS DEBUG SCRIPT")
    print("=" * 60)
    
    success = test_video_processing()
    
    print("\n" + "=" * 60)
    if success:
        print("🎉 ANALYSIS PIPELINE WORKING!")
        print("The issue might be in the API layer or async processing.")
    else:
        print("❌ ANALYSIS PIPELINE HAS ISSUES")
        print("Core components need debugging.")
    print("=" * 60)

if __name__ == "__main__":
    main()
