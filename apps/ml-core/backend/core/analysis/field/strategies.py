import cv2
import numpy as np
import logging
from typing import Optional, Tuple

logger = logging.getLogger(__name__)

class FieldDetectionStrategy:
    """Base class for field detection strategies"""
    def detect(self, frame: np.ndarray) -> Optional[np.ndarray]:
        raise NotImplementedError

class ColorBasedDetector(FieldDetectionStrategy):
    """Detect field using color segmentation (green)"""
    def __init__(self):
        self.green_lower = np.array([35, 40, 40])
        self.green_upper = np.array([85, 255, 255])
        self.min_field_area_ratio = 0.3

    def detect(self, frame: np.ndarray) -> Optional[np.ndarray]:
        try:
            height, width = frame.shape[:2]
            
            # Resize for performance
            max_dimension = max(width, height)
            scale = min(1.0, 800.0 / max_dimension) if max_dimension > 0 else 1.0
            if scale < 1.0:
                small_width = int(width * scale)
                small_height = int(height * scale)
                small_frame = cv2.resize(frame, (small_width, small_height))
            else:
                small_frame = frame
                scale = 1.0
                small_width, small_height = width, height
            
            hsv = cv2.cvtColor(small_frame, cv2.COLOR_BGR2HSV)
            field_mask = cv2.inRange(hsv, self.green_lower, self.green_upper)
            
            kernel = np.ones((5, 5), np.uint8)
            field_mask = cv2.morphologyEx(field_mask, cv2.MORPH_CLOSE, kernel)
            field_mask = cv2.morphologyEx(field_mask, cv2.MORPH_OPEN, kernel)
            
            contours, _ = cv2.findContours(field_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            if not contours:
                return None
            
            field_contour = max(contours, key=cv2.contourArea)
            if cv2.contourArea(field_contour) < (small_width * small_height) * self.min_field_area_ratio:
                return None
            
            epsilon = 0.02 * cv2.arcLength(field_contour, True)
            approx_poly = cv2.approxPolyDP(field_contour, epsilon, True)
            
            if len(approx_poly) >= 4:
                return approx_poly.reshape(-1, 2) / scale
            return None
            
        except Exception as e:
            logger.error(f"Color-based detection error: {e}")
            return None

class EdgeBasedDetector(FieldDetectionStrategy):
    """Detect field using edge detection and Hough lines"""
    def detect(self, frame: np.ndarray) -> Optional[np.ndarray]:
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            blurred = cv2.GaussianBlur(gray, (5, 5), 0)
            edges = cv2.Canny(blurred, 50, 150)
            lines = cv2.HoughLinesP(edges, 1, np.pi/180, 100, minLineLength=100, maxLineGap=10)
            
            if lines is None or len(lines) < 4:
                return None
            
            x_coords = []
            y_coords = []
            for line in lines:
                x1, y1, x2, y2 = line[0]
                x_coords.extend([x1, x2])
                y_coords.extend([y1, y2])
            
            if len(x_coords) < 4: return None
            
            min_x, max_x = min(x_coords), max(x_coords)
            min_y, max_y = min(y_coords), max(y_coords)
            
            return np.array([
                [min_x, min_y], [max_x, min_y],
                [max_x, max_y], [min_x, max_y]
            ], dtype=np.float32)
            
        except Exception as e:
            logger.error(f"Edge-based detection error: {e}")
            return None

class ContourBasedDetector(FieldDetectionStrategy):
    """Detect field using simple contour detection on grayscale"""
    def detect(self, frame: np.ndarray) -> Optional[np.ndarray]:
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            if not contours:
                return None
            
            largest = max(contours, key=cv2.contourArea)
            epsilon = 0.02 * cv2.arcLength(largest, True)
            approx = cv2.approxPolyDP(largest, epsilon, True)
            
            if len(approx) >= 4:
                return approx.reshape(-1, 2).astype(np.float32)
            return None
            
        except Exception as e:
            logger.error(f"Contour-based detection error: {e}")
            return None
