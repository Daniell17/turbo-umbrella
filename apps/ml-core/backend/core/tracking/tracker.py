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

try:
    from scipy.optimize import linear_sum_assignment
    SCIPY_AVAILABLE = True
except ImportError:
    SCIPY_AVAILABLE = False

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
    smoothed_center: Optional[Tuple[float, float]] = None  # EMA for output smoothing
    team_id: Optional[int] = None  # 0 or 1 for team assignment, None if unassigned
    dominant_color: Optional[Tuple[int, int, int]] = None  # Jersey color (HSV)

class PlayerTracker:
    """
    Advanced multi-object tracker with Kalman filtering and trajectory prediction.
    Uses Hungarian algorithm for optimal detection-to-track association.
    """
    
    def __init__(self, distance_gate_pixels: float = 150.0, output_smoothing_alpha: float = 0.0):
        self.tracked_objects: Dict[int, TrackedObject] = {}
        self.next_id = 0
        self.max_disappeared = 30  # Max frames before removing tracker
        self.min_hits = 3  # Minimum hits before confirming track
        
        # Tracking parameters
        self.iou_threshold = 0.3  # IoU threshold for association
        self.max_distance = 100.0  # Maximum distance for cost normalization
        self.distance_gate_pixels = distance_gate_pixels  # Reject assignments beyond this (px)
        
        # Optional trajectory smoothing on reported positions (0 = disabled)
        self.output_smoothing_alpha = output_smoothing_alpha  # EMA weight for current observation
        
        # Kalman filters for each tracked object
        self.kalman_filters: Dict[int, cv2.KalmanFilter] = {}
        
        # Performance tracking
        self.tracking_times = deque(maxlen=100)
        self.association_times = deque(maxlen=100)
        
        # Trajectory history
        self.trajectory_history: Dict[int, deque] = defaultdict(lambda: deque(maxlen=100))
        
        # Team assignment throttle
        self._team_assign_counter: int = 0
    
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
            
            # ID persistence: return boxes for updated tracks OR confirmed tracks within max_disappeared
            tracked_boxes = self._get_tracked_boxes()
            
            # Periodically assign teams (every 10 frames) if enough confirmed tracks
            self._team_assign_counter += 1
            confirmed = [o for o in self.tracked_objects.values() if o.hits >= self.min_hits]
            if confirmed and self._team_assign_counter % 10 == 0:
                self.assign_teams(frame)
            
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
        tracked_obj.smoothed_center = (center_x, center_y)
        
        self.tracked_objects[obj_id] = tracked_obj
        
        # Initialize Kalman filter (reduced process noise for smoother dynamics)
        kf = cv2.KalmanFilter(4, 2)  # 4 state (x, y, vx, vy), 2 measurement (x, y)
        kf.measurementMatrix = np.array([[1, 0, 0, 0],
                                        [0, 1, 0, 0]], np.float32)
        kf.transitionMatrix = np.array([[1, 0, 1, 0],
                                       [0, 1, 0, 1],
                                       [0, 0, 1, 0],
                                       [0, 0, 0, 1]], np.float32)
        kf.processNoiseCov = 0.02 * np.eye(4, dtype=np.float32)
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
        Uses Hungarian algorithm for globally optimal assignment; applies distance gate.
        Returns: (matches, unmatched_dets, unmatched_trks)
        """
        if len(self.tracked_objects) == 0:
            return [], list(range(len(detections))), []
        
        if len(detections) == 0:
            return [], [], list(range(len(self.tracked_objects)))
        
        cost_matrix, distance_matrix = self._calculate_cost_matrix_with_distances(detections)
        
        if SCIPY_AVAILABLE:
            # Optimal assignment via Hungarian algorithm
            det_indices, trk_indices = linear_sum_assignment(cost_matrix)
            matches = []
            unmatched_dets = set(range(len(detections)))
            unmatched_trks = set(range(len(self.tracked_objects)))
            track_ids = list(self.tracked_objects.keys())
            for det_idx, trk_idx in zip(det_indices, trk_indices):
                dist = distance_matrix[det_idx, trk_idx]
                if dist <= self.distance_gate_pixels and cost_matrix[det_idx, trk_idx] < 1.0:
                    matches.append((int(det_idx), int(trk_idx)))
                    unmatched_dets.discard(det_idx)
                    unmatched_trks.discard(trk_idx)
            unmatched_dets = list(unmatched_dets)
            unmatched_trks = list(unmatched_trks)
        else:
            # Fallback: greedy matching with distance gate
            matches = []
            unmatched_dets = list(range(len(detections)))
            unmatched_trks = list(range(len(self.tracked_objects)))
            sorted_costs = []
            for i in range(len(detections)):
                for j in range(len(self.tracked_objects)):
                    if distance_matrix[i, j] <= self.distance_gate_pixels and cost_matrix[i, j] < 1.0:
                        sorted_costs.append((cost_matrix[i, j], i, j))
            sorted_costs.sort(key=lambda x: x[0])
            used_dets = set()
            used_trks = set()
            for cost, det_idx, trk_idx in sorted_costs:
                if det_idx not in used_dets and trk_idx not in used_trks:
                    matches.append((det_idx, trk_idx))
                    used_dets.add(det_idx)
                    used_trks.add(trk_idx)
            unmatched_dets = [i for i in range(len(detections)) if i not in used_dets]
            unmatched_trks = [j for j in range(len(self.tracked_objects)) if j not in used_trks]
        
        return matches, unmatched_dets, unmatched_trks
    
    def _calculate_cost_matrix(self, detections: List[Tuple[int, int, int, int]]) -> np.ndarray:
        """Calculate cost matrix for association (legacy)."""
        cost_matrix, _ = self._calculate_cost_matrix_with_distances(detections)
        return cost_matrix
    
    def _calculate_cost_matrix_with_distances(
        self, detections: List[Tuple[int, int, int, int]]
    ) -> Tuple[np.ndarray, np.ndarray]:
        """Calculate cost matrix and pairwise center distances for association and gating."""
        n_det = len(detections)
        n_trk = len(self.tracked_objects)
        cost_matrix = np.ones((n_det, n_trk), dtype=np.float64)
        distance_matrix = np.full((n_det, n_trk), np.inf, dtype=np.float64)
        
        track_ids = list(self.tracked_objects.keys())
        for i, detection in enumerate(detections):
            det_center = (detection[0] + detection[2] / 2, detection[1] + detection[3] / 2)
            for j, obj_id in enumerate(track_ids):
                tracked_obj = self.tracked_objects[obj_id]
                iou = self._calculate_iou(detection, tracked_obj.bbox)
                trk_center = tracked_obj.center
                distance = np.sqrt(
                    (det_center[0] - trk_center[0]) ** 2 + (det_center[1] - trk_center[1]) ** 2
                )
                distance_matrix[i, j] = distance
                distance_cost = min(1.0, distance / self.max_distance)
                cost = (1.0 - iou) * 0.7 + distance_cost * 0.3
                cost_matrix[i, j] = cost
        
        return cost_matrix, distance_matrix
    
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
        
        # Optional output smoothing: EMA on reported center
        if self.output_smoothing_alpha > 0 and obj.smoothed_center is not None:
            alpha = self.output_smoothing_alpha
            sx, sy = obj.smoothed_center
            obj.smoothed_center = (
                alpha * obj.center[0] + (1.0 - alpha) * sx,
                alpha * obj.center[1] + (1.0 - alpha) * sy,
            )
        else:
            obj.smoothed_center = (obj.center[0], obj.center[1])
        
        # Update trajectory
        obj.trajectory.append(obj.center)
        self.trajectory_history[track_id].append(obj.center)
        
        # Update statistics
        obj.hits += 1
        obj.age += 1
        obj.time_since_update = 0
    
    def _get_tracked_boxes(self) -> List[Tuple[int, int, int, int]]:
        """
        Return bounding boxes for all active tracks: updated this frame or confirmed
        and within max_disappeared (use predicted bbox for latter). Optionally use
        smoothed center for output.
        """
        result = []
        for obj in self.tracked_objects.values():
            if obj.time_since_update == 0:
                if self.output_smoothing_alpha > 0 and obj.smoothed_center is not None:
                    cx, cy = obj.smoothed_center
                    w, h = obj.bbox[2], obj.bbox[3]
                    result.append((int(cx - w / 2), int(cy - h / 2), w, h))
                else:
                    result.append(obj.bbox)
            elif obj.hits >= self.min_hits and obj.time_since_update <= self.max_disappeared:
                if obj.predicted_position:
                    center_x, center_y = obj.predicted_position
                    x = int(center_x - obj.bbox[2] / 2)
                    y = int(center_y - obj.bbox[3] / 2)
                    result.append((x, y, obj.bbox[2], obj.bbox[3]))
        return result
    
    def _update_without_detections(self) -> Tuple[bool, List[Tuple[int, int, int, int]]]:
        """Update tracks when no detections are available"""
        self._predict_tracks()
        self._remove_stale_tracks()
        tracked_boxes = self._get_tracked_boxes()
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
    
    def assign_teams(self, frame: np.ndarray) -> None:
        """
        Cluster tracked objects into two teams based on dominant jersey color.
        Uses k-means (k=2) on the mean HSV color of each player's central bbox region.
        Requires at least 4 tracked objects; otherwise team_id is left as None.
        """
        try:
            obj_ids: List[int] = []
            colors: List[np.ndarray] = []
            h, w = frame.shape[:2]

            for obj_id, obj in self.tracked_objects.items():
                bx, by, bw, bh = obj.bbox
                # Clamp bbox to frame bounds
                x1 = max(0, bx)
                y1 = max(0, by)
                x2 = min(w, bx + bw)
                y2 = min(h, by + bh)
                if x2 <= x1 or y2 <= y1:
                    continue

                # Extract central 50 % of the bbox region
                cw, ch = x2 - x1, y2 - y1
                cx1 = x1 + cw // 4
                cy1 = y1 + ch // 4
                cx2 = x1 + 3 * cw // 4
                cy2 = y1 + 3 * ch // 4
                if cx2 <= cx1 or cy2 <= cy1:
                    continue

                region = frame[cy1:cy2, cx1:cx2]
                if region.size == 0:
                    continue

                hsv_region = cv2.cvtColor(region, cv2.COLOR_BGR2HSV)
                mean_color = hsv_region.mean(axis=(0, 1)).astype(np.float32)
                obj.dominant_color = (int(mean_color[0]), int(mean_color[1]), int(mean_color[2]))
                obj_ids.append(obj_id)
                colors.append(mean_color)

            if len(colors) < 4:
                return

            data = np.array(colors, dtype=np.float32)
            criteria = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
            _, labels, _ = cv2.kmeans(data, 2, None, criteria, 5, cv2.KMEANS_PP_CENTERS)

            for idx, obj_id in enumerate(obj_ids):
                self.tracked_objects[obj_id].team_id = int(labels[idx][0])

        except Exception as e:
            logger.error(f"Team assignment error: {e}", exc_info=True)

    def get_team_positions(self) -> Dict[int, List[Tuple[float, float]]]:
        """Return center positions grouped by team_id for objects with an assigned team."""
        teams: Dict[int, List[Tuple[float, float]]] = {0: [], 1: []}
        for obj in self.tracked_objects.values():
            if obj.team_id is not None:
                teams[obj.team_id].append(obj.center)
        return teams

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
