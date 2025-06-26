from ultralytics import YOLO

class YOLODetector:
    def __init__(self, model_path="yolov8n.pt"):
        self.model = YOLO(model_path)

    def detect(self, frame):
        results = self.model(frame, verbose=False)[0]

        players = []
        ball = None

        for box in results.boxes:
            cls = int(box.cls[0])
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            w = x2 - x1
            h = y2 - y1

            if cls == 0:  # Person
                players.append((x1, y1, w, h))
            elif cls == 32:  # Sports ball
                ball = (x1, y1, w, h)

        return players, ball
