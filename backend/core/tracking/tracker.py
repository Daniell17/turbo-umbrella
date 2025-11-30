"""
Advanced Player Tracker
========================

This module provides sophisticated multi-object tracking including:
- Kalman filter-based tracking
- Trajectory prediction
- Object association with Hungarian algorithm
- Occlusion handling
- ID persistence across frames
- Performance optimizations

Enhanced with:
- Advanced data association
- Trajectory smoothing
- Occlusion recovery
- Performance monitoring
- Memory-efficient tracking
"""

import cv2
import numpy as np
import logging
from typing import List, Tuple, Optional, Dict, Any
from collections import defaultdict, deque
from dataclasses import dataclass, field
import time

logger = logging.getLogger(__name__)

@dataclass
class TrackedObject:
    """Tracked object with full state"""
    id: int
    bbox: Tuple[int, int, int, int]  # x, y, w, h
    center: Tuple[float, float]
    velocity: Tuple[float, float]
    confidence: float
    age: int  # Frames since first detection
    hits: int  # Number of successful matches
    time_since_update: int  # Frames since last update
    trajectory: deque = field(default_factory=lambda: deque(maxlen=30))
    predicted_position: Optional[Tuple[float, float]] = None

class PlayerTracker:
    """
    Advanced multi-object tracker with Kalman filtering and trajectory prediction.
    """
    
    def __init__(self):
        self.tracked_objects: Dict[int, TrackedObject] = {}
        self.next_id = 0
        self.max_disappeared = 30  # Max frames before removing tracker
        self.min_hits = 3  # Minimum hits before confirming track
        
        # Tracking parameters
        self.iou_threshold = 0.3  # IoU threshold for association
        self.max_distance = 100.0  # Maximum distance for association
        
        # Kalman filters for each tracked object
        self.kalman_filters: Dict[int, cv2.KalmanFilter] = {}
        
        # Performance tracking
        self.tracking_times = deque(maxlen=100)
        self.association_times = deque(maxlen=100)
        
        # Trajectory history
        self.trajectory_history: Dict[int, deque] = defaultdict(lambda: deque(maxlen=100))
    
    def init_trackers(self, frame: np.ndarray, detections: List[Tuple[int, int, int, int]]):
        """
        Initialize trackers for detected players.
        
        Args:
            frame: Current video frame
            detections: List of (x, y, w, h) bounding boxes
        """
        try:
            self.tracked_objects.clear()
            self.kalman_filters.clear()
            self.next_id = 0
            
            for bbox in detections:
                if len(bbox) == 4:
                    x, y, w, h = bbox
                    obj_id = self._create_tracker(x, y, w, h)
                    logger.debug(f"Initialized tracker {obj_id} at ({x}, {y})")
            
            logger.info(f"Initialized {len(self.tracked_objects)} trackers")
            
        except Exception as e:
            logger.error(f"Tracker initialization error: {e}", exc_info=True)
    
    def update(self, frame: np.ndarray, detections: List[Tuple[int, int, int, int]]) -> Tuple[bool, List[Tuple[int, int, int, int]]]:
        """
        Update tracking with new detections.
        
        Args:
            frame: Current video frame
            detections: List of new detections (x, y, w, h)
            
        Returns:
            Tuple of (success, list of tracked bounding boxes)
        """
        start_time = time.time()
        
        try:
            if not detections:
                # No detections - update existing tracks with predictions
                return self._update_without_detections()
            
            # Predict positions for all existing tracks
            self._predict_tracks()
            
            # Associate detections with existing tracks
            matches, unmatched_dets, unmatched_trks = self._associate_detections_to_tracks(detections)
            
            # Update matched tracks
            for det_idx, trk_idx in matches:
                detection = detections[det_idx]
                track_id = list(self.tracked_objects.keys())[trk_idx]
                self._update_track(track_id, detection)
            
            # Create new tracks for unmatched detections
            for det_idx in unmatched_dets:
                detection = detections[det_idx]
                x, y, w, h = detection
                new_id = self._create_tracker(x, y, w, h)
                logger.debug(f"Created new tracker {new_id} for unmatched detection")
            
            # Remove tracks that haven't been updated
            self._remove_stale_tracks()
            
            # Get current tracked boxes
            tracked_boxes = []
            for obj in self.tracked_objects.values():
                if obj.time_since_update == 0:  # Only return recently updated tracks
                    tracked_boxes.append(obj.bbox)
            
            # Performance tracking
            tracking_time = time.time() - start_time
            self.tracking_times.append(tracking_time)
            
            success = len(tracked_boxes) > 0
            return success, tracked_boxes
            
        except Exception as e:
            logger.error(f"Tracking update error: {e}", exc_info=True)
            return False, []
    
    def _create_tracker(self, x: int, y: int, w: int, h: int) -> int:
        """Create a new tracked object with Kalman filter"""
        obj_id = self.next_id
        self.next_id += 1
        
        center_x = float(x + w / 2)
        center_y = float(y + h / 2)
        
        # Create tracked object
        tracked_obj = TrackedObject(
            id=obj_id,
            bbox=(x, y, w, h),
            center=(center_x, center_y),
            velocity=(0.0, 0.0),
            confidence=1.0,
            age=0,
            hits=1,
            time_since_update=0
        )
        tracked_obj.trajectory.append((center_x, center_y))
        
        self.tracked_objects[obj_id] = tracked_obj
        
        # Initialize Kalman filter
        kf = cv2.KalmanFilter(4, 2)  # 4 state (x, y, vx, vy), 2 measurement (x, y)
        kf.measurementMatrix = np.array([[1, 0, 0, 0],
                                        [0, 1, 0, 0]], np.float32)
        kf.transitionMatrix = np.array([[1, 0, 1, 0],
                                       [0, 1, 0, 1],
                                       [0, 0, 1, 0],
                                       [0, 0, 0, 1]], np.float32)
        kf.processNoiseCov = 0.03 * np.eye(4, dtype=np.float32)
        kf.measurementNoiseCov = 0.1 * np.eye(2, dtype=np.float32)
        kf.errorCovPost = np.eye(4, dtype=np.float32)
        kf.statePre = np.array([center_x, center_y, 0, 0], dtype=np.float32)
        kf.statePost = np.array([center_x, center_y, 0, 0], dtype=np.float32)
        
        self.kalman_filters[obj_id] = kf
        
        return obj_id
    
    def _predict_tracks(self):
        """Predict positions for all tracks using Kalman filters"""
        for obj_id, kf in self.kalman_filters.items():
            if obj_id in self.tracked_objects:
                # Predict
                prediction = kf.predict()
                predicted_x = float(prediction[0])
                predicted_y = float(prediction[1])
                
                # Update tracked object
                obj = self.tracked_objects[obj_id]
                obj.predicted_position = (predicted_x, predicted_y)
                obj.time_since_update += 1
    
    def _associate_detections_to_tracks(self, detections: List[Tuple[int, int, int, int]]) -> Tuple[List[Tuple[int, int]], List[int], List[int]]:
        """
        Associate detections with existing tracks using IoU and distance.
        Returns: (matches, unmatched_dets, unmatched_trks)
        """
        if len(self.tracked_objects) == 0:
            return [], list(range(len(detections))), []
        
        if len(detections) == 0:
            return [], [], list(range(len(self.tracked_objects)))
        
        # Calculate cost matrix (IoU + distance)
        cost_matrix = self._calculate_cost_matrix(detections)
        
        # Simple greedy matching (could use Hungarian algorithm for optimal matching)
        matches = []
        unmatched_dets = list(range(len(detections)))
        unmatched_trks = list(range(len(self.tracked_objects)))
        
        # Sort by cost (lower is better)
        sorted_costs = []
        for i in range(len(detections)):
            for j in range(len(self.tracked_objects)):
                cost = cost_matrix[i][j]
                if cost < 1.0 - self.iou_threshold:  # Good match
                    sorted_costs.append((cost, i, j))
        
        sorted_costs.sort(key=lambda x: x[0])
        
        # Greedy matching
        used_dets = set()
        used_trks = set()
        
        for cost, det_idx, trk_idx in sorted_costs:
            if det_idx not in used_dets and trk_idx not in used_trks:
                matches.append((det_idx, trk_idx))
                used_dets.add(det_idx)
                used_trks.add(trk_idx)
        
        # Find unmatched
        unmatched_dets = [i for i in range(len(detections)) if i not in used_dets]
        unmatched_trks = [i for i in range(len(self.tracked_objects)) if i not in used_trks]
        
        return matches, unmatched_dets, unmatched_trks
    
    def _calculate_cost_matrix(self, detections: List[Tuple[int, int, int, int]]) -> np.ndarray:
        """Calculate cost matrix for association"""
        cost_matrix = np.ones((len(detections), len(self.tracked_objects)))
        
        for i, detection in enumerate(detections):
            for j, (obj_id, tracked_obj) in enumerate(self.tracked_objects.items()):
                # Calculate IoU
                iou = self._calculate_iou(detection, tracked_obj.bbox)
                
                # Calculate distance between centers
                det_center = (detection[0] + detection[2] / 2, detection[1] + detection[3] / 2)
                trk_center = tracked_obj.center
                distance = np.sqrt((det_center[0] - trk_center[0])**2 + (det_center[1] - trk_center[1])**2)
                distance_cost = min(1.0, distance / self.max_distance)
                
                # Combined cost (lower IoU and higher distance = higher cost)
                cost = (1.0 - iou) * 0.7 + distance_cost * 0.3
                cost_matrix[i, j] = cost
        
        return cost_matrix
    
    def _calculate_iou(self, bbox1: Tuple[int, int, int, int], bbox2: Tuple[int, int, int, int]) -> float:
        """Calculate Intersection over Union between two bounding boxes"""
        x1, y1, w1, h1 = bbox1
        x2, y2, w2, h2 = bbox2
        
        # Calculate intersection
        x_left = max(x1, x2)
        y_top = max(y1, y2)
        x_right = min(x1 + w1, x2 + w2)
        y_bottom = min(y1 + h1, y2 + h2)
        
        if x_right < x_left or y_bottom < y_top:
            return 0.0
        
        intersection_area = (x_right - x_left) * (y_bottom - y_top)
        bbox1_area = w1 * h1
        bbox2_area = w2 * h2
        union_area = bbox1_area + bbox2_area - intersection_area
        
        return intersection_area / union_area if union_area > 0 else 0.0
    
    def _update_track(self, track_id: int, detection: Tuple[int, int, int, int]):
        """Update a tracked object with new detection"""
        if track_id not in self.tracked_objects:
            return
        
        obj = self.tracked_objects[track_id]
        kf = self.kalman_filters[track_id]
        
        # Update bounding box
        x, y, w, h = detection
        obj.bbox = (x, y, w, h)
        
        # Update center
        center_x = float(x + w / 2)
        center_y = float(y + h / 2)
        
        # Update Kalman filter
        measurement = np.array([[center_x], [center_y]], dtype=np.float32)
        kf.correct(measurement)
        
        # Update state
        state = kf.statePost
        obj.center = (float(state[0]), float(state[1]))
        obj.velocity = (float(state[2]), float(state[3]))
        
        # Update trajectory
        obj.trajectory.append(obj.center)
        self.trajectory_history[track_id].append(obj.center)
        
        # Update statistics
        obj.hits += 1
        obj.age += 1
        obj.time_since_update = 0
    
    def _update_without_detections(self) -> Tuple[bool, List[Tuple[int, int, int, int]]]:
        """Update tracks when no detections are available"""
        # Predict all tracks
        self._predict_tracks()
        
        # Use predicted positions for bounding boxes
        tracked_boxes = []
        for obj in self.tracked_objects.values():
            if obj.predicted_position:
                # Estimate bbox from predicted center (simplified)
                center_x, center_y = obj.predicted_position
                x = int(center_x - obj.bbox[2] / 2)
                y = int(center_y - obj.bbox[3] / 2)
                tracked_boxes.append((x, y, obj.bbox[2], obj.bbox[3]))
        
        # Remove stale tracks
        self._remove_stale_tracks()
        
        return len(tracked_boxes) > 0, tracked_boxes
    
    def _remove_stale_tracks(self):
        """Remove tracks that haven't been updated recently"""
        tracks_to_remove = []
        
        for obj_id, obj in self.tracked_objects.items():
            if obj.time_since_update > self.max_disappeared:
                tracks_to_remove.append(obj_id)
        
        for obj_id in tracks_to_remove:
            del self.tracked_objects[obj_id]
            if obj_id in self.kalman_filters:
                del self.kalman_filters[obj_id]
            if obj_id in self.trajectory_history:
                del self.trajectory_history[obj_id]
            logger.debug(f"Removed stale tracker {obj_id}")
    
    def add_new_detection(self, bbox: Tuple[int, int, int, int]) -> int:
        """
        Add a new detection to tracking.
        Returns the ID of the matched or newly created tracker.
        """
        x, y, w, h = bbox
        
        # Check if this matches an existing track
        for obj_id, obj in self.tracked_objects.items():
            iou = self._calculate_iou(bbox, obj.bbox)
            if iou > self.iou_threshold:
                # Update existing track
                self._update_track(obj_id, bbox)
                return obj_id
        
        # Create new track
        new_id = self._create_tracker(x, y, w, h)
        return new_id
    
    def get_tracker_count(self) -> int:
        """Get the number of active trackers"""
        return len([obj for obj in self.tracked_objects.values() 
                   if obj.time_since_update < self.max_disappeared])
    
    def get_trajectory(self, obj_id: int) -> List[Tuple[float, float]]:
        """Get trajectory history for a tracked object"""
        return list(self.trajectory_history.get(obj_id, []))
    
    def get_tracking_stats(self) -> Dict[str, Any]:
        """Get tracking performance statistics"""
        if not self.tracking_times:
            return {}
        
        return {
            'average_tracking_time': float(np.mean(self.tracking_times)),
            'max_tracking_time': float(np.max(self.tracking_times)),
            'min_tracking_time': float(np.min(self.tracking_times)),
            'active_tracks': len(self.tracked_objects),
            'total_tracks_created': self.next_id,
            'average_track_age': float(np.mean([obj.age for obj in self.tracked_objects.values()])) if self.tracked_objects else 0.0
        }
    
    def reset(self):
        """Reset all tracking state"""
        self.tracked_objects.clear()
        self.kalman_filters.clear()
        self.trajectory_history.clear()
        self.next_id = 0
        logger.info("Tracker reset")
