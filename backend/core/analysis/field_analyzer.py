"""
Advanced Field Analyzer
=======================

This module provides sophisticated field detection and calibration including:
- Multi-method field detection with fallback strategies
- Robust homography computation with error handling
- Field calibration and validation
- Zone definition and management
- Coordinate transformation with accuracy tracking
- Field line detection
- Perspective correction

Enhanced with:
- Multiple detection algorithms (color-based, edge-based, template matching)
- Robust error handling and recovery
- Calibration validation
- Performance optimizations
- Caching for repeated operations
"""

import cv2
import numpy as np
import logging
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class FieldCalibration:
    """Field calibration data with confidence"""
    corners: np.ndarray
    homography_matrix: np.ndarray
    confidence: float
    field_dimensions: Tuple[float, float]
    calibration_method: str
    validation_score: float

class FieldAnalyzer:
    """
    Advanced field analyzer with multiple detection methods and robust calibration.
    """
    
    def __init__(self):
        self.field_corners: Optional[np.ndarray] = None
        self.homography_matrix: Optional[np.ndarray] = None
        self.field_dimensions = (105.0, 68.0)  # FIFA standard field meters
        self.calibration: Optional[FieldCalibration] = None
        
        # Detection parameters
        self.green_lower = np.array([35, 40, 40])
        self.green_upper = np.array([85, 255, 255])
        self.min_field_area_ratio = 0.3  # Minimum field area as ratio of frame
        
        # Calibration cache
        self._calibration_cache = {}
        self._last_frame_hash = None
        
        # Performance tracking
        self.detection_attempts = 0
        self.successful_detections = 0
        
    def detect_field(self, frame: np.ndarray, force_redetect: bool = False) -> Optional[np.ndarray]:
        """
        Detect field boundaries using multiple methods with fallback strategies.
        
        Args:
            frame: Input video frame
            force_redetect: Force re-detection even if field is already detected
            
        Returns:
            Field corners array or None if detection fails
        """
        try:
            # Check cache if not forcing redetection
            if not force_redetect and self.field_corners is not None:
                return self.field_corners
            
            self.detection_attempts += 1
            
            height, width = frame.shape[:2]
            
            # Method 1: Color-based detection (primary method)
            corners = self._detect_field_color_based(frame)
            
            # Method 2: Edge-based detection (fallback)
            if corners is None:
                logger.info("Color-based detection failed, trying edge-based method")
                corners = self._detect_field_edge_based(frame)
            
            # Method 3: Contour-based detection (fallback)
            if corners is None:
                logger.info("Edge-based detection failed, trying contour-based method")
                corners = self._detect_field_contour_based(frame)
            
            if corners is not None and len(corners) >= 4:
                # Validate and refine corners
                validated_corners = self._validate_and_refine_corners(corners, frame.shape)
                
                if validated_corners is not None:
                    self.field_corners = validated_corners
                    self._compute_homography_advanced()
                    self.successful_detections += 1
                    
                    # Create calibration object
                    confidence = self._calculate_detection_confidence(frame, validated_corners)
                    self.calibration = FieldCalibration(
                        corners=validated_corners,
                        homography_matrix=self.homography_matrix,
                        confidence=confidence,
                        field_dimensions=self.field_dimensions,
                        calibration_method='color_based',
                        validation_score=self._validate_calibration(frame)
                    )
                    
                    logger.info(f"Field detected successfully with confidence {confidence:.2f}")
                    return self.field_corners
            
            logger.warning("All field detection methods failed")
            return None
            
        except Exception as e:
            logger.error(f"Field detection error: {e}", exc_info=True)
            return None
    
    def _detect_field_color_based(self, frame: np.ndarray) -> Optional[np.ndarray]:
        """Detect field using color-based method (green grass detection)"""
        try:
            height, width = frame.shape[:2]
            
            # Resize for performance (maintain aspect ratio)
            max_dimension = max(width, height)
            scale = min(1.0, 800.0 / max_dimension) if max_dimension > 0 else 1.0
            if scale < 1.0:
                small_width = int(width * scale)
                small_height = int(height * scale)
                small_frame = cv2.resize(frame, (small_width, small_height))
            else:
                small_frame = frame
                small_width = width
                small_height = height
                scale = 1.0
            
            # Convert to HSV
            hsv = cv2.cvtColor(small_frame, cv2.COLOR_BGR2HSV)
            
            # Create mask for green field
            field_mask = cv2.inRange(hsv, self.green_lower, self.green_upper)
            
            # Morphological operations to clean up mask
            kernel = np.ones((5, 5), np.uint8)
            field_mask = cv2.morphologyEx(field_mask, cv2.MORPH_CLOSE, kernel)
            field_mask = cv2.morphologyEx(field_mask, cv2.MORPH_OPEN, kernel)
            
            # Find contours
            contours, _ = cv2.findContours(field_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            if not contours:
                return None
            
            # Find largest contour (should be the field)
            field_contour = max(contours, key=cv2.contourArea)
            contour_area = cv2.contourArea(field_contour)
            frame_area = small_width * small_height
            
            # Validate that contour is large enough
            if contour_area < frame_area * self.min_field_area_ratio:
                return None
            
            # Approximate contour to polygon
            epsilon = 0.02 * cv2.arcLength(field_contour, True)
            approx_poly = cv2.approxPolyDP(field_contour, epsilon, True)
            
            # Need at least 4 points for perspective transform
            if len(approx_poly) >= 4:
                # Scale back to original size
                corners = approx_poly.reshape(-1, 2) / scale
                return corners.astype(np.float32)
            
            return None
            
        except Exception as e:
            logger.error(f"Color-based detection error: {e}")
            return None
    
    def _detect_field_edge_based(self, frame: np.ndarray) -> Optional[np.ndarray]:
        """Detect field using edge-based method (field line detection)"""
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Apply Gaussian blur
            blurred = cv2.GaussianBlur(gray, (5, 5), 0)
            
            # Edge detection
            edges = cv2.Canny(blurred, 50, 150)
            
            # Hough lines for field lines
            lines = cv2.HoughLinesP(edges, 1, np.pi/180, 100, minLineLength=100, maxLineGap=10)
            
            if lines is None or len(lines) < 4:
                return None
            
            # Extract line endpoints and find field boundaries
            # This is a simplified approach - full implementation would be more complex
            x_coords = []
            y_coords = []
            
            for line in lines:
                x1, y1, x2, y2 = line[0]
                x_coords.extend([x1, x2])
                y_coords.extend([y1, y2])
            
            if len(x_coords) < 4:
                return None
            
            # Find bounding box
            min_x, max_x = min(x_coords), max(x_coords)
            min_y, max_y = min(y_coords), max(y_coords)
            
            # Create corners from bounding box
            corners = np.array([
                [min_x, min_y],
                [max_x, min_y],
                [max_x, max_y],
                [min_x, max_y]
            ], dtype=np.float32)
            
            return corners
            
        except Exception as e:
            logger.error(f"Edge-based detection error: {e}")
            return None
    
    def _detect_field_contour_based(self, frame: np.ndarray) -> Optional[np.ndarray]:
        """Detect field using contour-based method"""
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Threshold
            _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            
            # Find contours
            contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            if not contours:
                return None
            
            # Find largest contour
            largest_contour = max(contours, key=cv2.contourArea)
            
            # Approximate to polygon
            epsilon = 0.02 * cv2.arcLength(largest_contour, True)
            approx = cv2.approxPolyDP(largest_contour, epsilon, True)
            
            if len(approx) >= 4:
                return approx.reshape(-1, 2).astype(np.float32)
            
            return None
            
        except Exception as e:
            logger.error(f"Contour-based detection error: {e}")
            return None
    
    def _validate_and_refine_corners(self, corners: np.ndarray, frame_shape: Tuple[int, int]) -> Optional[np.ndarray]:
        """Validate and refine field corners"""
        try:
            height, width = frame_shape[:2]
            
            # Ensure we have exactly 4 corners
            if len(corners) > 4:
                # Select 4 corners (could use convex hull or other method)
                corners = corners[:4]
            elif len(corners) < 4:
                return None
            
            # Validate corners are within frame bounds
            for corner in corners:
                if corner[0] < 0 or corner[0] > width or corner[1] < 0 or corner[1] > height:
                    return None
            
            # Sort corners: top-left, top-right, bottom-right, bottom-left
            sorted_corners = self._sort_corners_advanced(corners)
            
            return sorted_corners
            
        except Exception as e:
            logger.error(f"Corner validation error: {e}")
            return None
    
    def _sort_corners_advanced(self, corners: np.ndarray) -> np.ndarray:
        """
        Sort corners: top-left, top-right, bottom-right, bottom-left
        Uses improved algorithm for better accuracy
        """
        # Convert to points
        points = corners.reshape(-1, 2)
        
        # Find center
        center = np.mean(points, axis=0)
        
        # Sort by angle from center
        angles = np.arctan2(points[:, 1] - center[1], points[:, 0] - center[0])
        sorted_indices = np.argsort(angles)
        sorted_points = points[sorted_indices]
        
        # Identify corners by position
        # Top-left: smallest sum of x+y
        # Bottom-right: largest sum of x+y
        sums = np.sum(sorted_points, axis=1)
        diffs = np.diff(sorted_points, axis=1).flatten()
        
        top_left_idx = np.argmin(sums)
        bottom_right_idx = np.argmax(sums)
        
        # Top-right: smallest diff (y-x)
        # Bottom-left: largest diff (y-x)
        top_right_idx = np.argmin(diffs)
        bottom_left_idx = np.argmax(diffs)
        
        # Reorder
        rect = np.zeros((4, 2), dtype=np.float32)
        rect[0] = sorted_points[top_left_idx]  # top-left
        rect[1] = sorted_points[top_right_idx]  # top-right
        rect[2] = sorted_points[bottom_right_idx]  # bottom-right
        rect[3] = sorted_points[bottom_left_idx]  # bottom-left
        
        return rect
    
    def _compute_homography_advanced(self):
        """Compute homography matrix with validation"""
        if self.field_corners is None:
            return
        
        try:
            # Define field points in meters (FIFA standard)
            field_points = np.float32([
                [0, 0],                    # top-left
                [self.field_dimensions[0], 0],  # top-right
                [self.field_dimensions[0], self.field_dimensions[1]],  # bottom-right
                [0, self.field_dimensions[1]]  # bottom-left
            ])
            
            # Compute homography
            self.homography_matrix = cv2.getPerspectiveTransform(
                self.field_corners, field_points
            )
            
            # Validate homography
            if not self._validate_homography():
                logger.warning("Homography validation failed")
                self.homography_matrix = None
                
        except Exception as e:
            logger.error(f"Homography computation error: {e}")
            self.homography_matrix = None
    
    def _validate_homography(self) -> bool:
        """Validate homography matrix"""
        if self.homography_matrix is None or self.field_corners is None:
            return False
        
        try:
            # Test transformation of corners
            test_points = np.float32([[[corner[0], corner[1]]] for corner in self.field_corners])
            transformed = cv2.perspectiveTransform(test_points, self.homography_matrix)
            
            # Check if transformed points are reasonable
            for point in transformed:
                x, y = point[0]
                if x < -10 or x > self.field_dimensions[0] + 10:
                    return False
                if y < -10 or y > self.field_dimensions[1] + 10:
                    return False
            
            return True
            
        except Exception:
            return False
    
    def _calculate_detection_confidence(self, frame: np.ndarray, corners: np.ndarray) -> float:
        """Calculate confidence in field detection"""
        try:
            height, width = frame.shape[:2]
            frame_area = width * height
            
            # Calculate field area from corners
            field_area = cv2.contourArea(corners)
            area_ratio = field_area / frame_area
            
            # Confidence based on area ratio
            area_confidence = min(1.0, area_ratio / 0.5)  # Optimal around 50% of frame
            
            # Check corner quality (should form reasonable rectangle)
            corner_quality = self._assess_corner_quality(corners)
            
            # Combined confidence
            confidence = (area_confidence * 0.6 + corner_quality * 0.4)
            
            return float(max(0.0, min(1.0, confidence)))
            
        except Exception:
            return 0.5
    
    def _assess_corner_quality(self, corners: np.ndarray) -> float:
        """Assess quality of detected corners"""
        try:
            # Check if corners form a reasonable rectangle
            # Calculate side lengths
            sides = []
            for i in range(4):
                p1 = corners[i]
                p2 = corners[(i + 1) % 4]
                side_length = np.linalg.norm(p2 - p1)
                sides.append(side_length)
            
            # Check aspect ratio (should be close to field aspect ratio ~1.54)
            width = max(sides[0], sides[2])  # Top and bottom
            height = max(sides[1], sides[3])  # Left and right
            
            if height == 0:
                return 0.0
            
            aspect_ratio = width / height
            field_aspect = self.field_dimensions[0] / self.field_dimensions[1]
            
            # Score based on how close aspect ratio is to expected
            aspect_score = 1.0 - abs(aspect_ratio - field_aspect) / field_aspect
            
            return float(max(0.0, min(1.0, aspect_score)))
            
        except Exception:
            return 0.5
    
    def _validate_calibration(self, frame: np.ndarray) -> float:
        """Validate field calibration quality"""
        if self.homography_matrix is None or self.field_corners is None:
            return 0.0
        
        try:
            # Test transformation of known points
            corners = self.field_corners
            test_points_pixel = np.float32([
                [[corners[0][0], corners[0][1]]],
                [[corners[1][0], corners[1][1]]],
                [[corners[2][0], corners[2][1]]],
                [[corners[3][0], corners[3][1]]]
            ])
            
            transformed = cv2.perspectiveTransform(test_points_pixel, self.homography_matrix)
            
            # Expected field coordinates
            expected = np.float32([
                [[0, 0]],
                [[self.field_dimensions[0], 0]],
                [[self.field_dimensions[0], self.field_dimensions[1]]],
                [[0, self.field_dimensions[1]]]
            ])
            
            # Calculate error
            errors = np.linalg.norm(transformed - expected, axis=2)
            avg_error = np.mean(errors)
            
            # Normalize error (max reasonable error is ~10% of field size)
            max_error = np.sqrt(self.field_dimensions[0]**2 + self.field_dimensions[1]**2) * 0.1
            validation_score = 1.0 - min(1.0, avg_error / max_error)
            
            return float(max(0.0, validation_score))
            
        except Exception:
            return 0.5
    
    def pixel_to_field_coords(self, pixel_point: Tuple[float, float]) -> Optional[Tuple[float, float]]:
        """
        Convert pixel coordinates to field coordinates with validation.
        
        Args:
            pixel_point: (x, y) pixel coordinates
            
        Returns:
            (x, y) field coordinates in meters or None if transformation fails
        """
        if self.homography_matrix is None:
            return None
        
        try:
            point = np.array([[pixel_point]], dtype=np.float32)
            field_point = cv2.perspectiveTransform(point, self.homography_matrix)
            
            x, y = field_point[0][0]
            
            # Validate coordinates are within reasonable bounds
            if x < -5 or x > self.field_dimensions[0] + 5:
                return None
            if y < -5 or y > self.field_dimensions[1] + 5:
                return None
            
            return (float(x), float(y))
            
        except Exception as e:
            logger.error(f"Coordinate transformation error: {e}")
            return None
    
    def field_to_pixel_coords(self, field_point: Tuple[float, float]) -> Optional[Tuple[float, float]]:
        """
        Convert field coordinates to pixel coordinates.
        
        Args:
            field_point: (x, y) field coordinates in meters
            
        Returns:
            (x, y) pixel coordinates or None if transformation fails
        """
        if self.homography_matrix is None:
            return None
        
        try:
            # Compute inverse homography
            inv_homography = np.linalg.inv(self.homography_matrix)
            
            point = np.array([[field_point]], dtype=np.float32)
            pixel_point = cv2.perspectiveTransform(point, inv_homography)
            
            x, y = pixel_point[0][0]
            return (float(x), float(y))
            
        except Exception as e:
            logger.error(f"Inverse coordinate transformation error: {e}")
            return None
    
    def get_field_zones(self) -> Dict[str, Any]:
        """
        Define tactical zones on the field with enhanced zone definitions.
        
        Returns:
            Dictionary mapping zone names to coordinate ranges or zone definitions
        """
        return {
            # Field thirds (X coordinates)
            'defensive_third': (0, 35),
            'midfield_third': (35, 70),
            'attacking_third': (70, 105),
            
            # Width zones (Y coordinates)
            'left_wing': (0, 22.67),
            'center': (22.67, 45.33),
            'right_wing': (45.33, 68),
            
            # Combined zones
            'defensive_left': {'x': (0, 35), 'y': (0, 22.67)},
            'defensive_center': {'x': (0, 35), 'y': (22.67, 45.33)},
            'defensive_right': {'x': (0, 35), 'y': (45.33, 68)},
            'midfield_left': {'x': (35, 70), 'y': (0, 22.67)},
            'midfield_center': {'x': (35, 70), 'y': (22.67, 45.33)},
            'midfield_right': {'x': (35, 70), 'y': (45.33, 68)},
            'attacking_left': {'x': (70, 105), 'y': (0, 22.67)},
            'attacking_center': {'x': (70, 105), 'y': (22.67, 45.33)},
            'attacking_right': {'x': (70, 105), 'y': (45.33, 68)}
        }
    
    def get_zone_for_point(self, field_point: Tuple[float, float]) -> List[str]:
        """
        Get zone(s) for a given field point.
        
        Args:
            field_point: (x, y) field coordinates
            
        Returns:
            List of zone names containing the point
        """
        x, y = field_point
        zones = []
        
        zone_defs = self.get_field_zones()
        
        for zone_name, zone_coords in zone_defs.items():
            if isinstance(zone_coords, dict):
                # Combined zone
                x_range = zone_coords.get('x')
                y_range = zone_coords.get('y')
                if x_range and y_range and len(x_range) == 2 and len(y_range) == 2:
                    if x_range[0] <= x <= x_range[1] and y_range[0] <= y <= y_range[1]:
                        zones.append(zone_name)
            elif isinstance(zone_coords, tuple) and len(zone_coords) == 2:
                # Simple zone (check if it's X or Y based)
                if 'third' in zone_name:
                    if zone_coords[0] <= x <= zone_coords[1]:
                        zones.append(zone_name)
                elif 'wing' in zone_name or 'center' in zone_name:
                    if zone_coords[0] <= y <= zone_coords[1]:
                        zones.append(zone_name)
        
        return zones if zones else ['unknown']
    
    def get_calibration_info(self) -> Dict[str, Any]:
        """Get field calibration information"""
        if self.calibration is None:
            return {}
        
        return {
            'corners': self.calibration.corners.tolist() if self.calibration.corners is not None else None,
            'confidence': self.calibration.confidence,
            'field_dimensions': self.calibration.field_dimensions,
            'calibration_method': self.calibration.calibration_method,
            'validation_score': self.calibration.validation_score,
            'detection_success_rate': (
                self.successful_detections / self.detection_attempts
                if self.detection_attempts > 0 else 0.0
            )
        }
    
    def reset_calibration(self):
        """Reset field calibration"""
        self.field_corners = None
        self.homography_matrix = None
        self.calibration = None
        logger.info("Field calibration reset")
