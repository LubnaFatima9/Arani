import cv2
import numpy as np
from typing import Dict, Optional, Any
import time
import asyncio
import base64
from models.detector import FaceDetector
from models.recognizer import FaceRecognizer
from models.tracker import FaceTracker
from utils.preprocessing import preprocess_frame, draw_detection, draw_stats
from database import db
from config import settings


def convert_numpy_types(obj: Any) -> Any:
    """Recursively convert numpy types to native Python types for JSON serialization"""
    if isinstance(obj, np.integer):
        return int(obj)
    elif isinstance(obj, np.floating):
        return float(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    elif isinstance(obj, dict):
        return {key: convert_numpy_types(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [convert_numpy_types(item) for item in obj]
    return obj


class WebcamProcessor:
    """
    Process live webcam feed with real-time detection and recognition
    
    SMOOTH APPROACH (like Google Meet):
    - Frontend displays raw webcam feed directly (zero latency)
    - Backend only sends detection coordinates
    - Frontend overlays boxes on live feed
    - Tracking keeps boxes following faces between detections
    """
    
    def __init__(self):
        self.detector = FaceDetector()
        self.recognizer = FaceRecognizer()
        # Very fast removal: boxes disappear 0.5 sec after face leaves
        self.tracker = FaceTracker(max_age=8, min_hits=2, iou_threshold=0.3)
        self.is_running = False
        self.frame_count = 0
        self.session_id = None
        
        # Performance tracking
        self.fps_history = []
        self.max_fps_history = 30
        
        # Frame skipping for smooth performance
        self.skip_counter = 0
        self.process_every_n_frames = 2  # Process every 2nd frame for smoothness
        
    async def start_session(self, session_id: str):
        """Start a new webcam session"""
        self.session_id = session_id
        self.frame_count = 0
        self.is_running = True
        self.tracker.reset()
        
        # Load known faces
        known_embeddings = await db.get_face_embeddings()
        self.recognizer.load_known_faces(known_embeddings)
        
        # Create session in database
        await db.create_session(session_id, "webcam")
        
        print(f"📹 Webcam session started: {session_id}")
    
    def stop_session(self):
        """Stop current session"""
        self.is_running = False
        print(f"🛑 Webcam session stopped")
    
    async def process_frame(self, frame: np.ndarray) -> Dict:
        """
        Process webcam frame - return only detection coordinates for overlay (no annotated frame)
        This makes it ultra-smooth like Google Meet - raw feed displayed, boxes overlaid
        
        Args:
            frame: BGR frame from webcam
        
        Returns:
            Dict with detection coordinates and statistics
        """
        if not self.is_running:
            return {'error': 'Session not started'}
        
        start_time = time.time()
        self.frame_count += 1
        self.skip_counter += 1
        
        # Process every 2nd frame for smooth performance
        should_process = (self.skip_counter >= self.process_every_n_frames)
        
        if should_process:
            self.skip_counter = 0
            
            # Lightweight preprocessing with brightness enhancement
            # Keep original frame for HQ face capture
            original_frame = frame.copy()
            processed_frame, scale = preprocess_frame(
                frame, 
                enhance=True,  # Enable brightness enhancement for better detection
                resize_max=480  # Smaller for faster processing
            )
            
            # Use ensemble detection every 60 frames (~4 seconds) for accuracy boost
            # Otherwise use fast YOLO-only detection for real-time performance
            use_ensemble = (self.frame_count % 60 == 0)
            detections = self.detector.detect(processed_frame, use_ensemble=use_ensemble)
            
            # Scale bboxes back to ORIGINAL frame size for HQ capture
            if scale != 1.0:
                for det in detections:
                    det['bbox'] = [int(x / scale) for x in det['bbox']]
            
            # Recognize faces very infrequently (every 30 frames = ~2 seconds)
            recognized_in_frame = []
            if self.frame_count % 30 == 0:
                for detection in detections:
                    if detection['confidence'] < 0.5:  # Higher threshold
                        continue
                    
                    try:
                        # Use original frame for recognition (NO age/gender during stream!)
                        face_roi = self.detector.extract_face(original_frame, detection['bbox'])
                        
                        # Get embedding for recognition (fast)
                        embedding = self.recognizer.get_embedding(face_roi)
                        
                        if embedding is not None:
                            name, confidence = self.recognizer.recognize_face(embedding)
                            detection['name'] = name
                            detection['recognition_confidence'] = float(confidence) if confidence else None
                            # Skip age/gender during streaming for smooth performance
                            
                            if name:
                                recognized_in_frame.append(name)
                    except:
                        pass
            
            # Track faces
            prev_track_ids = set(self.tracker.tracks.keys())
            tracked_detections = self.tracker.update(detections)
            
            # Capture face snapshots from ORIGINAL frame for HQ
            # Process ALL tracks (not just new ones) to collect demographic samples
            for detection in tracked_detections:
                track_id = detection.get('track_id')
                if track_id is None:
                    continue
                
                track = self.tracker.tracks.get(track_id)
                if track is None:
                    continue
                    
                try:
                    # Extract face ROI from ORIGINAL FRAME with validation and padding
                    x1, y1, x2, y2 = track.bbox
                    
                    # OCCLUSION HANDLING: Increase padding to 25% for better capture
                    h_orig, w_orig = original_frame.shape[:2]
                    face_w = x2 - x1
                    face_h = y2 - y1
                    pad_w = int(face_w * 0.25)  # Increased from 0.15
                    pad_h = int(face_h * 0.25)  # Increased from 0.15
                    
                    # Apply padding and validate bounds
                    x1_pad = max(0, x1 - pad_w)
                    y1_pad = max(0, y1 - pad_h)
                    x2_pad = min(w_orig, x2 + pad_w)
                    y2_pad = min(h_orig, y2 + pad_h)
                    
                    # Ensure bbox has valid dimensions (reduced for small faces)
                    if (x2_pad - x1_pad) < 20 or (y2_pad - y1_pad) < 20:
                        continue
                    
                    # Extract face from ORIGINAL FRAME for maximum quality
                    face_img = original_frame[y1_pad:y2_pad, x1_pad:x2_pad].copy()
                    
                    if face_img.size == 0:
                        continue
                    
                    # NO AGE/GENDER during live webcam - Will extract at end for smooth performance!
                    # Just capture high-quality snapshots during streaming
                    
                    # Resize to high quality size (512x512) for crisp display
                    target_size = 512
                    if face_img.shape[0] < target_size or face_img.shape[1] < target_size:
                        # Upscaling: Use INTER_CUBIC then sharpen
                        face_img_hq = cv2.resize(face_img, (target_size, target_size), 
                                                interpolation=cv2.INTER_CUBIC)
                        # Apply mild sharpening to enhance upscaled image
                        from utils.preprocessing import sharpen_image
                        face_img_hq = sharpen_image(face_img_hq, strength=0.5)
                    else:
                        face_img_hq = cv2.resize(face_img, (target_size, target_size), 
                                                interpolation=cv2.INTER_LANCZOS4)
                    
                    # Calculate quality score
                    face_area = (x2 - x1) * (y2 - y1)
                    confidence = track.confidence if hasattr(track, 'confidence') else 0.5
                    quality_score = face_area * confidence
                    
                    # Only add to gallery for NEW tracks (avoid duplicates)
                    if track_id in prev_track_ids or track_id not in [f['track_id'] for f in self.tracker.face_gallery.get(track_id, [])]:
                        # Add to gallery WITHOUT demographics (will add at end)
                        self.tracker.add_face_to_gallery(
                            track_id, face_img_hq, [x1, y1, x2, y2], 
                            time.time(), track.name, quality_score,
                            confidence=confidence, frame_number=self.frame_count,
                            age=None, gender=None  # Empty during streaming
                        )
                except Exception as e:
                    # Skip if extraction fails
                    if self.frame_count % 300 == 0:  # Log occasionally
                        print(f"Webcam face extraction error: {e}")
                    continue
        else:
            # Use previous tracking results (no processing)
            tracked_detections = self.tracker.get_current_tracks()
            recognized_in_frame = []
        
        # Calculate FPS
        processing_time = time.time() - start_time
        current_fps = 1.0 / processing_time if processing_time > 0 else 0
        self.fps_history.append(current_fps)
        if len(self.fps_history) > self.max_fps_history:
            self.fps_history.pop(0)
        
        avg_fps = np.mean(self.fps_history) if self.fps_history else 0
        
        # Save to database very infrequently (every 90 frames = ~6 seconds)
        if self.session_id and self.frame_count % 90 == 0:
            await db.add_detection(
                session_id=self.session_id,
                timestamp=time.time(),
                face_count=len(tracked_detections),
                recognized_faces=list(set(recognized_in_frame)),
                frame_number=self.frame_count,
                processing_time=processing_time
            )
        
        # Convert all numpy types to native Python types for JSON serialization
        detections_json_safe = convert_numpy_types(tracked_detections)
        
        # Prepare face gallery (send every 30 frames to avoid overhead)
        # Use filtered=True to get only best snapshot per track
        face_gallery = []
        if self.frame_count % 30 == 0:
            for face_data in self.tracker.get_face_gallery(filtered=True):
                try:
                    # Encode face image to base64 with HIGH QUALITY (95)
                    _, buffer = cv2.imencode('.jpg', face_data['face_img'], [cv2.IMWRITE_JPEG_QUALITY, 95])
                    img_base64 = base64.b64encode(buffer).decode('utf-8')
                    
                    # Format timestamp for webcam (show as duration from start)
                    elapsed_sec = time.time() - face_data['timestamp']
                    minutes = int(elapsed_sec // 60)
                    seconds = int(elapsed_sec % 60)
                    time_formatted = f"{minutes:02d}:{seconds:02d} ago"
                    
                    face_gallery.append({
                        'track_id': int(face_data['track_id']),
                        'image': img_base64,
                        'name': face_data['name'],
                        'timestamp': float(face_data['timestamp']),
                        'time_formatted': time_formatted,
                        'age': face_data.get('age'),
                        'gender': face_data.get('gender')
                    })
                except Exception as e:
                    print(f"Error encoding webcam face: {e}")
                    continue
        
        # Return only detection coordinates (NO annotated frame for smooth performance)
        return {
            'frame_number': int(self.frame_count),
            'face_count': int(len(tracked_detections)),
            'detections': detections_json_safe,
            'recognized_faces': list(set(recognized_in_frame)),
            'unique_faces': int(self.tracker.get_unique_face_count()),
            'fps': float(avg_fps),
            'processing_time': float(processing_time),
            'face_gallery': face_gallery  # Always send, empty list if none
        }
    
    async def finalize_session(self):
        """Finalize session and return final face gallery"""
        if not self.session_id:
            return {'face_gallery': []}
        
        # POST-PROCESSING: Extract age/gender from BEST snapshots (smooth performance!)
        print(f"🔍 Webcam post-processing: Analyzing demographics from best quality snapshots...")
        all_faces = self.tracker.get_face_gallery(filtered=True)
        
        analyzed_count = 0
        for face_data in all_faces:
            try:
                # Get face image for analysis
                face_img = face_data['face_img']
                
                # Extract age/gender with occlusion detection
                from utils.preprocessing import assess_face_quality_with_occlusion
                face_analysis_result = assess_face_quality_with_occlusion(
                    face_img, self.recognizer
                )
                
                if face_analysis_result:
                    # Update the face_data dict with demographics
                    face_data['age'] = face_analysis_result.get('age')
                    face_data['gender'] = face_analysis_result.get('gender')
                    face_data['occlusion_score'] = face_analysis_result.get('occlusion_score', 0.0)
                    analyzed_count += 1
            except Exception as e:
                # Skip if analysis fails
                if analyzed_count == 0:  # Only log first error
                    print(f"Webcam post-processing error: {e}")
                continue
        
        print(f"✅ Webcam post-processing complete: {analyzed_count}/{len(all_faces)} faces analyzed")
        
        # Get final face gallery with best quality images
        face_gallery = []
        # Reuse already-analyzed faces
        for face_data in all_faces:
            try:
                # Encode face image to base64 with HIGH QUALITY (95)
                _, buffer = cv2.imencode('.jpg', face_data['face_img'], [cv2.IMWRITE_JPEG_QUALITY, 95])
                img_base64 = base64.b64encode(buffer).decode('utf-8')
                
                # Calculate duration since capture
                elapsed_sec = time.time() - face_data['timestamp']
                minutes = int(elapsed_sec // 60)
                seconds = int(elapsed_sec % 60)
                time_formatted = f"{minutes:02d}:{seconds:02d} ago"
                
                face_gallery.append({
                    'track_id': int(face_data['track_id']),
                    'image': img_base64,
                    'name': face_data['name'],
                    'timestamp': float(face_data['timestamp']),
                    'time_formatted': time_formatted,
                    'confidence': float(face_data.get('confidence', 0.0)) if face_data.get('confidence') else None,
                    'frame_number': int(face_data['frame_number']) if face_data.get('frame_number') else None,
                    'age': face_data.get('age'),
                    'gender': face_data.get('gender')
                })
            except Exception as e:
                print(f"Error encoding final webcam face: {e}")
                continue
        
        # Update session with final stats
        await db.update_session(
            self.session_id,
            total_frames=self.frame_count,
            unique_faces=self.tracker.get_unique_face_count()
        )
        
        print(f"🎬 Webcam session finalized: {self.frame_count} frames, {len(face_gallery)} unique faces")
        
        return {
            'session_id': self.session_id,
            'total_frames': self.frame_count,
            'unique_faces': self.tracker.get_unique_face_count(),
            'face_gallery': face_gallery
        }
        """Finalize session and update stats"""
        if self.session_id:
            await db.update_session_stats(
                session_id=self.session_id,
                total_frames=self.frame_count,
                unique_faces=self.tracker.get_unique_face_count()
            )
            print(f"✅ Session finalized: {self.frame_count} frames processed")
