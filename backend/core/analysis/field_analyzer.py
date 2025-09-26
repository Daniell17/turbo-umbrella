import cv2
import numpy as np

class FieldAnalyzer:
    def __init__(self):
        self.field_corners = None
        self.homography_matrix = None
        self.field_dimensions = (105, 68)  # FIFA standard field meters
        
    def detect_field(self, frame):
        """Detect field boundaries using line detection and green color filtering"""
        height, width = frame.shape[:2]
        scale = 0.5
        small_frame = cv2.resize(frame, (int(width * scale), int(height * scale)))
        
        hsv = cv2.cvtColor(small_frame, cv2.COLOR_BGR2HSV)
        
        lower_green = np.array([40, 40, 40])
        upper_green = np.array([80, 255, 255])
        field_mask = cv2.inRange(hsv, lower_green, upper_green)
        
        contours, _ = cv2.findContours(field_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            return None
            
        field_contour = max(contours, key=cv2.contourArea)
        
        epsilon = 0.02 * cv2.arcLength(field_contour, True)
        field_corners = cv2.approxPolyDP(field_contour, epsilon, True)
        
        if len(field_corners) >= 4:
            field_corners = field_corners[:4].reshape(-1, 2) / scale
            self.field_corners = field_corners
            self._compute_homography()
            return self.field_corners
        return None
    
    def _compute_homography(self):
        """Compute homography matrix for field perspective correction"""
        if self.field_corners is None:
            return
            
        field_points = np.float32([
            [0, 0], [105, 0], [105, 68], [0, 68]
        ])
        
        corners = self._sort_corners(self.field_corners)
        self.homography_matrix = cv2.getPerspectiveTransform(corners, field_points)
    
    def _sort_corners(self, corners):
        """Sort corners: top-left, top-right, bottom-right, bottom-left"""
        rect = np.zeros((4, 2), dtype=np.float32)
        s = corners.sum(axis=1)
        rect[0] = corners[np.argmin(s)]  # top-left
        rect[2] = corners[np.argmax(s)]  # bottom-right
        
        diff = np.diff(corners, axis=1)
        rect[1] = corners[np.argmin(diff)]  # top-right
        rect[3] = corners[np.argmax(diff)]  # bottom-left
        
        return rect
    
    def pixel_to_field_coords(self, pixel_point):
        """Convert pixel coordinates to field coordinates"""
        if self.homography_matrix is None:
            return None
            
        point = np.array([[pixel_point]], dtype=np.float32)
        field_point = cv2.perspectiveTransform(point, self.homography_matrix)
        return field_point[0][0]
    
    def get_field_zones(self):
        """Define tactical zones on the field"""
        return {
            'defensive_third': (0, 35),
            'midfield_third': (35, 70), 
            'attacking_third': (70, 105),
            'left_wing': (0, 22.67),
            'center': (22.67, 45.33),
            'right_wing': (45.33, 68)
        }
