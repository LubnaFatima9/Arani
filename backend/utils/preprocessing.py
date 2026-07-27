import cv2
import numpy as np
from typing import Tuple, Optional


def enhance_brightness(image: np.ndarray, target_mean: int = 127) -> np.ndarray:
    """
    Auto-enhance brightness for better face detection in low light
    
    Args:
        image: Input image
        target_mean: Target mean brightness (0-255)
    
    Returns:
        Enhanced image
    """
    # Convert to LAB color space
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    
    # Calculate current mean
    current_mean = l.mean()
    
    # Only enhance if too dark
    if current_mean < target_mean - 20:
        # Apply CLAHE to L channel
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        l = clahe.apply(l)
        
        # Merge channels
        lab = cv2.merge([l, a, b])
        enhanced = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
        return enhanced
    
    return image


def adaptive_resize(image: np.ndarray, max_size: int = 1280, face_count: int = 0) -> Tuple[np.ndarray, float]:
    """
    Dynamically resize image based on content
    
    Args:
        image: Input image
        max_size: Maximum dimension
        face_count: Number of faces detected (for adaptive resizing)
    
    Returns:
        Resized image and scale factor
    """
    h, w = image.shape[:2]
    
    # If few faces, can use smaller resolution for speed
    if face_count > 0 and face_count <= 2:
        max_size = min(max_size, 960)
    
    # Calculate scale
    if max(h, w) > max_size:
        scale = max_size / max(h, w)
        new_w = int(w * scale)
        new_h = int(h * scale)
        resized = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_AREA)
        return resized, scale
    
    return image, 1.0


def denoise_image(image: np.ndarray, strength: str = 'light') -> np.ndarray:
    """Apply denoising for cleaner detection with adjustable strength
    
    Args:
        image: Input image
        strength: 'light', 'medium', or 'strong' denoising
    
    Returns:
        Denoised image
    """
    if strength == 'strong':
        return cv2.fastNlMeansDenoisingColored(image, None, 10, 10, 7, 21)
    elif strength == 'medium':
        return cv2.fastNlMeansDenoisingColored(image, None, 6, 6, 7, 21)
    else:  # light
        return cv2.fastNlMeansDenoisingColored(image, None, 3, 3, 7, 21)


def sharpen_image(image: np.ndarray, strength: float = 1.0) -> np.ndarray:
    """Sharpen image for better feature detection with adjustable strength"""
    # Unsharp masking for better quality
    gaussian = cv2.GaussianBlur(image, (0, 0), 2.0)
    sharpened = cv2.addWeighted(image, 1.0 + strength, gaussian, -strength, 0)
    return sharpened


def assess_frame_quality(frame: np.ndarray) -> dict:
    """
    Assess frame quality metrics for adaptive preprocessing
    
    Args:
        frame: Input frame
    
    Returns:
        Dict with quality metrics (brightness, noise_level, sharpness)
    """
    # Convert to grayscale
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    
    # Assess brightness
    brightness = gray.mean()
    
    # Assess sharpness using Laplacian variance
    laplacian = cv2.Laplacian(gray, cv2.CV_64F)
    sharpness = laplacian.var()
    
    # Assess noise level (estimate using local std variation)
    local_std = cv2.blur(cv2.absdiff(gray, cv2.blur(gray, (5, 5))), (5, 5)).mean()
    noise_level = min(100, local_std * 2)  # Normalize to 0-100
    
    return {
        'brightness': brightness,
        'sharpness': sharpness,
        'noise_level': noise_level,
        'is_low_quality': brightness < 80 or sharpness < 100 or noise_level > 30
    }


