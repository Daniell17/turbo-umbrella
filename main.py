import cv2
import time
from src.detection.detector import YOLODetector
from src.tracking.tracker import PlayerTracker
from src.analysis.field_analyzer import FieldAnalyzer
from src.analysis.formation_analyzer import FormationAnalyzer
from src.analysis.tactical_events import TacticalEventDetector
from src.analysis.tactical_analyzer import TacticalAnalyzer

def main():
    video_path = "data/match.mp4"
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print("Error: Could not open video.")
        return

    frame_skip = 2
    
    detector = YOLODetector()
    tracker = PlayerTracker()
    
    field_analyzer = FieldAnalyzer()
    formation_analyzer = FormationAnalyzer()
    event_detector = TacticalEventDetector()
    tactical_analyzer = TacticalAnalyzer(field_analyzer, formation_analyzer, event_detector)

    frame_count = 0
    tracking_initialized = False
    field_detected = False
    last_detection_frame = 0
    detection_interval = 30 
    current_ball = None
    
    fps_counter = 0
    start_time = time.time()
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame_count += 1
        
        if frame_count % frame_skip != 0:
            continue
            
        run_detection = False

        if frame_count % 120 == 0 or not field_detected:
            field_corners = field_analyzer.detect_field(frame)
            if field_corners is not None:
                field_detected = True

        if frame_count - last_detection_frame >= detection_interval or not tracking_initialized:
            players, current_ball = detector.detect(frame)
            run_detection = True
            last_detection_frame = frame_count
            
            if players:
                tracker.init_trackers(frame, players)
                tracking_initialized = True

        success, boxes = tracker.update(frame)
        
        # Use last known ball position if no recent detection
        if not run_detection:
            pass
        
        analysis = None
        if frame_count % 10 == 0:
            player_positions = []
            if success:
                player_positions = [(int(box[0] + box[2]/2), int(box[1] + box[3]/2)) for box in boxes]
                
            ball_position = None
            if current_ball:
                ball_position = (int(current_ball[0] + current_ball[2]/2), int(current_ball[1] + current_ball[3]/2))
                
            analysis = tactical_analyzer.analyze_frame(frame, player_positions, ball_position)

        # Draw player tracking boxes with tactical info
        if success:
            for i, box in enumerate(boxes):
                x, y, w, h = [int(v) for v in box]
                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
                cv2.putText(frame, f'P{i}', (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

        if current_ball:
            x, y, w, h = [int(v) for v in current_ball]
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 0, 255), 2)
            cv2.putText(frame, 'Ball', (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

        if field_detected and field_analyzer.field_corners is not None:
            cv2.polylines(frame, [field_analyzer.field_corners.astype(int)], True, (255, 255, 0), 2)

        if analysis:
            _draw_tactical_overlay(frame, analysis)
        
        fps_counter += 1
        if fps_counter % 30 == 0:
            elapsed = time.time() - start_time
            fps = fps_counter / elapsed
            print(f"FPS: {fps:.1f}")
            
        cv2.putText(frame, f"Frame: {frame_count}", (10, frame.shape[0] - 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        cv2.putText(frame, f"Processing every {frame_skip} frames", (10, frame.shape[0] - 10), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

        cv2.imshow("Football Tactical Analysis", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
    
    summary = tactical_analyzer.get_match_summary()
    print("\n=== MATCH TACTICAL SUMMARY ===")
    print(f"Frames analyzed: {summary.get('total_frames_analyzed', 0)}")
    print(f"Events detected: {summary.get('events_detected', {})}")
    if summary.get('formation_frequency'):
        print(f"Formation frequency: {summary['formation_frequency']}")
    if summary.get('tactical_phases'):
        print(f"Tactical phases: {summary['tactical_phases']}")

def _draw_tactical_overlay(frame, analysis):
    """Draw tactical analysis information on frame"""
    height, width = frame.shape[:2]
    overlay_y = 30
    
    formations = analysis.get('formations')
    if formations:
        for team, formation in formations.items():
            text = f"{team}: {formation}"
            cv2.putText(frame, text, (10, overlay_y), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            overlay_y += 25
    
    events = analysis.get('events', [])
    for event in events[-3:]:
        event_text = f"{event['type']}"
        cv2.putText(frame, event_text, (10, overlay_y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 2)
        overlay_y += 20
    
    insights = analysis.get('tactical_insights', [])
    for insight in insights[-2:]:
        if len(insight) > 40:
            insight = insight[:37] + "..."
        cv2.putText(frame, insight, (10, overlay_y), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 0), 1)
        overlay_y += 18

if __name__ == "__main__":
    main()
