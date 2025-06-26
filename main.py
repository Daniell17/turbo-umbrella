# main.py

import cv2
from src.detection.detector import YOLODetector
from src.tracking.tracker import PlayerTracker

def main():
    video_path = "data/match.mp4"
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print("Error: Could not open video.")
        return

    detector = YOLODetector()
    tracker = PlayerTracker()

    frame_count = 0
    tracking_initialized = False

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame_count += 1

        # Initialize tracking every 30 frames or at the beginning
        if frame_count % 30 == 0 or not tracking_initialized:
            players, ball = detector.detect(frame)
            tracker.init_trackers(frame, players)
            tracking_initialized = True

        # Update tracked boxes
        success, boxes = tracker.update(frame)

        # Draw player tracking boxes
        if success:
            for i, box in enumerate(boxes):
                x, y, w, h = [int(v) for v in box]
                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
                cv2.putText(frame, f'Player {i}', (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

        # Draw the ball if detected
        if tracking_initialized and ball:
            x, y, w, h = [int(v) for v in ball]
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 0, 255), 2)
            cv2.putText(frame, 'Ball', (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

        cv2.imshow("Football Tracking", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
