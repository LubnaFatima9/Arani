import cv2
import numpy as np
from typing import Dict, List, Optional, Tuple
from insightface.app import FaceAnalysis
from config import settings
import os


class FaceRecognizer:
    """Face recognition using InsightFace (ArcFace)"""

    def __init__(self):
        self.device = settings.device
        self.threshold = settings.recognition_threshold

        print(f"ðŸš€ Loading InsightFace on {settings.device_name}...")

        providers = ['CUDAExecutionProvider', 'CPUExecutionProvider'] if self.device == 'cuda' else ['CPUExecutionProvider']
        self.app = FaceAnalysis(name='buffalo_l', providers=providers)
        self.app.prepare(ctx_id=0 if self.device == 'cuda' else -1, det_size=(640, 640))

        print("âœ… InsightFace loaded successfully")

        # Each person maps to a LIST of embeddings (nearest-neighbour approach).
        # Storing multiple per-image embeddings is significantly more accurate than
        # a single averaged vector, especially with blurry / low-quality video.
        self.known_embeddings: Dict[str, List[np.ndarray]] = {}
        self.recognition_count = 0

    # â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    # Embedding extraction
    # â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

    def get_embedding(self, face_image: np.ndarray) -> Optional[np.ndarray]:
        """Extract face embedding from image (BGR). Returns 512-dim vector or None."""
        try:
            rgb_image = cv2.cvtColor(face_image, cv2.COLOR_BGR2RGB)
            faces = self.app.get(rgb_image)
            if len(faces) == 0:
                return None
            face = max(faces, key=lambda x: (x.bbox[2] - x.bbox[0]) * (x.bbox[3] - x.bbox[1]))
            return face.embedding
        except Exception:
            return None

    def get_face_analysis(self, face_image: np.ndarray) -> Optional[Dict]:
        """Get embedding + age + gender for the largest face in the image."""
        try:
            rgb_image = cv2.cvtColor(face_image, cv2.COLOR_BGR2RGB)
            faces = self.app.get(rgb_image)
            if len(faces) == 0:
                return None
            face = max(faces, key=lambda x: (x.bbox[2] - x.bbox[0]) * (x.bbox[3] - x.bbox[1]))
            return {
                'embedding': face.embedding,
                'age': int(face.age) if hasattr(face, 'age') else None,
                'gender': 'Male' if (hasattr(face, 'gender') and face.gender == 1) else 'Female' if hasattr(face, 'gender') else None,
            }
        except Exception:
            return None

    # â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    # Known-face management
    # â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

    def add_known_face(self, name: str, embedding: np.ndarray):
        """Add one embedding to a person's embedding list."""
        if name not in self.known_embeddings:
            self.known_embeddings[name] = []
        self.known_embeddings[name].append(embedding)

    def load_known_faces(self, embeddings_dict):
        """Load all per-person embedding lists at once (from DB).
        Accepts both Dict[str, List[ndarray]] and Dict[str, ndarray] for safety."""
        normalised: Dict[str, List[np.ndarray]] = {}
        for name, val in embeddings_dict.items():
            if isinstance(val, np.ndarray):
                # Single averaged embedding — wrap in a list
                normalised[name] = [val.flatten().astype(np.float32)]
            elif isinstance(val, list):
                normalised[name] = [np.array(e).flatten().astype(np.float32) for e in val]
            else:
                normalised[name] = [np.array(val).flatten().astype(np.float32)]
        self.known_embeddings = normalised
        total = sum(len(v) for v in normalised.values())
        print(f"ðŸ“š Loaded {len(self.known_embeddings)} people, {total} total embeddings into recognizer")

    # â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    # Recognition
    # â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

    def cosine_similarity(self, e1: np.ndarray, e2: np.ndarray) -> float:
        """Cosine similarity between two embeddings (handles un-normalised inputs)."""
        e1 = np.array(e1).flatten()
        e2 = np.array(e2).flatten()
        e1 = e1 / (np.linalg.norm(e1) + 1e-8)
        e2 = e2 / (np.linalg.norm(e2) + 1e-8)
        return float(np.dot(e1, e2))

    def recognize_face(self, face_embedding: np.ndarray,
                       confidence_gap: float = 0.02) -> Tuple[Optional[str], float]:
        """
        Nearest-neighbour recognition across ALL stored embeddings with a
        confidence-gap safety check.

        Args:
            face_embedding:  Query embedding.
            confidence_gap:  Minimum required gap between the best and 2nd-best
                             person scores.  Prevents wrong matches when two people
                             have very similar embeddings (common with blurry video).

        Returns:
            (name, best_similarity)  or  (None, best_sim) if threshold / gap not met.
        """
        if not self.known_embeddings:
            return None, 0.0

        # Best similarity per person (across all their stored embeddings)
        per_person_best: Dict[str, float] = {}
        for name, emb_list in self.known_embeddings.items():
            best = max(self.cosine_similarity(face_embedding, emb) for emb in emb_list)
            per_person_best[name] = best

        # Sort descending
        ranked = sorted(per_person_best.items(), key=lambda kv: kv[1], reverse=True)
        best_name, best_sim = ranked[0]
        second_sim = ranked[1][1] if len(ranked) > 1 else 0.0

        # Must beat the threshold
        if best_sim < self.threshold:
            return None, best_sim

        # Must be meaningfully better than the runner-up
        if best_sim - second_sim < confidence_gap:
            return None, best_sim

        self.recognition_count += 1
        return best_name, best_sim

    def recognize_face_batch(self, face_embeddings: List[np.ndarray]) -> List[Tuple[Optional[str], float]]:
        """Recognise multiple faces."""
        return [self.recognize_face(emb) for emb in face_embeddings]

    # â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    # Utilities
    # â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

    def register_face_from_image(self, image_path: str, name: str) -> bool:
        """Register a face from an image file path."""
        if not os.path.exists(image_path):
            return False
        image = cv2.imread(image_path)
        if image is None:
            return False
        embedding = self.get_embedding(image)
        if embedding is None:
            return False
        self.add_known_face(name, embedding)
        print(f"âœ… Registered face: {name}")
        return True

    def get_face_quality_score(self, face_image: np.ndarray) -> float:
        """Estimate face quality score 0â€“1 (blur + brightness)."""
        h, w = face_image.shape[:2]
        if h < 50 or w < 50:
            return 0.0
        gray = cv2.cvtColor(face_image, cv2.COLOR_BGR2GRAY)
        blur_score = min(cv2.Laplacian(gray, cv2.CV_64F).var() / 100.0, 1.0)
        brightness_score = 1.0 - abs(gray.mean() - 127) / 127.0
        return blur_score * 0.7 + brightness_score * 0.3