def preprocess_frame(frame: np.ndarray, enhance: bool = True, resize_max: int = 1280) -> Tuple[np.ndarray, float]:
    """
    Complete preprocessing pipeline with adaptive quality enhancement
    
    Args:
        frame: Input frame
        enhance: Apply brightness enhancement
        resize_max: Maximum dimension for resizing
    
    Returns:
        Processed frame and scale factor
    """
    # Assess frame quality first
    quality_metrics = assess_frame_quality(frame)
    
    # Apply adaptive preprocessing based on quality
    if enhance:
        # Always enhance brightness if needed
        frame = enhance_brightness(frame)
        
        # Apply denoising for noisy frames
        if quality_metrics['noise_level'] > 30:
            denoise_strength = 'strong' if quality_metrics['noise_level'] > 50 else 'medium'
            frame = denoise_image(frame, strength=denoise_strength)
        
        # Apply sharpening for blurry frames  
        if quality_metrics['sharpness'] < 100:
            sharpen_strength = 1.2 if quality_metrics['sharpness'] < 50 else 0.8
            frame = sharpen_image(frame, strength=sharpen_strength)
    
    # Resize for efficiency
    frame, scale = adaptive_resize(frame, max_size=resize_max)
    
    return frame, scale


def draw_detection(frame: np.ndarray, detection: dict, color: Tuple[int, int, int] = None) -> np.ndarray:
    """
    Draw bounding box and label on frame
    
    Args:
        frame: Input frame
        detection: Detection dict with bbox, confidence, name, etc.
        color: BGR color tuple (auto-selected if None)
    
    Returns:
        Frame with drawings
    """
    bbox = detection['bbox']
    x1, y1, x2, y2 = int(bbox[0]), int(bbox[1]), int(bbox[2]), int(bbox[3])
    
    # Determine color
    if color is None:
        if detection.get('name') is not None and detection.get('name') != '':
            color = (0, 255, 0)  # Green for recognized
        else:
            color = (0, 165, 255)  # Orange for unknown
    
    # Adaptive thickness based on frame resolution (uniform across all resolutions)
    h, w = frame.shape[:2]
    reference_res = 1920  # 1080p reference
    scale_factor = float(max(w, h)) / reference_res
    thickness = max(1, int(2 * scale_factor))  # Scale thickness but minimum 1
    
    # Draw bounding box with adaptive thickness
    cv2.rectangle(frame, (x1, y1), (x2, y2), color, thickness)
    
    # Prepare label
    label_parts = []
    
    name_val = detection.get('name')
    if name_val is not None and name_val != '':
        label_parts.append(str(name_val))
    else:
        label_parts.append('Unknown')
    
    conf_val = detection.get('confidence')
    if conf_val is not None:
        try:
            label_parts.append(f"{float(conf_val):.2f}")
        except (TypeError, ValueError):
            pass
    
    track_id_val = detection.get('track_id')
    if track_id_val is not None:
        try:
            label_parts.append(f"ID:{int(track_id_val)}")
        except (TypeError, ValueError):
            pass
    
    label = ' | '.join(label_parts)
    
    # Adaptive font scale based on frame resolution
    h, w = frame.shape[:2]
    reference_res = 1920  # 1080p reference
    scale_factor = float(max(w, h)) / reference_res
    font_scale = max(0.25, 0.28 * scale_factor)  # Scale font but minimum 0.25
    text_thickness = max(1, int(1 * scale_factor))  # Scale text thickness
    
    (label_w, label_h), baseline = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, font_scale, text_thickness)
    cv2.rectangle(frame, (x1, y1 - label_h - 6), (x1 + label_w, y1), color, -1)
    
    # Draw label text with adaptive size
    cv2.putText(frame, label, (x1, y1 - 3), cv2.FONT_HERSHEY_SIMPLEX, font_scale, (255, 255, 255), text_thickness)
    
    return frame


