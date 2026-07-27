import cv2
import numpy as np
from typing import Dict, List, Any
import time
import base64
from models.detector import FaceDetector
from models.recognizer import FaceRecognizer
from models.tracker import FaceTracker
from utils.preprocessing import preprocess_frame, draw_detection
from database import db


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


class ImageProcessor:
    """Process single images for face detection and recognition"""
    
    def __init__(self):
        self.detector = FaceDetector()
        self.recognizer = FaceRecognizer()
        
    async def process_image(self, image_path: str, session_id: str = None) -> Dict:
        """
        Process a single image
        
        Args:
            image_path: Path to image file
            session_id: Optional session ID for tracking
        
        Returns:
            Dict with detections, annotated image, and statistics
        """
        start_time = time.time()
        
        # Load known faces
        known_embeddings = await db.get_face_embeddings()
        self.recognizer.load_known_faces(known_embeddings)
        
        # Share InsightFace app for accurate detection
        self.detector.insightface_app = self.recognizer.app
        
        # Read image
        image = cv2.imread(image_path)
        if image is None:
            return {'error': 'Failed to read image'}
        
        # Preprocess
        processed_image, scale = preprocess_frame(image, enhance=True)
        
        # Detect faces - use accurate mode for photos
        try:
            detections = self.detector.detect(processed_image, use_accurate=True)
        except Exception as e:
            print(f"InsightFace detection failed: {e}, falling back to YOLO")
            detections = self.detector.detect(processed_image, use_accurate=False)
        
        # Scale bboxes back to original size
        if scale != 1.0:
            for det in detections:
                det['bbox'] = [int(x / scale) for x in det['bbox']]
        
        # Recognize faces
        recognized_faces = []
        for detection in detections:
            # Extract face
            face_roi = self.detector.extract_face(image, detection['bbox'])
            
            # Check quality
            quality = self.recognizer.get_face_quality_score(face_roi)
            if quality < 0.3:
                continue
            
            # IMPROVED: Get comprehensive analysis with occlusion detection
            from utils.preprocessing import assess_face_quality_with_occlusion
            face_analysis_result = assess_face_quality_with_occlusion(face_roi, self.recognizer)
            
            if face_analysis_result is not None:
                # Get embedding separately
                embedding = self.recognizer.get_embedding(face_roi)
                if embedding is not None:
                    name, confidence = self.recognizer.recognize_face(embedding)
                    detection['name'] = name
                    detection['recognition_confidence'] = float(confidence) if confidence else None
                    detection['age'] = face_analysis_result.get('age')
                    detection['gender'] = face_analysis_result.get('gender')
                    detection['occlusion_score'] = face_analysis_result.get('occlusion_score', 0.0)
                    
                    if name:
                        recognized_faces.append(name)
        
        # Draw detections
        annotated_image = image.copy()
        for detection in detections:
            annotated_image = draw_detection(annotated_image, detection)
        
        # Extract face gallery - capture all detected faces immediately (no tracking needed for static images)
        face_gallery = []
        for idx, detection in enumerate(detections, start=1):
            try:
                # Extract face ROI with validation and padding
                x1, y1, x2, y2 = detection['bbox']
                
                # Add 15% padding around face for better capture
                h, w = image.shape[:2]
                face_w = x2 - x1
                face_h = y2 - y1
                pad_w = int(face_w * 0.15)
                pad_h = int(face_h * 0.15)
                
                # Apply padding and validate bounds
                x1_pad = max(0, x1 - pad_w)
                y1_pad = max(0, y1 - pad_h)
                x2_pad = min(w, x2 + pad_w)
                y2_pad = min(h, y2 + pad_h)
                
                # Ensure bbox has valid dimensions (at least 30x30 pixels)
                if (x2_pad - x1_pad) < 30 or (y2_pad - y1_pad) < 30:
                    continue
                
                # Extract face with padding
                face_img = image[y1_pad:y2_pad, x1_pad:x2_pad].copy()
                
                if face_img.size == 0:
                    continue
                
                # Resize to high quality consistent size (256x256) for better display
                target_size = 256
                if face_img.shape[0] < target_size or face_img.shape[1] < target_size:
                    # Upscaling: Use INTER_CUBIC then sharpen
                    face_img_hq = cv2.resize(face_img, (target_size, target_size), interpolation=cv2.INTER_CUBIC)
                    # Apply mild sharpening to enhance upscaled image
                    from utils.preprocessing import sharpen_image
                    face_img_hq = sharpen_image(face_img_hq, strength=0.5)
                else:
                    face_img_hq = cv2.resize(face_img, (target_size, target_size), interpolation=cv2.INTER_LANCZOS4)
                
                # Encode to base64 with HIGH QUALITY (95)
                _, buffer = cv2.imencode('.jpg', face_img_hq, [cv2.IMWRITE_JPEG_QUALITY, 95])
                img_base64 = base64.b64encode(buffer).decode('utf-8')
                
                face_gallery.append({
                    'id': idx,
                    'image': img_base64,
                    'name': detection.get('name'),
                    'confidence': float(detection.get('confidence', 0)),
                    'age': detection.get('age'),
                    'gender': detection.get('gender')
                })
            except Exception as e:
                print(f"Error extracting face {idx}: {e}")
                continue
        
        print(f"📸 Photo processing: {len(detections)} faces detected, {len(face_gallery)} faces captured")
        
        processing_time = time.time() - start_time
        
        # Save to database if session provided
        if session_id:
            await db.add_detection(
                session_id=session_id,
                timestamp=time.time(),
                face_count=len(detections),
                recognized_faces=recognized_faces,
                processing_time=processing_time
            )
        
        # Convert all numpy types to native Python types for JSON serialization
        detections_json_safe = convert_numpy_types(detections)
        
        return {
            'face_count': int(len(detections)),
            'detections': detections_json_safe,
            'recognized_faces': list(set(recognized_faces)),
            'processing_time': float(processing_time),
            'annotated_image': annotated_image,
            'face_gallery': face_gallery
        }
    
    async def register_face(self, image_path: str, name: str) -> bool:
        """
        Register a new face from an image
        
        Args:
            image_path: Path to face image
            name: Name of the person
        
        Returns:
            True if successful
        """
        try:
            print(f"🔍 Registering face: {name} from {image_path}")
            
            # Read image
            image = cv2.imread(image_path)
            if image is None:
                print(f"❌ Failed to read image: {image_path}")
                return False
            
            print(f"✅ Image loaded: shape={image.shape}")
            
            # Get embedding
            embedding = self.recognizer.get_embedding(image)
            if embedding is None:
                print(f"❌ No face detected in image for {name}")
                return False
            
            print(f"✅ Embedding extracted: shape={embedding.shape}")
            
            # Save to database (main table for UI display)
            await db.add_known_face(name, embedding, image_path)
            print(f"✅ Saved to database")

            # Also store in multi-embedding table for nearest-neighbour recognition
            await db.delete_face_embeddings_multi(name)
            await db.add_face_embedding_multi(name, embedding)

            # Add to recognizer cache
            self.recognizer.add_known_face(name, embedding)
            print(f"✅ Face registered successfully: {name}")
            
            return True
        except Exception as e:
            print(f"❌ Error in register_face: {type(e).__name__}: {str(e)}")
            import traceback
            traceback.print_exc()
            return False

    async def register_face_multi(self, image_paths: list, name: str) -> dict:
        """
        Register a person from multiple images.

        Each image whose embedding can be extracted is stored individually in
        face_embeddings_multi so that recognition uses nearest-neighbour across
        ALL embeddings rather than a single averaged vector.  This is markedly
        more accurate with blurry / low-quality footage.

        An averaged embedding is also written to known_faces for UI display /
        backward compatibility.
        """
        embeddings = []
        failed = []

        for path in image_paths:
            image = cv2.imread(path)
            if image is None:
                failed.append(path)
                continue
            embedding = self.recognizer.get_embedding(image)
            if embedding is None:
                failed.append(path)
                print(f"⚠️  No face detected (skipped): {path}")
                continue
            embeddings.append(embedding)

        if len(embeddings) == 0:
            return {'success': False, 'accepted': 0, 'failed': len(failed),
                    'error': 'No face detected in any of the uploaded images'}

        # ── 1. Store averaged embedding in main table (UI display / fallback) ─
        avg_embedding = np.mean(embeddings, axis=0).astype(np.float32)
        avg_embedding = avg_embedding / np.linalg.norm(avg_embedding)
        await db.add_known_face(name, avg_embedding, image_paths[0])

        # ── 2. Replace per-image embeddings in multi table ────────────────────
        await db.delete_face_embeddings_multi(name)
        for emb in embeddings:
            norm_emb = emb.astype(np.float32) / np.linalg.norm(emb)
            await db.add_face_embedding_multi(name, norm_emb)

        # ── 3. Refresh in-memory recognizer cache for this person ─────────────
        # Replace any existing entries with the fresh individual embeddings
        self.recognizer.known_embeddings[name] = [
            emb.astype(np.float32) / np.linalg.norm(emb) for emb in embeddings
        ]

        print(f"✅ Registered '{name}': {len(embeddings)} individual embeddings stored "
              f"({len(failed)} photos skipped — no face detected)")
        return {'success': True, 'accepted': len(embeddings), 'failed': len(failed)}
