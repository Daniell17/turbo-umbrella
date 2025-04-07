from ultralytics import YOLO
import cv2

# Load the model
model = YOLO("yolov8n.pt")

results = model("data/farside.jpg")  # replace with your image path
results[0].show()
