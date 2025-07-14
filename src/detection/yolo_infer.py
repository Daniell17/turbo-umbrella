from ultralytics import YOLO
import cv2

# This loads the model
model = YOLO("yolov8n.pt")

results = model("data/farside.jpg")  # replace with image path
results[0].show()
