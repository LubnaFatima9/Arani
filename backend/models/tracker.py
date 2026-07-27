import numpy as np
from typing import Dict, List, Optional, Tuple
from collections import deque


class FaceTracker:
    """Track faces across frames to maintain consistent IDs and reduce flickering"""
    
    def __init__(self, max_age: int = 45, min_hits: int = 2, iou_threshold: float = 0.3):
        """
        Args:
            max_age: Maximum frames to keep a track without detection (increased to 45 for better persistence)
            min_hits: Minimum number of hits before track is confirmed (reduced to 2 for faster tracking)
            iou_threshold: Minimum IoU for matching detections to tracks
        """
        self.max_age = max_age
        self.min_hits = min_hits
        self.iou_threshold = iou_threshold
        
        self.tracks: Dict[int, Track] = {}
        self.next_id = 1
        self.frame_count = 0
        
        # Face gallery: store MULTIPLE snapshots per track (capture frequently, filter later)
        self.face_gallery: Dict[int, List[Dict]] = {}  # track_id -> [{img, bbox, timestamp, name}, ...]
        
        # DEMOGRAPHIC SMOOTHING: Store multiple samples per track for temporal averaging
        self.demographic_samples: Dict[int, List[Dict]] = {}  # track_id -> [{age, gender, confidence, occlusion}, ...]
        self.demographic_extracted: set = set()  # Track IDs that already have demographics extracted
    
    def update(self, detections: List[Dict]) -> List[Dict]:
        """
        Update tracks with new detections
        
        Args:
            detections: List of detection dicts with 'bbox', 'confidence', etc.
        
        Returns:
            List of tracked detections with 'track_id' added
        """
        self.frame_count += 1
        
        # Match detections to existing tracks
        matched_tracks, unmatched_detections = self._match_detections(detections)
        
        # Update matched tracks
        for track_id, detection in matched_tracks:
            self.tracks[track_id].update(detection, self.frame_count)
        
        # Create new tracks for unmatched detections
        for detection in unmatched_detections:
            track_id = self.next_id
            self.next_id += 1
            self.tracks[track_id] = Track(track_id, detection, self.frame_count)
        
        # Remove old tracks
        self._remove_old_tracks()
        
        # Get confirmed tracks
        tracked_detections = []
        for track_id, track in self.tracks.items():
            if track.hits >= self.min_hits or self.frame_count <= self.min_hits:
                detection = track.get_detection()
                detection['track_id'] = track_id
                detection['age'] = self.frame_count - track.last_update
                tracked_detections.append(detection)
        
        return tracked_detections
    
    def _match_detections(self, detections: List[Dict]) -> Tuple[List[Tuple[int, Dict]], List[Dict]]:
        """Match detections to existing tracks using IoU"""
        if len(self.tracks) == 0:
            return [], detections
        
        if len(detections) == 0:
            return [], []
        
        # Calculate IoU matrix
        track_ids = list(self.tracks.keys())
        iou_matrix = np.zeros((len(track_ids), len(detections)))
        
        for i, track_id in enumerate(track_ids):
            track_bbox = self.tracks[track_id].predicted_bbox
            for j, detection in enumerate(detections):
                iou_matrix[i, j] = self._calculate_iou(track_bbox, detection['bbox'])
        
        # Greedy matching (simple but effective)
        matched_tracks = []
        unmatched_detections = list(range(len(detections)))
        matched_track_indices = []
        
        while True:
            # Find best match
            if iou_matrix.size == 0:
                break
            
            max_iou = iou_matrix.max()
            if max_iou < self.iou_threshold:
                break
            
            track_idx, det_idx = np.unravel_index(iou_matrix.argmax(), iou_matrix.shape)
            
            # Add match
            track_id = track_ids[track_idx]
            matched_tracks.append((track_id, detections[det_idx]))
            
            # Remove from unmatched
            if det_idx in unmatched_detections:
                unmatched_detections.remove(det_idx)
            matched_track_indices.append(track_idx)
            
            # Set row and column to -1
            iou_matrix[track_idx, :] = -1
            iou_matrix[:, det_idx] = -1
        
        # Get unmatched detections
        unmatched_dets = [detections[i] for i in unmatched_detections]
        
        return matched_tracks, unmatched_dets
    
    def _calculate_iou(self, box1: List[int], box2: List[int]) -> float:
        """Calculate Intersection over Union"""
        x1_1, y1_1, x2_1, y2_1 = box1
        x1_2, y1_2, x2_2, y2_2 = box2
        
        # Intersection
        x1_i = max(x1_1, x1_2)
        y1_i = max(y1_1, y1_2)
        x2_i = min(x2_1, x2_2)
        y2_i = min(y2_1, y2_2)
        
        if x2_i < x1_i or y2_i < y1_i:
            return 0.0
        
        intersection = (x2_i - x1_i) * (y2_i - y1_i)
        
        # Union
        area1 = (x2_1 - x1_1) * (y2_1 - y1_1)
        area2 = (x2_2 - x1_2) * (y2_2 - y1_2)
        union = area1 + area2 - intersection
        
        return intersection / union if union > 0 else 0.0
    
    def _remove_old_tracks(self):
        """Remove tracks that haven't been updated recently"""
        to_remove = []
        for track_id, track in self.tracks.items():
            if self.frame_count - track.last_update > self.max_age:
                to_remove.append(track_id)
        
        for track_id in to_remove:
            del self.tracks[track_id]
    
    def predict_tracks(self) -> List[Dict]:
        """
        Predict current track positions without new detections
        Used for in-between frames when we don't run detector (FAST!)
        Returns list of predicted detections from active tracks
        """
        predictions = []
        for track in self.tracks.values():
            if self.frame_count - track.last_update < self.max_age:
                # Use last known bbox as prediction
                predictions.append({
                    'bbox': list(track.bbox),
                    'confidence': 0.8,  # Tracked confidence
                    'track_id': track.track_id
                })
        return predictions
    
    def get_current_tracks(self) -> List[Dict]:
        """
        Get current tracks as detections without updating
        Used for skipped frames to maintain smooth display
        Only returns tracks that are still valid (not too old)
        """
        tracked_detections = []
        for track_id, track in self.tracks.items():
            # Check if track is still valid (not expired)
            age = self.frame_count - track.last_update
            if track.hits >= self.min_hits and age <= self.max_age:
                detection = track.get_detection()
                detection['track_id'] = track_id
                detection['age'] = age
                tracked_detections.append(detection)
        return tracked_detections
    
    def reset(self):
        """Reset tracker"""
        self.tracks.clear()
        self.next_id = 1
        self.frame_count = 0
        self.face_gallery.clear()
        self.demographic_samples.clear()
        self.demographic_extracted.clear()
    
    def get_unique_face_count(self) -> int:
        """Get number of unique faces currently tracked (not expired)"""
        return len([
            t for t in self.tracks.values() 
            if t.hits >= self.min_hits and (self.frame_count - t.last_update) <= self.max_age
        ])
    
    def add_face_to_gallery(self, track_id: int, face_img: np.ndarray, bbox: List[int], 
                           timestamp: float, name: Optional[str] = None, quality_score: float = 0.0,
                           confidence: float = None, frame_number: int = None, 
                           age: int = None, gender: str = None):
        """
        Add a face snapshot to the gallery (allows multiple snapshots per track)
        
        Args:
            track_id: Unique track ID
            face_img: Face image (BGR)
            bbox: Bounding box coordinates
            timestamp: Frame timestamp
            name: Optional recognized name
            quality_score: Quality score (higher = better quality)
            confidence: Detection confidence score
            frame_number: Frame number in video
            age: Estimated age
            gender: Gender (Male/Female)
        """
        if track_id not in self.face_gallery:
            self.face_gallery[track_id] = []
        
        # Add snapshot to track's gallery
        self.face_gallery[track_id].append({
            'face_img': face_img,
            'bbox': bbox,
            'timestamp': timestamp,
            'name': name,
            'track_id': track_id,
            'quality_score': quality_score,
            'confidence': confidence,
            'frame_number': frame_number,
            'age': age,
            'gender': gender
        })
    
    def should_extract_demographics(self, track_id: int) -> bool:
        """
        Check if we should extract demographics for this track
        Only extract once per track to save processing time
        
        Args:
            track_id: Track ID
            
        Returns:
            True if should extract, False if already extracted
        """
        # Only extract if we haven't already
        should_extract = track_id not in self.demographic_extracted
        
        # Also check if we have enough samples (if already extracting, allow up to 3 samples)
        if track_id in self.demographic_samples:
            sample_count = len(self.demographic_samples[track_id])
            if sample_count >= 3:  # Max 3 samples per track for smoothing
                self.demographic_extracted.add(track_id)
                return False
        
        return should_extract
    
    def add_demographic_sample(self, track_id: int, age: Optional[int], gender: Optional[str], 
                              gender_confidence: float, occlusion_score: float):
        """
        Add a demographic sample for temporal smoothing
        
        Args:
            track_id: Track ID
            age: Estimated age
            gender: Gender prediction
            gender_confidence: Confidence in gender prediction
            occlusion_score: Occlusion score (0-1, higher = more occluded)
        """
        if track_id not in self.demographic_samples:
            self.demographic_samples[track_id] = []
        
        # Store sample
        self.demographic_samples[track_id].append({
            'age': age,
            'gender': gender,
            'gender_confidence': gender_confidence,
            'occlusion_score': occlusion_score
        })
        
        # Mark as extracted after first sample
        if age is not None or gender is not None:
            self.demographic_extracted.add(track_id)
    
    def get_smoothed_demographics(self, track_id: int) -> Optional[Dict]:
        """
        Get temporally smoothed demographics for a track
        Uses weighted averaging across multiple samples
        
        Args:
            track_id: Track ID
            
        Returns:
            Dict with smoothed age and gender, or None if no samples
        """
        if track_id not in self.demographic_samples or not self.demographic_samples[track_id]:
            return None
        
        samples = self.demographic_samples[track_id]
        
        # Filter out samples with high occlusion (>0.6) - they're unreliable
        reliable_samples = [s for s in samples if s.get('occlusion_score', 1.0) < 0.6]
        
        if not reliable_samples:
            # All samples are heavily occluded, use all samples but mark low confidence
            reliable_samples = samples
        
        # WEIGHTED AVERAGE for age (weight by inverse occlusion)
        ages = [s.get('age') for s in reliable_samples if s.get('age') is not None]
        
        if ages:
            # Weight by inverse occlusion score
            weights = [1.0 - s.get('occlusion_score', 0.5) for s in reliable_samples if s.get('age') is not None]
            weighted_age = sum(a * w for a, w in zip(ages, weights)) / sum(weights) if sum(weights) > 0 else sum(ages) / len(ages)
            smoothed_age = int(round(weighted_age))
        else:
            smoothed_age = None
        
        # MAJORITY VOTING for gender (weight by confidence * inverse occlusion)
        genders = [(s.get('gender'), s.get('gender_confidence', 0.0), s.get('occlusion_score', 0.5)) 
                  for s in reliable_samples if s.get('gender') is not None]
        
        if genders:
            # Count votes with confidence weighting
            male_score = 0.0
            female_score = 0.0
            
            for gender, conf, occl in genders:
                weight = conf * (1.0 - occl)  # Higher confidence + lower occlusion = higher weight
                if gender == 'Male':
                    male_score += weight
                elif gender == 'Female':
                    female_score += weight
            
            # Only finalize gender if confidence threshold met
            total_score = male_score + female_score
            if total_score > 0:
                confidence_ratio = max(male_score, female_score) / total_score
                
                # Require at least 60% confidence to output gender
                if confidence_ratio >= 0.6:
                    smoothed_gender = 'Male' if male_score > female_score else 'Female'
                else:
                    # Ambiguous - don't output gender
                    smoothed_gender = None
            else:
                smoothed_gender = None
        else:
            smoothed_gender = None
        
        return {
            'age': smoothed_age,
            'gender': smoothed_gender
        }
    
    def get_face_gallery(self, filtered: bool = False) -> List[Dict]:
        """
        Get all faces in the gallery
        
        Args:
            filtered: If True, return only best snapshot per track (highest quality)
        
        Returns:
            List of face dicts (deduplicated if filtered=True)
        """
        if not filtered:
            # Return all snapshots flattened
            all_faces = []
            for snapshots in self.face_gallery.values():
                all_faces.extend(snapshots)
            return all_faces
        else:
            # Return only best snapshot per track (highest quality score)
            best_faces = []
            seen_faces = []  # Track faces we've already added
            
            for track_id, snapshots in self.face_gallery.items():
                if snapshots:
                    # Sort by quality_score descending, take best
                    best_snapshot = max(snapshots, key=lambda x: x.get('quality_score', 0.0))
                    
                    # IMPROVED DEDUPLICATION: Check if this face is similar to any already added
                    # This catches cases where same person got multiple track IDs
                    is_duplicate = False
                    for idx, existing_face in enumerate(seen_faces):
                        # Compare bounding box size and position
                        bbox1 = best_snapshot.get('bbox', [0, 0, 100, 100])
                        bbox2 = existing_face.get('bbox', [0, 0, 100, 100])
                        
                        # Calculate IoU (Intersection over Union)
                        iou = self._calculate_bbox_iou(bbox1, bbox2)
                        
                        # Calculate size similarity
                        size1 = (bbox1[2] - bbox1[0]) * (bbox1[3] - bbox1[1])
                        size2 = (bbox2[2] - bbox2[0]) * (bbox2[3] - bbox2[1])
                        size_ratio = min(size1, size2) / max(size1, size2) if max(size1, size2) > 0 else 0
                        
                        # If very similar (high IoU or very close in time with similar size)
                        # Consider it a duplicate
                        time_diff = abs(best_snapshot.get('timestamp', 0) - existing_face.get('timestamp', 0))
                        if (iou > 0.7) or (time_diff < 5 and size_ratio > 0.85 and iou > 0.3):
                            is_duplicate = True
                            # Update existing with higher quality if needed
                            if best_snapshot.get('quality_score', 0) > existing_face.get('quality_score', 0):
                                seen_faces[idx] = best_snapshot
                            break
                    
                    if not is_duplicate:
                        best_faces.append(best_snapshot)
                        seen_faces.append(best_snapshot)
                        
            return best_faces
    
    def _calculate_bbox_iou(self, box1: List[int], box2: List[int]) -> float:
        """Calculate Intersection over Union for two bounding boxes"""
        x1_1, y1_1, x2_1, y2_1 = box1
        x1_2, y1_2, x2_2, y2_2 = box2
        
        # Intersection
        x1_i = max(x1_1, x1_2)
        y1_i = max(y1_1, y1_2)
        x2_i = min(x2_1, x2_2)
        y2_i = min(y2_1, y2_2)
        
        if x2_i < x1_i or y2_i < y1_i:
            return 0.0
        
        intersection = (x2_i - x1_i) * (y2_i - y1_i)
        
        # Union
        area1 = (x2_1 - x1_1) * (y2_1 - y1_1)
        area2 = (x2_2 - x1_2) * (y2_2 - y1_2)
        union = area1 + area2 - intersection
        
        return intersection / union if union > 0 else 0.0
    
    def clear_gallery(self):
        """Clear the face gallery"""
        self.face_gallery.clear()


