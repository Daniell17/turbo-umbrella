import cv2

class PlayerTracker:
    def __init__(self):
        self.multi_tracker = cv2.legacy.MultiTracker_create()

    def init_trackers(self, frame, detections):
        self.multi_tracker = cv2.legacy.MultiTracker_create()
        for bbox in detections:  # bbox is already (x, y, w, h)
            tracker = cv2.legacy.TrackerKCF_create()
            self.multi_tracker.add(tracker, frame, bbox)

    def update(self, frame):
        success, boxes = self.multi_tracker.update(frame)
        return success, boxes
