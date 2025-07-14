import cv2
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

    detector = YOLODetector()
    tracker = PlayerTracker()
    
    # Initialize tactical analysis components
    field_analyzer = FieldAnalyzer()
    formation_analyzer = FormationAnalyzer()
    event_detector = TacticalEventDetector()
    tactical_analyzer = TacticalAnalyzer(field_analyzer, formation_analyzer, event_detector)

    frame_count = 0
    tracking_initialized = False
    field_detected = False

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame_count += 1

        # Detect field boundaries (every 60 frames)
        if frame_count % 60 == 0 or not field_detected:
            field_corners = field_analyzer.detect_field(frame)
            if field_corners is not None:
                field_detected = True

        # Initialize tracking every 30 frames or at the beginning
        if frame_count % 30 == 0 or not tracking_initialized:
            players, ball = detector.detect(frame)
            if players:
                tracker.init_trackers(frame, players)
                tracking_initialized = True

        # Update tracked boxes
        success, boxes = tracker.update(frame)
        
        # Get current ball position
        _, current_ball = detector.detect(frame)
        
        # Perform tactical analysis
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

        # Draw the ball
        if current_ball:
            x, y, w, h = [int(v) for v in current_ball]
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 0, 255), 2)
            cv2.putText(frame, 'Ball', (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

        # Draw field boundaries
        if field_detected and field_analyzer.field_corners is not None:
            cv2.polylines(frame, [field_analyzer.field_corners.astype(int)], True, (255, 255, 0), 2)

        # Display tactical analysis
        _draw_tactical_overlay(frame, analysis)

        cv2.imshow("Football Tactical Analysis", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
    
    # Print match summary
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
    
    # Display formations
    formations = analysis.get('formations')
    if formations:
        for team, formation in formations.items():
            text = f"{team}: {formation}"
            cv2.putText(frame, text, (10, overlay_y), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            overlay_y += 25
    
    # Display recent events
    events = analysis.get('events', [])
    for event in events[-3:]:  # Show last 3 events
        event_text = f"{event['type']}"
        cv2.putText(frame, event_text, (10, overlay_y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 2)
        overlay_y += 20
    
    # Display tactical insights
    insights = analysis.get('tactical_insights', [])
    for insight in insights[-2:]:  # Show last 2 insights
        if len(insight) > 40:
            insight = insight[:37] + "..."
        cv2.putText(frame, insight, (10, overlay_y), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 0), 1)
        overlay_y += 18

if __name__ == "__main__":
    main()
