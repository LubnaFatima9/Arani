import cv2
import numpy as np
from typing import Dict, List, Optional, AsyncGenerator, Any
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


class VideoProcessor:
    """Process video files with optimization for 5-10 minute videos"""
    
    def __init__(self):
        self.detector = FaceDetector()
        self.recognizer = FaceRecognizer()
        # FASTER REMOVAL: Boxes disappear 1 sec after face leaves
        # max_age=30 frames (~1 sec at 30fps), min_hits=2, IoU=0.35 (lenient)
        self.tracker = FaceTracker(max_age=30, min_hits=2, iou_threshold=0.35)
        
    async def process_video(self, video_path: str, session_id: str, 
                           progress_callback=None) -> AsyncGenerator[Dict, None]:
        """
        Process video with NON-BLOCKING streaming - video plays continuously
        Detection runs in background without stopping playback
        """
        # Load known faces
        known_embeddings = await db.get_face_embeddings()
        self.recognizer.load_known_faces(known_embeddings)
        
        # Create session
        await db.create_session(session_id, "video")
        
        # Open video
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            yield {'error': 'Failed to open video'}
            return
        
        # Get video properties
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        duration = total_frames / fps if fps > 0 else 0
        
        print(f"📹 Video: {total_frames} frames, {fps:.2f} FPS, {duration:.2f}s")
        print(f"🎬 NON-BLOCKING MODE: Video plays smoothly, detection in background")
        print(f"🔍 Detection: Every 60 frames, tracking maintains boxes")
        
        frame_number = 0
        all_recognized_faces = set()
        timeline_data = []
        
        # Tracking state (shared across frames)
        current_detections = []  # Latest tracked detections
        last_detection_frame = 0
        detection_interval = 10  # Detect every 10 frames (~0.33 sec) - FAST for evaluation
        
        # Adaptive frame skip: Track scene activity
        prev_frame_gray = None
        scene_change_threshold = 30.0  # Motion threshold
        static_scene_frames = 0  # Count frames with low motion
        
        # Frame timing for smooth playback
        frame_interval = 1.0 / fps  # Time between frames
        
        while True:
            loop_start = time.time()
            
            ret, frame = cap.read()
            if not ret:
                break
            
            frame_number += 1
            timestamp = frame_number / fps
            
            # ADAPTIVE FRAME SKIP: Measure scene activity
            # Convert to grayscale for motion detection
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            scene_motion = 0.0
            
            if prev_frame_gray is not None:
                # Calculate absolute difference between frames
                frame_diff = cv2.absdiff(gray, prev_frame_gray)
                scene_motion = np.mean(frame_diff)
                
                # Adjust detection interval based on motion
                if scene_motion < scene_change_threshold:
                    # Static scene: Skip slightly more frames (up to 20 frames / 0.67 seconds)
                    static_scene_frames += 1
                    if static_scene_frames > 30:  # After 1 second of static
                        detection_interval = min(20, detection_interval + 2)
                else:
                    # Active scene: Detect more frequently (down to 5 frames / 0.17 seconds)
                    static_scene_frames = 0
                    detection_interval = max(5, detection_interval - 5)
            
            prev_frame_gray = gray
            
            # NON-BLOCKING: Draw current detections on frame (use cached results)
            annotated_frame = frame.copy()
            try:
                for detection in current_detections:
                    annotated_frame = draw_detection(annotated_frame, detection)
            except Exception as e:
                import traceback
                print(f"draw_detection error at frame {frame_number}: {e}")
                print(traceback.format_exc())
            
            # Background detection (doesn't block playback)
            should_detect = (frame_number - last_detection_frame >= detection_interval)
            
            if should_detect:
                # Quick detection without blocking
                try:
                    # OPTIMIZED: Use 640px for smooth playback (balanced quality/speed)
                    processed_frame, scale = preprocess_frame(frame, enhance=True, resize_max=640)
                    
                    # Use ensemble every 5th detection for accuracy boost (balanced approach)
                    use_ensemble = (frame_number % (detection_interval * 5) == 0)
                    detections = self.detector.detect(processed_frame, use_ensemble=use_ensemble)
                    
                    # Scale bboxes back to ORIGINAL frame size for HQ face capture
                    for det in detections:
                        bbox = det['bbox']
                        det['bbox'] = [
                            int(bbox[0] / scale), int(bbox[1] / scale),
                            int(bbox[2] / scale), int(bbox[3] / scale)
                        ]
                    
                    # Update tracker
                    prev_track_ids = set(self.tracker.tracks.keys())
                    current_detections = self.tracker.update(detections)
                    
                    # Capture face snapshots from ORIGINAL full-resolution frame for HQ
                    # This ensures maximum quality regardless of detection resolution
                    for detection in current_detections:
                        track_id = detection.get('track_id')
                        if track_id is None:
                            continue
                        
                        try:
                            # Extract face ROI with validation and padding FROM ORIGINAL FRAME
                            x1, y1, x2, y2 = detection['bbox']  # Already scaled to original size
                            
                            # OCCLUSION HANDLING: Increase padding to 25% for better capture of partially visible faces
                            h_orig, w_orig = frame.shape[:2]  # Use original frame dimensions
                            face_w = x2 - x1
                            face_h = y2 - y1
                            pad_w = int(face_w * 0.25)  # Increased from 0.15
                            pad_h = int(face_h * 0.25)  # Increased from 0.15
                            
                            # Apply padding and validate bounds
                            x1_pad = max(0, x1 - pad_w)
                            y1_pad = max(0, y1 - pad_h)
                            x2_pad = min(w_orig, x2 + pad_w)
                            y2_pad = min(h_orig, y2 + pad_h)
                            
                            # Ensure bbox has valid dimensions (reduced minimum for small faces)
                            if (x2_pad - x1_pad) < 20 or (y2_pad - y1_pad) < 20:
                                continue
                            
                            # Extract face from ORIGINAL FRAME (not resized) for maximum quality
                            face_img = frame[y1_pad:y2_pad, x1_pad:x2_pad].copy()
                            
                            if face_img.size == 0:
                                continue
                            
                            # NO AGE/GENDER DURING PLAYBACK - Will extract at end for smooth performance!
                            # Just capture high-quality face snapshots during playback
                            
                            # Resize to high quality size (512x512) for crisp display
                            # Using INTER_CUBIC for upscaling, LANCZOS4 for downscaling
                            target_size = 512
                            if face_img.shape[0] < target_size or face_img.shape[1] < target_size:
                                # Upscaling: Use INTER_CUBIC then sharpen
                                face_img_hq = cv2.resize(face_img, (target_size, target_size), 
                                                        interpolation=cv2.INTER_CUBIC)
                                # Apply mild sharpening to enhance upscaled image (especially for low-res input)
                                from utils.preprocessing import sharpen_image
                                face_img_hq = sharpen_image(face_img_hq, strength=0.5)
                            else:
                                face_img_hq = cv2.resize(face_img, (target_size, target_size), 
                                                        interpolation=cv2.INTER_LANCZOS4)
                            
                            # Calculate quality score (no occlusion penalty during playback)
                            face_area = (x2 - x1) * (y2 - y1)
                            confidence = detection.get('confidence', 0.5)
                            quality_score = face_area * confidence
                            
                            # Add to gallery WITHOUT demographics (will add at end)
                            self.tracker.add_face_to_gallery(
                                track_id, face_img_hq, [x1, y1, x2, y2], 
                                timestamp, detection.get('name'), quality_score,
                                confidence=confidence, frame_number=frame_number,
                                age=None, gender=None  # Empty during playback
                            )
                        except Exception as e:
                            # Skip if extraction fails, but log for debugging
                            import traceback
                            if frame_number % 300 == 0:  # Log occasionally
                                print(f"Face extraction error at frame {frame_number}: {e}")
                                print(traceback.format_exc())
                            continue
                    
                    last_detection_frame = frame_number
                    
                except Exception as e:
                    import traceback
                    print(f"Detection error at frame {frame_number}: {e}")
                    print(traceback.format_exc())
            else:
                # Just predict from tracker (super fast, no blocking)
                predicted = self.tracker.predict_tracks()
                if predicted:
                    current_detections = predicted
            
            # Stats overlay
            stats = {
                'face_count': len(current_detections),
                'fps': float(fps),
                'unique_faces': self.tracker.get_unique_face_count(),
                'frame_number': frame_number,
                'adaptive_interval': int(detection_interval),
                'scene_motion': float(scene_motion)
            }
            try:
                annotated_frame = draw_stats(annotated_frame, stats)
            except Exception as e:
                import traceback
                print(f"draw_stats error at frame {frame_number}: {e}")
                print(traceback.format_exc())
            
            # Database writes (non-blocking, infrequent)
            if frame_number % 150 == 0:
                await db.add_detection(
                    session_id=session_id,
                    timestamp=timestamp,
                    face_count=len(current_detections),
                    recognized_faces=[],
                    frame_number=frame_number,
                    processing_time=0.0
                )
            
            # Stream ALL frames for smooth YouTube-like playback
            detections_json_safe = convert_numpy_types(current_detections)
            
            result = {
                'frame_number': int(frame_number),
                'total_frames': int(total_frames),
                'timestamp': float(timestamp),
                'duration': float(duration),
                'face_count': int(len(current_detections)),
                'detections': detections_json_safe,
                'recognized_faces': [],
                'unique_faces': int(self.tracker.get_unique_face_count()),
                'processing_time': 0.0,
                'fps': float(fps),
                'progress': float((frame_number / total_frames) * 100),
                'annotated_frame': annotated_frame
            }
            
            yield result
            
            # Precise FPS pacing - play at video's actual speed
            elapsed = time.time() - loop_start
            sleep_time = frame_interval - elapsed
            if sleep_time > 0:
                await asyncio.sleep(sleep_time)
        
        cap.release()
        
        # Update session stats
        await db.update_session_stats(
            session_id=session_id,
            total_frames=frame_number,
            unique_faces=self.tracker.get_unique_face_count()
        )
        
        # POST-PROCESSING: Extract age/gender/expression from BEST snapshots
        print(f"🔍 Post-processing: Analyzing demographics from best quality snapshots...")
        all_faces = self.tracker.get_face_gallery(filtered=True)
        
        # Send progress update - start of post-processing
        yield {
            'post_processing': True,
            'status': 'Generating detailed analysis...',
            'progress': 100,
            'message': f'Analyzing {len(all_faces)} faces for age, gender, and expressions...'
        }
        
        analyzed_count = 0
        total_faces = len(all_faces)
        for idx, face_data in enumerate(all_faces):
            try:
                # Decode base64 image back to numpy array for analysis
                face_img = face_data['face_img']
                
                # Extract age/gender/expression with occlusion detection
                from utils.preprocessing import assess_face_quality_with_occlusion
                face_analysis_result = assess_face_quality_with_occlusion(
                    face_img, self.recognizer
                )
                
                if face_analysis_result:
                    # Update the face_data dict with demographics
                    face_data['age'] = face_analysis_result.get('age')
                    face_data['gender'] = face_analysis_result.get('gender')
                    face_data['expression'] = face_analysis_result.get('expression')
                    face_data['expression_confidence'] = face_analysis_result.get('expression_confidence')
                    face_data['occlusion_score'] = face_analysis_result.get('occlusion_score', 0.0)
                    analyzed_count += 1
                    
                    # Send progress update every 5 faces
                    if (idx + 1) % 5 == 0 or idx == total_faces - 1:
                        post_progress = int((idx + 1) / total_faces * 100)
                        yield {
                            'post_processing': True,
                            'status': f'Analyzing face {idx + 1}/{total_faces}...',
                            'post_progress': post_progress,
                            'progress': 100
                        }
            except Exception as e:
                # Skip if analysis fails
                if analyzed_count == 0:  # Only log first error
                    print(f"Post-processing analysis error: {e}")
                continue
        
        print(f"✅ Post-processing complete: {analyzed_count}/{len(all_faces)} faces analyzed")
        
        # Prepare face gallery with base64 encoded images
        # Use filtered=True to get only BEST snapshot per track (removes duplicates)
        face_gallery = []
        # Reuse already-analyzed faces (don't call get_face_gallery again)
        print(f"📸 Face Gallery: {len(all_faces)} unique faces captured")
        
        for face_data in all_faces:
            try:
                # Encode face image to base64 with HIGH QUALITY (95)
                _, buffer = cv2.imencode('.jpg', face_data['face_img'], [cv2.IMWRITE_JPEG_QUALITY, 95])
                img_base64 = base64.b64encode(buffer).decode('utf-8')
                
                # Format timestamp (MM:SS)
                timestamp_sec = face_data['timestamp']
                minutes = int(timestamp_sec // 60)
                seconds = int(timestamp_sec % 60)
                time_formatted = f"{minutes:02d}:{seconds:02d}"
                
                face_gallery.append({
                    'track_id': int(face_data['track_id']),
                    'image': img_base64,
                    'name': face_data['name'],
                    'timestamp': float(face_data['timestamp']),
                    'time_formatted': time_formatted,
                    'confidence': float(face_data.get('confidence', 0.0)) if face_data.get('confidence') else None,
                    'frame_number': int(face_data['frame_number']) if face_data.get('frame_number') else None,
                    'age': face_data.get('age'),
                    'gender': face_data.get('gender'),
                    'expression': face_data.get('expression'),
                    'expression_confidence': float(face_data.get('expression_confidence', 0.0)) if face_data.get('expression_confidence') else None
                })
            except Exception as e:
                print(f"Error encoding face gallery image: {e}")
                continue
        
        print(f"✅ Successfully encoded {len(face_gallery)} faces for gallery")
        
        # Final summary
        yield {
            'done': True,
            'total_frames': int(total_frames),
            'processed_frames': int(frame_number),
            'unique_faces': int(self.tracker.get_unique_face_count()),
            'recognized_faces': list(all_recognized_faces),
            'face_gallery': face_gallery
        }
    
    async def process_video_batch(self, video_path: str, session_id: str) -> Dict:
        """
        Process entire video and return summary (non-streaming)
        
        Args:
            video_path: Path to video file
            session_id: Session ID
        
        Returns:
            Summary dict with statistics
        """
        results = []
        async for result in self.process_video(video_path, session_id):
            results.append(result)
        
        # Return final summary
        return results[-1] if results else {'error': 'No results'}
    
    def reset(self):
        """Reset tracker for new video"""
        self.tracker.reset()