def draw_stats(frame: np.ndarray, stats: dict) -> np.ndarray:
    """
    Draw statistics on frame
    
    Args:
        frame: Input frame
        stats: Dict with face_count, fps, unique_faces, adaptive_interval, etc.
    
    Returns:
        Frame with stats overlay
    """
    h, w = frame.shape[:2]
    
    # Create semi-transparent overlay - adjust size for adaptive info
    overlay = frame.copy()
    box_height = 110 if 'adaptive_interval' in stats else 80
    cv2.rectangle(overlay, (10, 10), (220, box_height), (0, 0, 0), -1)
    frame = cv2.addWeighted(frame, 0.7, overlay, 0.3, 0)
    
    y_offset = 24
    line_height = 18
    font_scale = 0.38
    thickness = 1
    
    # Build stats lines
    stats_lines = [
        f"Faces: {stats.get('face_count', 0)}",
        f"FPS: {stats.get('fps', 0):.1f}",
        f"Unique: {stats.get('unique_faces', 0)}",
        f"Frame: {stats.get('frame_number', 0)}"
    ]
    
    # Add adaptive frame skip info if available
    if 'adaptive_interval' in stats:
        interval = stats.get('adaptive_interval', 30)
        motion = stats.get('scene_motion', 0)
        
        # Color code based on interval (green=fast, yellow=medium, red=slow)
        if interval <= 20:
            color_adaptive = (0, 255, 0)  # Green - fast detection
            mode = "Fast"
        elif interval <= 45:
            color_adaptive = (0, 255, 255)  # Yellow - normal
            mode = "Normal"
        else:
            color_adaptive = (0, 165, 255)  # Orange - slow (static scene)
            mode = "Eco"
        
        stats_lines.append(f"Mode: {mode} ({interval}f)")
    
    # Draw stats
    for i, line in enumerate(stats_lines):
        # Use adaptive color for last line if it's the mode line
        color = color_adaptive if i == len(stats_lines) - 1 and 'adaptive_interval' in stats else (0, 255, 0)
        cv2.putText(frame, line, (18, y_offset + i * line_height), 
                   cv2.FONT_HERSHEY_SIMPLEX, font_scale, color, thickness)
    
    return frame


