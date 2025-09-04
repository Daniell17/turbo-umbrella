import cv2
import numpy as np
from typing import List, Tuple, Optional

class PlayerTracker:
    def __init__(self):
        self.tracked_objects = []  # List of (id, bbox, frame_count) tuples
        self.next_id = 0
        self.max_disappeared = 30  # Max frames before removing a tracker
        
    def _calculate_iou(self, bbox1, bbox2):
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

    def init_trackers(self, frame, detections):
        """Initialize trackers for detected players"""
        self.tracked_objects = []
        self.next_id = 0
        
        for bbox in detections:
            # Convert bbox to (x, y, w, h) format if needed
            if len(bbox) == 4:
                x, y, w, h = bbox
                bbox_tuple = (int(x), int(y), int(w), int(h))
            else:
                bbox_tuple = tuple(map(int, bbox))
            
            # Add new tracked object
            self.tracked_objects.append({
                'id': self.next_id,
                'bbox': bbox_tuple,
                'disappeared': 0,
                'last_seen': 0
            })
            self.next_id += 1

    def update(self, frame):
        """Update tracking for current frame"""
        if not self.tracked_objects:
            return False, []
        
        # For now, return the last known positions
        # In a full implementation, you would use object detection here
        # to update the bounding boxes based on new detections
        
        current_boxes = []
        for obj in self.tracked_objects:
            if obj['disappeared'] < self.max_disappeared:
                current_boxes.append(obj['bbox'])
                obj['disappeared'] += 1
            else:
                # Remove objects that have disappeared for too long
                continue
        
        # Filter out objects that have disappeared
        self.tracked_objects = [obj for obj in self.tracked_objects 
                              if obj['disappeared'] < self.max_disappeared]
        
        success = len(current_boxes) > 0
        return success, current_boxes

    def get_tracker_count(self):
        """Get the number of active trackers"""
        return len([obj for obj in self.tracked_objects 
                   if obj['disappeared'] < self.max_disappeared])

    def add_new_detection(self, bbox):
        """Add a new detection to tracking"""
        bbox_tuple = tuple(map(int, bbox))
        
        # Check if this is a new object or an existing one
        for obj in self.tracked_objects:
            if self._calculate_iou(obj['bbox'], bbox_tuple) > 0.3:  # IOU threshold
                obj['bbox'] = bbox_tuple
                obj['disappeared'] = 0
                return obj['id']
        
        # If no match found, add as new object
        new_obj = {
            'id': self.next_id,
            'bbox': bbox_tuple,
            'disappeared': 0,
            'last_seen': 0
        }
        self.tracked_objects.append(new_obj)
        self.next_id += 1
        return new_obj['id']
