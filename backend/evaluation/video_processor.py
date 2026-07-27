"""
Evaluation Video Processor
Processes evaluation video and extracts predictions for evaluation
"""

import cv2
import numpy as np
from typing import List, Dict, Generator
from pathlib import Path
import time
from models.detector import FaceDetector
from models.recognizer import FaceRecognizer
from models.tracker import FaceTracker
from utils.preprocessing import preprocess_frame, assess_frame_quality
import os


class EvaluationVideoProcessor:
    """Process evaluation video and generate predictions for comparison with ground truth"""
    
    def __init__(self, detector: FaceDetector, recognizer: FaceRecognizer, tracker: FaceTracker):
        self.detector = detector
        self.recognizer = recognizer
        self.tracker = tracker
    
    def process_video(self, video_path: str, output_video_path: str = None) -> List[Dict]:
        """
        Process evaluation video and extract all predictions with timestamps
        
        Args:
            video_path: Path to evaluation video
            output_video_path: Optional path to save annotated video
        
        Returns:
            List of predictions: [{
                'timestamp': float,
                'person': str,
                'confidence': float,
                'track_id': int,
                'bbox': [x1, y1, x2, y2]
            }, ...]
        """
        print(f"\n{'='*60}")
        print(f"🎥 PROCESSING EVALUATION VIDEO")
        print(f"{'='*60}\n")
        print(f"📹 Video: {video_path}")
        
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"Cannot open video: {video_path}")
        
        # Video properties
        fps = int(cap.get(cv2.CAP_PROP_FPS))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        duration = total_frames / fps
        
        print(f"⚙️  FPS: {fps} | Frames: {total_frames} | Duration: {duration:.2f}s")
        print(f"📐 Resolution: {width}x{height}")
        print(f"🔍 Detection: Every 5-10 frames for fast-moving people\n")
        
        # Output video writer (optional)
        video_writer = None
        if output_video_path:
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            video_writer = cv2.VideoWriter(output_video_path, fourcc, fps, (width, height))
        
        # Reset tracker
        self.tracker.reset()
        
        # Predictions storage
        all_predictions = []
        seen_tracks = set()          # Track IDs finalised by voting
        track_attempt_counts = {}    # How many InsightFace attempts per track
        track_last_attempt = {}      # Last frame we attempted recognition per track
        track_best = {}              # {track_id: (person, best_confidence)} — best match so far
        track_finalised = {}         # Frame at which a track was committed to its best guess
        frame_number = 0
        detection_interval = 5       # YOLO detect every 5 frames (~0.17s) — catches fast walkers
        recognition_interval = 15    # Attempt InsightFace every 15 frames per track
        max_attempts = 8             # Up to 8 attempts per track before giving up
        min_face_px = 50             # Skip crops smaller than 50px
        commit_after = 3             # Commit best guess after this many SUCCESSFUL embeddings
        last_detection_frame = 0
        
        start_time = time.time()
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            frame_number += 1
            timestamp = frame_number / fps
            
            # Detection
            should_detect = (frame_number - last_detection_frame >= detection_interval)
            
            if should_detect:
                last_detection_frame = frame_number
                
                # Preprocess (no enhancement — saves time; 480px sufficient for YOLO detection)
                processed_frame, scale = preprocess_frame(frame, enhance=False, resize_max=480)
                
                # Detect faces (YOLO only — ensemble also runs InsightFace on full frame which is slow)
                detections = self.detector.detect(processed_frame, use_ensemble=False)
                
                # Scale back to original
                for det in detections:
                    bbox = det['bbox']
                    det['bbox'] = [
                        int(bbox[0] / scale), int(bbox[1] / scale),
                        int(bbox[2] / scale), int(bbox[3] / scale)
                    ]
                
                # Update tracker
                tracked = self.tracker.update(detections)
                
                # Extract predictions
                for detection in tracked:
                    track_id = detection.get('track_id')
                    
                    # Extract face
                    x1, y1, x2, y2 = detection['bbox']
                    face_img = frame[y1:y2, x1:x2]
                    
                    if face_img.size == 0:
                        continue

                    # Skip tracks already recognized
                    if track_id in seen_tracks:
                        continue

                    # Skip tracks that exhausted their attempts
                    if track_attempt_counts.get(track_id, 0) >= max_attempts:
                        continue

                    # Rate-limit InsightFace calls per track
                    if frame_number - track_last_attempt.get(track_id, -recognition_interval) < recognition_interval:
                        continue

                    # Skip very small face crops
                    fh, fw = face_img.shape[:2]
                    if fw < min_face_px or fh < min_face_px:
                        continue

                    track_attempt_counts[track_id] = track_attempt_counts.get(track_id, 0) + 1
                    track_last_attempt[track_id] = frame_number

                    # Get face embedding — pass at original resolution, InsightFace handles resize internally
                    embedding = self.recognizer.get_embedding(face_img)
                    if embedding is None:
                        continue

                    # Match against registered faces
                    person, confidence = self.recognizer.recognize_face(embedding)

                    # Update best-match for this track (voting: keep highest confidence)
                    if person is not None and person != 'Unknown':
                        prev_person, prev_conf = track_best.get(track_id, (None, 0.0))
                        if confidence > prev_conf:
                            track_best[track_id] = (person, confidence)

                    # Commit the best guess after enough attempts or if very confident
                    attempts = track_attempt_counts.get(track_id, 0)
                    best_person, best_conf = track_best.get(track_id, (None, 0.0))
                    should_commit = (
                        best_person is not None and (
                            attempts >= commit_after or       # enough attempts made
                            best_conf >= 0.55 or             # very confident single match
                            attempts >= max_attempts          # exhausted attempts
                        )
                    )
                    if should_commit and track_id not in seen_tracks:
                        all_predictions.append({
                            'timestamp': timestamp,
                            'person': best_person,
                            'confidence': best_conf,
                            'track_id': track_id,
                            'bbox': detection['bbox'],
                            'frame_number': frame_number
                        })
                        seen_tracks.add(track_id)
                    
                    # Draw on frame for output video
                    if video_writer:
                        color = (0, 255, 0) if person != "Unknown" else (0, 0, 255)
                        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                        
                        label = f"{person} ({confidence:.2f})" if person != "Unknown" else "Unknown"
                        label_y = y1 - 10 if y1 > 30 else y1 + 20
                        cv2.putText(frame, label, (x1, label_y), 
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
            
            # Write frame
            if video_writer:
                video_writer.write(frame)
            
            # Progress
            if frame_number % 100 == 0:
                elapsed = time.time() - start_time
                eta = (elapsed / frame_number) * (total_frames - frame_number)
                print(f"⏱️  Progress: {frame_number}/{total_frames} frames "
                      f"({frame_number/total_frames*100:.1f}%) | "
                      f"ETA: {eta:.1f}s")
        
        # Cleanup
        cap.release()
        if video_writer:
            video_writer.release()

        # End-of-video: commit tracks that had attempts but weren't committed yet
        for track_id, (best_person, best_conf) in track_best.items():
            if track_id not in seen_tracks and best_person is not None:
                last_frame = track_last_attempt.get(track_id, 0)
                all_predictions.append({
                    'timestamp': last_frame / fps,
                    'person': best_person,
                    'confidence': best_conf,
                    'track_id': track_id,
                    'bbox': [0, 0, 0, 0],
                    'frame_number': last_frame
                })
                seen_tracks.add(track_id)
        
        elapsed = time.time() - start_time
        print(f"\n✅ Video processing complete!")
        print(f"⏱️  Processing time: {elapsed:.2f}s")
        print(f"🎯 Total recognized predictions: {len(all_predictions)}")
        print(f"👥 Total unique tracks attempted: {len(track_attempt_counts)}")
        print(f"✅ Successfully recognized: {len(seen_tracks)}/{len(track_attempt_counts)} tracks")
        
        if output_video_path:
            print(f"📹 Annotated video saved: {output_video_path}")
        
        # Sort predictions by timestamp
        all_predictions = sorted(all_predictions, key=lambda x: x['timestamp'])
        
        return all_predictions
    
    def process_video_with_all_detections(self, video_path: str, output_video_path: str = None) -> List[Dict]:
        """
        Process video and record ALL detections (not just first appearance)
        Useful for detailed frame-by-frame evaluation
        
        Args:
            video_path: Path to evaluation video
            output_video_path: Optional path to save annotated video
        
        Returns:
            List of all detections with timestamps
        """
        print(f"\n{'='*60}")
        print(f"🎥 PROCESSING VIDEO (ALL DETECTIONS MODE)")
        print(f"{'='*60}\n")
        
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"Cannot open video: {video_path}")
        
        # Video properties
        fps = int(cap.get(cv2.CAP_PROP_FPS))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        print(f"📹 Video: {video_path}")
        print(f"⚙️  FPS: {fps} | Frames: {total_frames} | Duration: {total_frames/fps:.2f}s\n")
        
        # Output video writer
        video_writer = None
        if output_video_path:
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            video_writer = cv2.VideoWriter(output_video_path, fourcc, fps, (width, height))
        
        # Reset tracker
        self.tracker.reset()
        
        # All detections
        all_detections = []
        
        frame_number = 0
        detection_interval = 5  # Fast detection
        last_detection_frame = 0
        
        start_time = time.time()
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            frame_number += 1
            timestamp = frame_number / fps
            
            # Detection
            should_detect = (frame_number - last_detection_frame >= detection_interval)
            
            if should_detect:
                last_detection_frame = frame_number
                
                # Preprocess
                processed_frame, scale = preprocess_frame(frame, enhance=True, resize_max=640)
                
                # Detect
                detections = self.detector.detect(processed_frame, use_ensemble=True)
                
                # Scale back
                for det in detections:
                    bbox = det['bbox']
                    det['bbox'] = [
                        int(bbox[0] / scale), int(bbox[1] / scale),
                        int(bbox[2] / scale), int(bbox[3] / scale)
                    ]
                
                # Update tracker
                tracked = self.tracker.update(detections)
                
                # Record all detections
                for detection in tracked:
                    x1, y1, x2, y2 = detection['bbox']
                    face_img = frame[y1:y2, x1:x2]
                    
                    if face_img.size == 0:
                        continue

                    # Get embedding then recognize
                    embedding = self.recognizer.get_embedding(face_img)
                    if embedding is not None:
                        person, confidence = self.recognizer.recognize_face(embedding)
                        if person is None:
                            person = 'Unknown'
                    else:
                        person, confidence = 'Unknown', 0.0

                    all_detections.append({
                        'timestamp': timestamp,
                        'frame_number': frame_number,
                        'person': person,
                        'confidence': confidence,
                        'track_id': detection.get('track_id'),
                        'bbox': detection['bbox']
                    })
                    
                    # Draw
                    if video_writer:
                        color = (0, 255, 0) if person != "Unknown" else (0, 0, 255)
                        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                        
                        label = f"{person} ({confidence:.2f})" if person != "Unknown" else "Unknown"
                        label_y = y1 - 10 if y1 > 30 else y1 + 20
                        cv2.putText(frame, label, (x1, label_y),
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
            
            # Write frame
            if video_writer:
                video_writer.write(frame)
            
            # Progress
            if frame_number % 100 == 0:
                print(f"⏱️  Frame {frame_number}/{total_frames} ({frame_number/total_frames*100:.1f}%)")
        
        # Cleanup
        cap.release()
        if video_writer:
            video_writer.release()
        
        elapsed = time.time() - start_time
        print(f"\n✅ Processing complete!")
        print(f"⏱️  Time: {elapsed:.2f}s")
        print(f"🎯 Total detections: {len(all_detections)}")
        
        return all_detections