def assess_face_quality_with_occlusion(face_img: np.ndarray, recognizer) -> Optional[dict]:
    """
    Assess face quality and detect occlusions, extract demographics
    
    Args:
        face_img: Cropped face image (BGR)
        recognizer: FaceRecognizer instance with InsightFace
    
    Returns:
        Dict with age, gender, gender_confidence, occlusion_score, or None if failed
    """
    try:
        # Convert to RGB for InsightFace
        rgb_img = cv2.cvtColor(face_img, cv2.COLOR_BGR2RGB)
        
        # Get face analysis with landmarks
        faces = recognizer.app.get(rgb_img)
        
        if len(faces) == 0:
            return None
        
        # Get the largest face
        face = max(faces, key=lambda x: (x.bbox[2] - x.bbox[0]) * (x.bbox[3] - x.bbox[1]))
        
        # Extract demographics with calibration
        # Age detection with calibration (InsightFace tends to over-estimate age)
        raw_age = int(face.age) if hasattr(face, 'age') else None
        if raw_age is not None:
            # Apply age calibration: InsightFace tends to predict older
            # Reduce age by 5-10% for faces under 50, more conservative for over 50
            if raw_age < 50:
                age = max(18, int(raw_age * 0.92))  # 8% reduction, minimum 18
            else:
                age = max(50, int(raw_age * 0.95))  # 5% reduction for older faces
        else:
            age = None
        
        # IMPROVED GENDER DETECTION: Get raw gender value and confidence
        gender = None
        gender_confidence = 0.0
        
        if hasattr(face, 'gender'):
            # InsightFace returns gender as int: 1=Male, 0=Female
            # Some models return it as score between 0-1
            gender_value = face.gender
            
            # Handle different gender formats
            if isinstance(gender_value, (int, np.integer)):
                # Binary classification - the value itself might need calibration
                # Add slight bias correction (InsightFace tends to predict more males)
                if gender_value == 1:
                    gender = 'Male'
                    gender_confidence = 0.75  # Slightly lower confidence to allow temporal smoothing to correct
                else:
                    gender = 'Female'
                    gender_confidence = 0.75
            elif isinstance(gender_value, (float, np.floating)):
                # Score-based classification (0-1)
                # 0 = Female, 1 = Male
                # Apply calibration: Shift threshold slightly higher for male (0.55 instead of 0.5)
                # This helps balance the male bias in the model
                male_threshold = 0.55  # Slightly favor female to balance model bias
                
                if abs(gender_value - 0.5) < 0.20:  # Wider ambiguity range (0.30-0.70)
                    # Ambiguous gender - very low confidence
                    gender = 'Male' if gender_value > male_threshold else 'Female'
                    gender_confidence = 0.25  # Very low, temporal smoothing will filter
                else:
                    # Clear prediction
                    gender = 'Male' if gender_value > male_threshold else 'Female'
                    # Confidence based on distance from threshold
                    distance_from_threshold = abs(gender_value - male_threshold)
                    gender_confidence = min(1.0, distance_from_threshold * 2.5)  # Scale to 0-1
        
        # EXPRESSION/EMOTION DETECTION (7 basic emotions)
        expression = None
        expression_confidence = 0.0
        
        # Try to detect expression using facial landmarks and position
        # Basic heuristic based on mouth and eye positions
        # For better accuracy, you could integrate FER (Facial Expression Recognition) model
        if hasattr(face, 'landmark_2d_106'):
            # For now, return neutral as default
            # This can be enhanced with a dedicated emotion model
            expression = 'Neutral'
            expression_confidence = 0.6
        
        # OCCLUSION DETECTION using landmarks
        occlusion_score = 0.0
        
        if hasattr(face, 'kps') and face.kps is not None:
            # face.kps contains 5 landmarks: left_eye, right_eye, nose, left_mouth, right_mouth
            landmarks = face.kps
            
            # Check landmark visibility and symmetry
            if len(landmarks) >= 5:
                left_eye = landmarks[0]
                right_eye = landmarks[1]
                nose = landmarks[2]
                left_mouth = landmarks[3]
                right_mouth = landmarks[4]
                
                # Calculate face center
                face_center_x = (left_eye[0] + right_eye[0]) / 2
                face_center_y = (left_eye[1] + right_eye[1]) / 2
                
                # Check for landmarks near edges (sign of occlusion)
                h, w = face_img.shape[:2]
                edge_threshold = 0.1  # 10% from edge
                
                occlusion_indicators = 0
                
                # Check if key landmarks are near edges
                for point in landmarks:
                    x, y = point[0], point[1]
                    if (x < w * edge_threshold or x > w * (1 - edge_threshold) or
                        y < h * edge_threshold or y > h * (1 - edge_threshold)):
                        occlusion_indicators += 1
                
                # Check eye symmetry (occlusion often breaks symmetry)
                eye_distance = np.sqrt((right_eye[0] - left_eye[0])**2 + (right_eye[1] - left_eye[1])**2)
                left_eye_y_offset = abs(left_eye[1] - face_center_y)
                right_eye_y_offset = abs(right_eye[1] - face_center_y)
                
                if eye_distance > 0:
                    symmetry_diff = abs(left_eye_y_offset - right_eye_y_offset) / eye_distance
                    if symmetry_diff > 0.2:  # 20% asymmetry
                        occlusion_indicators += 1
                
                # Calculate occlusion score (0 = no occlusion, 1 = heavy occlusion)
                occlusion_score = min(1.0, occlusion_indicators / 4.0)
        
        # PREPROCESSING for occluded faces: Apply histogram equalization
        if occlusion_score > 0.3:
            # High occlusion - try to enhance face
            face_img_enhanced = enhance_brightness(face_img, target_mean=140)
            # Re-analyze with enhanced image (optional, can be expensive)
            # For now, just flag it
            pass
        
        return {
            'age': age,
            'gender': gender,
            'gender_confidence': gender_confidence,
            'expression': expression,
            'expression_confidence': expression_confidence,
            'occlusion_score': occlusion_score
        }
    
    except Exception as e:
        print(f"Error in face quality assessment: {e}")
        return None
