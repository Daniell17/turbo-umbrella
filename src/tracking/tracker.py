import cv2

class PlayerTracker:
    def __init__(self):
        self.multi_tracker = cv2.legacy.MultiTracker_create()

    def init_trackers(self, frame, detections):
        self.multi_tracker = cv2.legacy.MultiTracker_create()
        for det in detections:
            x1, y1, x2, y2 = det.boxes.xyxy[0]
            w, h = x2 - x1, y2 - y1
            bbox = (x1.item(), y1.item(), w.item(), h.item())
            tracker = cv2.legacy.TrackerKCF_create()
            self.multi_tracker.add(tracker, frame, bbox)

    def update(self, frame):
        success, boxes = self.multi_tracker.update(frame)
        return success, boxes