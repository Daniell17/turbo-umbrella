from ultralytics import YOLO
import cv2

class YOLODetector:
    def __init__(self, model_path="yolov8n.pt"):
        self.model = YOLO(model_path)
        self.model.overrides['verbose'] = False
        
    def detect(self, frame, confidence=0.5):
        height, width = frame.shape[:2]
        if width > 1280:
            scale = 1280 / width
            new_width = 1280
            new_height = int(height * scale)
            resized_frame = cv2.resize(frame, (new_width, new_height))
        else:
            resized_frame = frame
            scale = 1.0

        results = self.model(resized_frame, verbose=False, conf=confidence)[0]

        players = []
        ball = None

        for box in results.boxes:
            if box.conf[0] < confidence:
                continue
                
            cls = int(box.cls[0])
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            
            x1, y1, x2, y2 = int(x1/scale), int(y1/scale), int(x2/scale), int(y2/scale)
            w = x2 - x1
            h = y2 - y1

            if cls == 0:
                players.append((x1, y1, w, h))
            elif cls == 32:
                ball = (x1, y1, w, h)

        return players, ball
