import cv2
import numpy as np
from ultralytics import YOLO
import mediapipe as mp
from typing import List, Tuple, Dict, Optional
import torch
from config import settings


class FaceDetector:
    """Ensemble face detector using YOLOv8 and MediaPipe"""
    
    def __init__(self):
        self.device = settings.device
        self.confidence_threshold = settings.detection_confidence
        
        # Initialize YOLOv8 for fast detection
        print(f"🚀 Loading YOLOv8n on {settings.device_name}...")
        try:
            # Try to load YOLOv8-face if available
            self.yolo = YOLO('yolov8n-face.pt')
            self.model_type = 'face'
            print("✅ YOLOv8-face loaded")
        except:
            # Fall back to standard YOLOv8n (person detection)
            self.yolo = YOLO('yolov8n.pt')
            self.model_type = 'person'
            print("⚠️ Using YOLOv8n with person detection")
        
        if self.device == "cuda":
            self.yolo.to(self.device)
        
        # Will be set by recognizer for accurate photo detection
        self.insightface_app = None
        
        self.detection_count = 0
    
    def detect_yolo(self, frame: np.ndarray) -> List[Dict]:
        """Detect faces using YOLOv8 (fast detection)"""
        # Determine which classes to detect
        if self.model_type == 'face':
            # YOLOv8-face model - no class filter needed
            results = self.yolo.predict(
                frame,
                conf=self.confidence_threshold,
                iou=0.3,
                verbose=False,
                device=self.device
            )
        else:
            # Standard YOLOv8n - detect only person class (0)
            # OPTIMIZED: Very low conf (0.15) for tiny background people, smaller imgsz (480) for speed
            results = self.yolo.predict(
                frame,
                conf=0.15,  # VERY low for small background people
                iou=0.3,
                imgsz=480,  # Smaller for 2x speed
                verbose=False,
                device=self.device,
                classes=[0]  # Person class only
            )
        
        detections = []
        if len(results) > 0:
            boxes = results[0].boxes
            for box in boxes:
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                confidence = float(box.conf[0])
                
                if self.model_type == 'person':
                    # Extract face region from person detection
                    height = y2 - y1
                    width = x2 - x1
                    
                    # Very relaxed filter - allow all body types and angles (aspect > 0.6)
                    aspect_ratio = height / width if width > 0 else 0
                    if aspect_ratio < 0.6:  # Ultra relaxed - allows seated, side-facing, partial people
                        continue
                    
                    # IMPROVED: Capture full face even when very close or far
                    # When close (big bbox): YOLO detects head/shoulders tightly → need more height
                    # When far (small bbox): Need to capture full visible face region
                    
                    # Adaptive face region based on detection size
                    person_area = height * width
                    if person_area > 80000:  # Close-up (e.g., 300x300)
                        # When close, capture MORE of the face (chin to forehead)
                        face_height = int(height * 0.55)  # 55% for close-ups to get full face
                        face_width = int(width * 0.90)    # 90% width for full face
                        face_y1 = y1 + height * 0.05      # Start slightly below top
                    else:  # Normal or distant
                        # Normal distance, standard capture
                        face_height = int(height * 0.45)  # 45% height
                        face_width = int(width * 0.85)    # 85% width
                        face_y1 = y1 + height * 0.00      # Start from top
                    
                    center_x = (x1 + x2) / 2
                    face_x1 = center_x - face_width / 2
                    face_x2 = center_x + face_width / 2
                    face_y2 = face_y1 + face_height
                else:
                    # Use bbox directly for face models
                    face_x1, face_y1, face_x2, face_y2 = x1, y1, x2, y2
                
                # Ensure within frame bounds
                h, w = frame.shape[:2]
                face_x1 = int(max(0, min(w, face_x1)))
                face_y1 = int(max(0, min(h, face_y1)))
                face_x2 = int(max(0, min(w, face_x2)))
                face_y2 = int(max(0, min(h, face_y2)))
                
                # Skip invalid boxes
                if face_x2 <= face_x1 or face_y2 <= face_y1:
                    continue
                
                # Skip if face region is too small (reduced for small distant faces)
                face_area = (face_x2 - face_x1) * (face_y2 - face_y1)
                if face_area < 225:  # Minimum 15x15 pixels (was 400/20x20, now more lenient)
                    continue
                
                detections.append({
                    'bbox': [int(face_x1), int(face_y1), int(face_x2), int(face_y2)],
                    'confidence': float(confidence),
                    'method': 'yolo'
                })
                self.detection_count += 1
        
        return detections
    
    def detect_insightface(self, frame: np.ndarray) -> List[Dict]:
        """Detect faces using InsightFace (accurate for photos)"""
        if self.insightface_app is None:
            return []
        
        # Convert to RGB
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Detect faces
        faces = self.insightface_app.get(rgb_frame)
        
        detections = []
        for face in faces:
            bbox = face.bbox.astype(int)
            x1, y1, x2, y2 = bbox
            
            confidence = float(face.det_score) if hasattr(face, 'det_score') else 1.0
            
            if confidence < self.confidence_threshold:
                continue
            
            # Ensure within bounds
            h, w = frame.shape[:2]
            x1 = max(0, min(w, x1))
            y1 = max(0, min(h, y1))
            x2 = max(0, min(w, x2))
            y2 = max(0, min(h, y2))
            
            if x2 <= x1 or y2 <= y1:
                continue
            
            detections.append({
                'bbox': [int(x1), int(y1), int(x2), int(y2)],
                'confidence': float(confidence),
                'method': 'insightface'
            })
            self.detection_count += 1
        
        return detections
    
    def non_max_suppression(self, detections: List[Dict], iou_threshold: float = 0.5) -> List[Dict]:
        """Remove overlapping detections"""
        if len(detections) == 0:
            return []
        
        # Sort by confidence
        detections = sorted(detections, key=lambda x: x['confidence'], reverse=True)
        
        keep = []
        while detections:
            best = detections.pop(0)
            keep.append(best)
            
            detections = [
                det for det in detections
                if self._calculate_iou(best['bbox'], det['bbox']) < iou_threshold
            ]
        
        return keep
    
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
    
    def detect(self, frame: np.ndarray, use_ensemble: bool = False, use_accurate: bool = False) -> List[Dict]:
        """
        Detect faces using ensemble or single model
        
        Args:
            frame: Input frame (BGR)
            use_ensemble: If True, combine YOLOv8 + InsightFace for higher accuracy
            use_accurate: If True, use InsightFace only (slower but more accurate)
        
        Returns:
            List of face detections with bbox, confidence, method
        """
        if use_ensemble and self.insightface_app is not None:
            # ENSEMBLE MODE: Combine YOLOv8 (fast) + InsightFace (accurate)
            yolo_detections = self.detect_yolo(frame)
            insightface_detections = self.detect_insightface(frame)
            
            # Merge detections from both models
            all_detections = yolo_detections + insightface_detections
            
            # Apply NMS to remove overlaps between models
            detections = self.non_max_suppression(all_detections, iou_threshold=0.4)
            
            print(f"🔍 Ensemble: YOLO={len(yolo_detections)}, InsightFace={len(insightface_detections)}, After NMS={len(detections)}")
            
            return detections
            
        elif use_accurate and self.insightface_app is not None:
            # ACCURATE MODE: Use InsightFace only for photo detection
            detections = self.detect_insightface(frame)
        else:
            # FAST MODE: Use YOLOv8 only for real-time video
            detections = self.detect_yolo(frame)
        
        # Apply NMS to remove overlaps
        detections = self.non_max_suppression(detections, iou_threshold=0.4)
        
        return detections
    
    def extract_face(self, frame: np.ndarray, bbox: List[int], margin: float = 0.2) -> np.ndarray:
        """Extract face region with margin"""
        x1, y1, x2, y2 = bbox
        h, w = frame.shape[:2]
        
        # Add margin
        width = x2 - x1
        height = y2 - y1
        margin_w = int(width * margin)
        margin_h = int(height * margin)
        
        # Expand bbox with margin
        x1 = max(0, x1 - margin_w)
        y1 = max(0, y1 - margin_h)
        x2 = min(w, x2 + margin_w)
        y2 = min(h, y2 + margin_h)
        
        return frame[y1:y2, x1:x2]
    
    def __del__(self):
        """Cleanup"""
        if hasattr(self, 'mp_detector') and self.mp_detector is not None:
            try:
                self.mp_detector.close()
            except:
                pass