class Track:
    """Single face track"""
    
    def __init__(self, track_id: int, detection: Dict, frame_count: int):
        self.track_id = track_id
        self.bbox = detection['bbox']
        self.predicted_bbox = detection['bbox']
        self.confidence = detection['confidence']
        self.method = detection.get('method', 'unknown')
        self.last_update = frame_count
        self.hits = 1
        self.age = 0
        
        # Store recognition info
        self.name = detection.get('name', None)
        self.recognition_confidence = detection.get('recognition_confidence', 0.0)
        self.age_estimate = detection.get('age', None)
        self.gender = detection.get('gender', None)
        
        # Store bbox history for smoothing
        self.bbox_history = deque(maxlen=5)
        self.bbox_history.append(detection['bbox'])
    
    def update(self, detection: Dict, frame_count: int):
        """Update track with new detection"""
        self.bbox = detection['bbox']
        self.bbox_history.append(detection['bbox'])
        self.confidence = detection['confidence']
        self.last_update = frame_count
        self.hits += 1
        self.age = 0
        
        # Update recognition info if available
        if 'name' in detection:
            self.name = detection['name']
        if 'recognition_confidence' in detection:
            self.recognition_confidence = detection['recognition_confidence']
        if 'age' in detection:
            self.age_estimate = detection['age']
        if 'gender' in detection:
            self.gender = detection['gender']
        
        # Predict next bbox (simple linear extrapolation)
        if len(self.bbox_history) >= 2:
            prev_bbox = self.bbox_history[-2]
            curr_bbox = self.bbox_history[-1]
            
            # Calculate velocity
            vx1 = curr_bbox[0] - prev_bbox[0]
            vy1 = curr_bbox[1] - prev_bbox[1]
            vx2 = curr_bbox[2] - prev_bbox[2]
            vy2 = curr_bbox[3] - prev_bbox[3]
            
            # Predict next position
            self.predicted_bbox = [
                curr_bbox[0] + vx1,
                curr_bbox[1] + vy1,
                curr_bbox[2] + vx2,
                curr_bbox[3] + vy2
            ]
        else:
            self.predicted_bbox = self.bbox
    
    def get_detection(self) -> Dict:
        """Get smoothed detection"""
        # Average bbox over recent history for smoother display
        if len(self.bbox_history) > 1:
            avg_bbox = np.mean(list(self.bbox_history), axis=0).astype(int).tolist()
        else:
            avg_bbox = [int(v) for v in self.bbox]
        
        return {
            'bbox': avg_bbox,
            'confidence': float(self.confidence) if self.confidence is not None else 0.0,
            'method': str(self.method) if self.method is not None else 'unknown',
            'name': str(self.name) if self.name is not None else None,
            'recognition_confidence': float(self.recognition_confidence) if self.recognition_confidence is not None else 0.0,
            'age': int(self.age_estimate) if self.age_estimate is not None else None,
            'gender': str(self.gender) if self.gender is not None else None,
            'hits': int(self.hits)
        }
