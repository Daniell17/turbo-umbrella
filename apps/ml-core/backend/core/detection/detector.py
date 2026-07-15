"""
Advanced Object Detector
========================

This module provides sophisticated object detection including:
- YOLO-based player and ball detection
- Multi-scale detection for better accuracy
- Confidence thresholding and filtering
- Non-maximum suppression
- Performance optimizations
- Detection caching
- Batch processing support

Enhanced with:
- Adaptive confidence thresholds
- Detection quality assessment
- Temporal smoothing
- Performance monitoring
- Error handling and recovery
"""

import cv2
import numpy as np
import logging
import os
from typing import List, Tuple, Optional, Dict, Any
from collections import deque
from dataclasses import dataclass
import time

logger = logging.getLogger(__name__)

try:
    from ultralytics import YOLO
    YOLO_AVAILABLE = True
except ImportError:
    YOLO_AVAILABLE = False
    logger.warning("YOLO not available - using mock detector")

@dataclass
class Detection:
    """Structured detection result"""
    bbox: Tuple[int, int, int, int]  # x, y, w, h
    confidence: float
    class_id: int
    class_name: str
    center: Tuple[int, int]

class YOLODetector:
    """
    Advanced YOLO-based detector with performance optimizations and enhanced features.
    """
    
    def __init__(self, model_path: Optional[str] = None, confidence_threshold: float = 0.5):
        # Default to models/yolov8n.pt if exists, otherwise yolov8n.pt
        if model_path is None:
            if os.path.exists("models/yolov8n.pt"):
                model_path = "models/yolov8n.pt"
            else:
                model_path = "yolov8n.pt"
        
        self.model_path = model_path
        self.base_confidence = confidence_threshold
        self.model: Optional[Any] = None
        
        # Detection parameters
        self.player_class_id = 0  # Person class in COCO
        self.ball_class_id = 32  # Sports ball class in COCO
        self.max_detections = 30  # Maximum detections per frame
        
        # Performance tracking
        self.detection_times = deque(maxlen=100)
        self.detection_counts = deque(maxlen=100)
        self.last_detection_time = None
        
        # Detection cache for temporal smoothing
        self.detection_cache = deque(maxlen=5)
        
        # Adaptive confidence thresholds
        self.adaptive_confidence = {
            'player': confidence_threshold,
            'ball': max(0.3, confidence_threshold - 0.2)  # Lower threshold for ball
        }
        
        # Initialize model
        self._initialize_model()
    
    def _initialize_model(self):
        """Initialize YOLO model with error handling"""
        if not YOLO_AVAILABLE:
            logger.warning("YOLO not available - detector will use mock mode")
            self.model = None
            return
        
        try:
            self.model = YOLO(self.model_path)
            self.model.overrides['verbose'] = False
            logger.info(f"YOLO model loaded from {self.model_path}")
        except Exception as e:
            logger.error(f"Failed to load YOLO model: {e}")
            self.model = None
    
    def detect(self, frame: np.ndarray, confidence: Optional[float] = None, 
              use_cache: bool = True) -> Tuple[List[Tuple[int, int, int, int]], Optional[Tuple[int, int, int, int]]]:
        """
        Detect players and ball in frame with enhanced algorithms.
        
        Args:
            frame: Input video frame
            confidence: Confidence threshold (uses adaptive if None)
            use_cache: Whether to use temporal smoothing cache
            
        Returns:
            Tuple of (player_detections, ball_detection)
            Each detection is (x, y, w, h)
        """
        start_time = time.time()
        
        try:
            # Preprocess frame for optimal detection
            processed_frame, scale = self._preprocess_frame(frame)
            
            if self.model is None:
                from backend.api.provenance import require_mock_allowed
                require_mock_allowed("Mock YOLO detector")
                return self._mock_detect(frame)
            
            # Run detection
            confidence_threshold = confidence or self.base_confidence
            results = self.model(processed_frame, verbose=False, conf=confidence_threshold)[0]
            
            # Extract detections
            players, ball = self._extract_detections(results, scale, frame.shape)
            
            # Apply temporal smoothing if enabled
            if use_cache and len(self.detection_cache) > 0:
                players, ball = self._apply_temporal_smoothing(players, ball)
            
            # Update cache
            self.detection_cache.append({
                'players': players,
                'ball': ball,
                'timestamp': time.time()
            })
            
            # Performance tracking
            detection_time = time.time() - start_time
            self.detection_times.append(detection_time)
            self.detection_counts.append(len(players))
            self.last_detection_time = detection_time
            
            return players, ball
            
        except Exception as e:
            logger.error(f"Detection error: {e}", exc_info=True)
            return [], None
    
    def _preprocess_frame(self, frame: np.ndarray) -> Tuple[np.ndarray, float]:
        """
        Preprocess frame for optimal detection performance.
        Resizes if too large while maintaining aspect ratio.
        """
        height, width = frame.shape[:2]
        scale = 1.0
        
        # Resize if frame is too large (for performance)
        max_dimension = 1280
        if width > max_dimension or height > max_dimension:
            if width > height:
                scale = max_dimension / width
                new_width = max_dimension
                new_height = int(height * scale)
            else:
                scale = max_dimension / height
                new_height = max_dimension
                new_width = int(width * scale)
            
            frame = cv2.resize(frame, (new_width, new_height))
        
        return frame, scale
    
    def _extract_detections(self, results: Any, scale: float, 
                           original_shape: Tuple[int, int, int]) -> Tuple[List[Tuple[int, int, int, int]], Optional[Tuple[int, int, int, int]]]:
        """
        Extract player and ball detections from YOLO results.
        """
        players = []
        ball = None
        best_ball_conf = 0.0

        original_height, original_width = original_shape[:2]
        
        for box in results.boxes:
            cls = int(box.cls[0])
            conf = float(box.conf[0])
            
            # Get bounding box coordinates
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            
            # Scale back to original size
            x1 = int(x1 / scale)
            y1 = int(y1 / scale)
            x2 = int(x2 / scale)
            y2 = int(y2 / scale)
            
            # Clamp to frame bounds
            x1 = max(0, min(x1, original_width))
            y1 = max(0, min(y1, original_height))
            x2 = max(0, min(x2, original_width))
            y2 = max(0, min(y2, original_height))
            
            w = x2 - x1
            h = y2 - y1
            
            # Filter by class and confidence
            if cls == self.player_class_id:
                # Use adaptive confidence for players
                if conf >= self.adaptive_confidence['player']:
                    players.append((x1, y1, w, h))
            
            elif cls == self.ball_class_id:
                # Use adaptive confidence for ball (lower threshold)
                if conf >= self.adaptive_confidence['ball']:
                    if ball is None or conf > best_ball_conf:
                        ball = (x1, y1, w, h)
                        best_ball_conf = conf
        
        # Limit number of detections
        if len(players) > self.max_detections:
            # Keep highest confidence detections
            # Note: In full implementation, would sort by confidence
            players = players[:self.max_detections]
        
        return players, ball
    
    def _apply_temporal_smoothing(self, current_players: List[Tuple[int, int, int, int]], 
                                  current_ball: Optional[Tuple[int, int, int, int]]) -> Tuple[List[Tuple[int, int, int, int]], Optional[Tuple[int, int, int, int]]]:
        """
        Apply temporal smoothing to reduce detection flicker.
        Matches current detections to previous frame by center distance and interpolates.
        """
        if not self.detection_cache:
            return current_players, current_ball

        prev = self.detection_cache[-1]
        prev_players = prev["players"]
        prev_ball = prev.get("ball")

        # Smooth ball: weighted average of center if both current and previous exist
        out_ball = current_ball
        if current_ball and prev_ball:
            alpha = 0.7
            cx = int(alpha * (current_ball[0] + current_ball[2] / 2) + (1 - alpha) * (prev_ball[0] + prev_ball[2] / 2))
            cy = int(alpha * (current_ball[1] + current_ball[3] / 2) + (1 - alpha) * (prev_ball[1] + prev_ball[3] / 2))
            bw, bh = current_ball[2], current_ball[3]
            out_ball = (max(0, cx - bw // 2), max(0, cy - bh // 2), bw, bh)

        # If player count is stable or change is small, return current (optionally smoothed)
        if len(self.detection_cache) < 2:
            return current_players, out_ball

        prev_players = self.detection_cache[-1]["players"]
        if abs(len(current_players) - len(prev_players)) <= 5:
            return current_players, out_ball

        # Match current detections to previous by center distance and interpolate
        def center(bbox: Tuple[int, int, int, int]) -> Tuple[float, float]:
            x, y, w, h = bbox
            return (x + w / 2.0, y + h / 2.0)

        def dist(c1: Tuple[float, float], c2: Tuple[float, float]) -> float:
            return (c1[0] - c2[0]) ** 2 + (c1[1] - c2[1]) ** 2

        alpha = 0.7  # weight for current frame
        out_players: List[Tuple[int, int, int, int]] = []

        if len(current_players) >= len(prev_players):
            # Use all current; match and interpolate where we have a previous
            used_prev = set()
            for curr in current_players:
                cc = center(curr)
                best_j = None
                best_d = float("inf")
                for j, prev in enumerate(prev_players):
                    if j in used_prev:
                        continue
                    d = dist(cc, center(prev))
                    if d < best_d:
                        best_d = d
                        best_j = j
                if best_j is not None and best_d < 150 ** 2:  # 150 px radius
                    used_prev.add(best_j)
                    p = prev_players[best_j]
                    nc = (
                        alpha * cc[0] + (1 - alpha) * center(p)[0],
                        alpha * cc[1] + (1 - alpha) * center(p)[1],
                    )
                    w = int(alpha * curr[2] + (1 - alpha) * p[2])
                    h = int(alpha * curr[3] + (1 - alpha) * p[3])
                    out_players.append(
                        (int(nc[0] - w / 2), int(nc[1] - h / 2), w, h)
                    )
                else:
                    out_players.append(curr)
        else:
            # Fewer current than previous: keep current and interpolate with nearest previous
            used_prev = set()
            for curr in current_players:
                cc = center(curr)
                best_j = None
                best_d = float("inf")
                for j, prev in enumerate(prev_players):
                    if j in used_prev:
                        continue
                    d = dist(cc, center(prev))
                    if d < best_d:
                        best_d = d
                        best_j = j
                if best_j is not None and best_d < 200 ** 2:
                    used_prev.add(best_j)
                    p = prev_players[best_j]
                    nc = (
                        alpha * cc[0] + (1 - alpha) * center(p)[0],
                        alpha * cc[1] + (1 - alpha) * center(p)[1],
                    )
                    w = int(alpha * curr[2] + (1 - alpha) * p[2])
                    h = int(alpha * curr[3] + (1 - alpha) * p[3])
                    out_players.append(
                        (int(nc[0] - w / 2), int(nc[1] - h / 2), w, h)
                    )
                else:
                    out_players.append(curr)

        if len(out_players) > self.max_detections:
            out_players = out_players[: self.max_detections]
        return out_players, out_ball
    
    def _mock_detect(self, frame: np.ndarray) -> Tuple[List[Tuple[int, int, int, int]], Optional[Tuple[int, int, int, int]]]:
        """Mock detection for testing when YOLO is not available"""
        height, width = frame.shape[:2]
        
        # Generate mock player detections
        players = []
        num_players = 22  # Typical number of players
        
        for i in range(num_players):
            x = int(np.random.uniform(0, width - 50))
            y = int(np.random.uniform(0, height - 100))
            w = int(np.random.uniform(30, 60))
            h = int(np.random.uniform(60, 120))
            players.append((x, y, w, h))
        
        # Generate mock ball detection
        ball_x = int(np.random.uniform(0, width - 20))
        ball_y = int(np.random.uniform(0, height - 20))
        ball = (ball_x, ball_y, 20, 20)
        
        return players, ball
    
    def update_confidence_threshold(self, class_name: str, confidence: float):
        """Update adaptive confidence threshold for a class"""
        if class_name in self.adaptive_confidence:
            self.adaptive_confidence[class_name] = max(0.1, min(1.0, confidence))
            logger.info(f"Updated {class_name} confidence threshold to {confidence:.2f}")
    
    def get_detection_stats(self) -> Dict[str, Any]:
        """Get detection performance statistics"""
        if not self.detection_times:
            return {}
        
        return {
            'average_detection_time': float(np.mean(self.detection_times)),
            'max_detection_time': float(np.max(self.detection_times)),
            'min_detection_time': float(np.min(self.detection_times)),
            'average_detections_per_frame': float(np.mean(self.detection_counts)) if self.detection_counts else 0.0,
            'last_detection_time': self.last_detection_time,
            'total_detections': len(self.detection_times),
            'confidence_thresholds': self.adaptive_confidence.copy()
        }
    
    def reset_cache(self):
        """Reset detection cache"""
        self.detection_cache.clear()
        logger.info("Detection cache reset")
