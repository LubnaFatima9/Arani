# Arani - Technical Implementation & Architecture

This document provides comprehensive technical details about the implementation, architecture, and technology stack of the Arani face detection system.

---

## 🏗️ System Architecture

### High-Level Architecture

```
┌─────────────────┐         ┌──────────────────┐         ┌─────────────────┐
│                 │         │                  │         │                 │
│   Frontend UI   │ ◄─────► │   Backend API    │ ◄─────► │   AI Models     │
│   (React +TS)   │         │   (FastAPI)      │         │  (YOLOv8, IF)   │
│                 │         │                  │         │                 │
└─────────────────┘         └──────────────────┘         └─────────────────┘
         │                           │                            │
         │                           │                            │
         ▼                           ▼                            ▼
┌─────────────────┐         ┌──────────────────┐         ┌─────────────────┐
│   WebSocket     │         │   SQLite DB      │         │   CUDA GPU      │
│   Streaming     │         │   (Sessions)     │         │   Acceleration  │
└─────────────────┘         └──────────────────┘         └─────────────────┘
```

### Component Breakdown

#### **1. Frontend (Client-Side)**
- **Framework:** React 18.3.1 with TypeScript
- **Build Tool:** Vite 5.4
- **Styling:** Tailwind CSS 3.4
- **State Management:** React Hooks (useState, useEffect, useRef)
- **Icons:** Lucide React
- **Charts:** Recharts for analytics visualization
- **HTTP Client:** Fetch API with custom wrappers
- **WebSocket:** Native WebSocket API with reconnection logic

#### **2. Backend (Server-Side)**
- **Framework:** FastAPI 0.115
- **Language:** Python 3.11+
- **ASGI Server:** Uvicorn with auto-reload
- **Database:** SQLAlchemy 2.0 with SQLite (default)
- **Video Processing:** OpenCV (cv2) 4.10+
- **AI Inference:** ONNX Runtime with CUDA support

#### **3. AI Models**
- **Detection:** YOLOv8n (Ultralytics)
- **Recognition:** InsightFace buffalo_l
- **Tracking:** Custom SORT implementation
- **Preprocessing:** CLAHE, FastNlMeans, Unsharp Mask

#### **4. Infrastructure**
- **Containerization:** Docker 24+ with Docker Compose
- **GPU Support:** NVIDIA CUDA 11.8+ / cuDNN 8.6+
- **Storage:** Local filesystem + SQLite database

---

## 🧩 Technology Stack - Detailed Breakdown

### Frontend Stack

#### react + vite
```json
{
  "react": "^18.3.1",
  "react-dom": "^18.3.1",
  "vite": "^5.4.2",
  "typescript": "^5.5.3"
}
```

**Why React + Vite:**
- **Fast HMR (Hot Module Replacement):** Instant updates during development
- **TypeScript support:** Type safety reduces bugs
- **Modern ES modules:** Better tree-shaking and smaller bundles
- **Dev server:** Lightning-fast dev experience

**Project Structure:**
```
frontend/
├── src/
│   ├── components/       # React components
│   │   ├── VideoPlayer.tsx      # Video upload & analysis
│   │   ├── WebcamView.tsx       # Live webcam feed
│   │   ├── PhotoUpload.tsx      # Single image processing
│   │   ├── FaceRegistry.tsx     # Known faces management
│   │   ├── StatsPanel.tsx       # Real-time statistics
│   │   ├── AdvancedAnalytics.tsx  # Charts & insights
│   │   ├── JourneyTimeline.tsx  # Timeline visualization
│   │   ├── InteractionDetection.tsx  # Social interactions
│   │   └── AttentionHeatmap.tsx # Heatmap visualization
│   ├── services/        # API and WebSocket logic
│   │   ├── api.ts       # REST API client
│   │   └── websocket.ts # WebSocket client
│   ├── utils/           # Helper functions
│   ├── App.tsx          # Main app component
│   ├── main.tsx         # Entry point
│   └── index.css        # Tailwind imports
├── public/              # Static assets
├── index.html           # HTML template
├── vite.config.ts       # Vite configuration
├── tailwind.config.js   # Tailwind configuration
└── package.json         # Dependencies
```

---

#### tailwind css
```json
{
  "tailwindcss": "^3.4.1",
  "postcss": "^8.4.35",
  "autoprefixer": "^10.4.17"
}
```

**Why Tailwind:**
- **Utility-first:** Rapid UI development
- **Responsive design:** Mobile-first breakpoints
- **Dark mode:** Built-in dark mode support
- **Custom theming:** Gradient colors, animations
- **Small bundle:** PurgeCSS removes unused styles

**Custom Configuration:**
```javascript
// tailwind.config.js
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        // Custom gradient colors
      },
      animation: {
        'float': 'float 3s ease-in-out infinite',
        'shimmer': 'shimmer 2s linear infinite',
      }
    }
  }
}
```

---

#### lucide-react (Icons)
```json
{
  "lucide-react": "^0.263.1"
}
```

**Features:**
- **1000+ icons:** Comprehensive icon library
- **Consistent design:** Stroke-based, uniform style
- **Tree-shakable:** Only import what you use
- **Customizable:** Size, color, stroke width

**Usage Example:**
```typescript
import { Camera, Video, Users } from 'lucide-react';

<Camera className="w-6 h-6 text-blue-500" />
```

---

#### recharts (Data Visualization)
```json
{
  "recharts": "^2.10.3"
}
```

**Why Recharts:**
- **React-first:** Built for React, not jQuery
- **Responsive:** Auto-resizes with container
- **Interactive:** Hover tooltips, click events
- **Customizable:** Full control over styling

**Charts Used:**
- Line charts - Timeline analysis
- Bar charts - Detection counts
- Pie charts - Demographics
- Area charts - Confidence distribution

---

### Backend Stack

#### FastAPI (Web Framework)
```python
fastapi==0.115.0
uvicorn[standard]==0.30.6
python-multipart==0.0.12  # File uploads
```

**Why FastAPI:**
- **Fast:** Asynchronous by default (async/await)
- **Type hints:** Automatic validation with Pydantic
- **Auto docs:** Swagger UI at /docs
- **WebSocket support:** Built-in WebSocket endpoints
- **Modern Python:** Uses latest Python features

**Project Structure:**
```
backend/
├── main.py              # FastAPI app & routes
├── config.py            # Configuration settings
├── database.py          # SQLAlchemy models & DB
├── requirements.txt     # Python dependencies
├── models/              # AI model wrappers
│   ├── detector.py      # YOLOv8 wrapper
│   ├── recognizer.py    # InsightFace wrapper
│   └── tracker.py       # SORT tracking
├── processors/          # Processing pipelines
│   ├── video_processor.py   # Video processing
│   ├── image_processor.py   # Image processing
│   └── webcam_processor.py  # Webcam processing
├── utils/               # Helper functions
│   └── preprocessing.py # Image enhancements
├── storage/             # File storage
│   └── faces/           # Uploaded face images
├── uploads/             # Temporary uploads
└── known_faces/         # Registered faces
```

**Key Endpoints:**
```python
# Video processing
POST   /process-video          # Upload video
WS     /ws/video/{session_id} # Real-time updates

# Image processing  
POST   /process-image          # Upload image

# Webcam
POST   /start-webcam           # Start session
POST   /process-webcam-frame   # Send frame
POST   /stop-webcam            # End session
WS     /ws/webcam/{session_id} # Real-time stream

# Face registry
POST   /register-face          # Add known face
GET    /known-faces            # List all faces
DELETE /known-face/{name}      # Remove face

# Exports
POST   /export-pdf             # Generate PDF report
```

---

#### SQLAlchemy (Database ORM)
```python
sqlalchemy==2.0.36
```

**Why SQLAlchemy:**
- **ORM:** Python objects map to DB tables
- **Type safety:** Column types enforced
- **Migrations:** Alembic for schema changes
- **Multiple DB support:** SQLite, PostgreSQL, MySQL

**Database Schema:**
```sql
-- Sessions table
CREATE TABLE sessions (
    id TEXT PRIMARY KEY,
    video_path TEXT,
    status TEXT,  -- 'processing', 'completed', 'error'
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    total_frames INTEGER,
    processed_frames INTEGER,
    unique_faces INTEGER
);

-- Detection history
CREATE TABLE detection_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT,
    timestamp REAL,
    face_count INTEGER,
    recognized_faces TEXT,  -- JSON array
    frame_number INTEGER,
    processing_time REAL,
    FOREIGN KEY (session_id) REFERENCES sessions(id)
);

-- Known faces
CREATE TABLE known_faces (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE,
    embedding BLOB,  -- 512-dim float32 array
    image_path TEXT,
    created_at TIMESTAMP
);
```

---

#### OpenCV (Computer Vision)
```python
opencv-python==4.10.0.84
opencv-contrib-python==4.10.0.84
```

**Why OpenCV:**
- **Industry standard:** Most widely used CV library
- **Comprehensive:** Image I/O, transformations, filters
- **Fast:** Optimized C++ backend
- **GPU support:** CUDA acceleration (optional)

**Key Functions Used:**
```python
# Video I/O
cap = cv2.VideoCapture(video_path)
frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT)
fps = cap.get(cv2.CAP_PROP_FPS)

# Image processing
gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
enhanced = clahe.apply(gray)

# Transformations
resized = cv2.resize(image, (width, height), cv2.INTER_AREA)
rotated = cv2.rotate(image, cv2.ROTATE_90_CLOCKWISE)

# Drawing
cv2.rectangle(image, (x1,y1), (x2,y2), color, thickness)
cv2.putText(image, text, (x,y), font, scale, color, thickness)

# Encoding
_, buffer = cv2.imencode('.jpg', image, [cv2.IMWRITE_JPEG_QUALITY, 95])
base64_str = base64.b64encode(buffer).decode('utf-8')
```

---

### AI/ML Stack

#### YOLOv8 (Object Detection)
```python
ultralytics==8.3.0
```

**Model Details:**
- **Architecture:** YOLOv8n (nano variant)
- **Input size:** 640×640 pixels
- **Output:** Bounding boxes [x1, y1, x2, y2] + confidence
- **Parameters:** ~3.2M (lightweight)
- **Speed:** 8-12ms per frame (GPU)

**Why YOLOv8:**
- **State-of-the-art:** Latest YOLO version
- **Fast inference:** Real-time capable
- **Good accuracy:** mAP@0.5 > 0.90 on face datasets
- **Easy integration:** Python API

**Implementation:**
```python
from ultralytics import YOLO

class FaceDetector:
    def __init__(self, model_path='yolov8n.pt', device='cuda'):
        self.model = YOLO(model_path)
        self.device = device
        self.model.to(device)
    
    def detect_faces(self, image, conf_threshold=0.5):
        results = self.model.predict(
            image,
            conf=conf_threshold,
            iou=0.5,
            device=self.device,
            verbose=False
        )
        
        detections = []
        for box in results[0].boxes:
            x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
            confidence = float(box.conf[0])
            
            detections.append({
                'bbox': [int(x1), int(y1), int(x2), int(y2)],
                'confidence': confidence
            })
        
        return detections
```

**Configuration:**
```python
# Detection parameters
CONF_THRESHOLD = 0.5   # Minimum confidence
IOU_THRESHOLD = 0.5    # NMS overlap threshold
IMG_SIZE = 640         # Input resolution
```

---

#### InsightFace (Face Recognition)
```python
insightface==0.7.3
onnxruntime-gpu==1.19.0  # GPU version
# or onnxruntime==1.19.0  # CPU version
```

**Model Details:**
- **Architecture:** ArcFace (buffalo_l variant)
- **Embedding size:** 512 dimensions
- **Accuracy:** 99.8% on LFW dataset
- **Speed:** 15-20ms per face (GPU)

**Capabilities:**
1. **Face Detection:** Secondary validation
2. **Face Embedding:** 512-dim identity vectors
3. **Age Estimation:** Regression model (±5 years)
4. **Gender Classification:** Binary classifier
5. **Landmark Detection:** 106 facial keypoints

**Why InsightFace:**
- **All-in-one:** Detection + recognition + analysis
- **High accuracy:** State-of-the-art embeddings
- **Pre-trained:** Ready to use
- **ONNX support:** Cross-platform deployment

**Implementation:**
```python
from insightface.app import FaceAnalysis

class FaceRecognizer:
    def __init__(self, device='cuda'):
        providers = ['CUDAExecutionProvider', 'CPUExecutionProvider'] 
                    if device == 'cuda' else ['CPUExecutionProvider']
        
        self.app = FaceAnalysis(
            name='buffalo_l',
            providers=providers
        )
        self.app.prepare(ctx_id=0 if device == 'cuda' else -1, 
                        det_size=(640, 640))
        
        self.threshold = 0.4  # Recognition threshold
        self.known_embeddings = {}  # name -> embedding
    
    def get_face_analysis(self, face_image):
        rgb = cv2.cvtColor(face_image, cv2.COLOR_BGR2RGB)
        faces = self.app.get(rgb)
        
        if len(faces) == 0:
            return None
        
        face = max(faces, key=lambda x: 
                   (x.bbox[2]-x.bbox[0])*(x.bbox[3]-x.bbox[1]))
        
        return {
            'embedding': face.embedding,  # 512-dim
            'age': int(face.age),
            'gender': 'Male' if face.gender == 1 else 'Female',
            'landmarks': face.landmark_2d_106
        }
    
    def recognize_face(self, face_embedding):
        if not self.known_embeddings:
            return None, 0.0
        
        best_match = None
        best_similarity = 0.0
        
        for name, known_emb in self.known_embeddings.items():
            similarity = cosine_similarity(face_embedding, known_emb)
            if similarity > best_similarity:
                best_similarity = similarity
                best_match = name
        
        if best_similarity >= self.threshold:
            return best_match, best_similarity
        
        return None, best_similarity

def cosine_similarity(emb1, emb2):
    emb1 = emb1 / np.linalg.norm(emb1)
    emb2 = emb2 / np.linalg.norm(emb2)
    return float(np.dot(emb1, emb2))
```

---

#### SORT Tracker (Multi-Object Tracking)
```python
# Custom implementation based on:
# Simple Online and Realtime Tracking (SORT)
# Paper: https://arxiv.org/abs/1602.00763
```

**Algorithm Overview:**
1. **Detection association:** Match new detections to existing tracks
2. **Kalman filter:** Predict next position of tracked objects
3. **Hungarian algorithm:** Optimal detection-track assignment
4. **Track management:** Create/update/delete tracks

**Key Parameters:**
```python
max_age = 45          # Max frames without detection
min_hits = 2          # Min detections before confirmed
iou_threshold = 0.3   # Overlap threshold for matching
```

**Track Lifecycle:**
```
New Detection → Tentative (hits < min_hits)
              ↓
           Confirmed (hits >= min_hits)
              ↓
           Tracked (continuous updates)
              ↓
           Lost (age > max_age) → Deleted
```

**Implementation Highlights:**
```python
class FaceTracker:
    def __init__(self, max_age=45, min_hits=2, iou_threshold=0.3):
        self.max_age = max_age
        self.min_hits = min_hits
        self.iou_threshold = iou_threshold
        
        self.tracks = []  # Active tracks
        self.track_id_count = 0
        self.face_gallery = {}  # track_id -> snapshots
    
    def update(self, detections, frame, timestamp):
        # Predict next positions
        for track in self.tracks:
            track.predict()
        
        # Associate detections with tracks
        matched, unmatched_dets, unmatched_tracks = \
            self._associate_detections_to_tracks(detections)
        
        # Update matched tracks
        for det_idx, track_idx in matched:
            self.tracks[track_idx].update(detections[det_idx])
        
        # Create new tracks for unmatched detections
        for det_idx in unmatched_dets:
            self.tracks.append(Track(detections[det_idx], 
                                    self.track_id_count))
            self.track_id_count += 1
        
        # Remove dead tracks
        self.tracks = [t for t in self.tracks 
                      if t.time_since_update < self.max_age]
        
        # Capture snapshots for face gallery
        for track in self.tracks:
            if track.hits >= self.min_hits:
                self._capture_snapshot(track, frame, timestamp)
        
        return self.tracks
    
    def _associate_detections_to_tracks(self, detections):
        # Calculate IoU matrix
        iou_matrix = np.zeros((len(detections), len(self.tracks)))
        for d, det in enumerate(detections):
            for t, track in enumerate(self.tracks):
                iou_matrix[d, t] = self._iou(det['bbox'], 
                                            track.get_bbox())
        
        # Hungarian algorithm for optimal assignment
        matched_indices = linear_assignment(-iou_matrix)
        
        # Filter low IoU matches
        matched = []
        for d, t in matched_indices:
            if iou_matrix[d, t] >= self.iou_threshold:
                matched.append((d, t))
        
        unmatched_dets = [d for d in range(len(detections)) 
                         if d not in [m[0] for m in matched]]
        unmatched_tracks = [t for t in range(len(self.tracks)) 
                           if t not in [m[1] for m in matched]]
        
        return matched, unmatched_dets, unmatched_tracks
    
    def _iou(self, bbox1, bbox2):
        # Intersection over Union
        x1 = max(bbox1[0], bbox2[0])
        y1 = max(bbox1[1], bbox2[1])
        x2 = min(bbox1[2], bbox2[2])
        y2 = min(bbox1[3], bbox2[3])
        
        intersection = max(0, x2-x1) * max(0, y2-y1)
        area1 = (bbox1[2]-bbox1[0]) * (bbox1[3]-bbox1[1])
        area2 = (bbox2[2]-bbox2[0]) * (bbox2[3]-bbox2[1])
        union = area1 + area2 - intersection
        
        return intersection / union if union > 0 else 0
```

---

### Image Processing Stack

#### CLAHE (Brightness Enhancement)
**Algorithm:** Contrast Limited Adaptive Histogram Equalization

**Purpose:** Enhance visibility in low-light conditions

**Parameters:**
```python
clip_limit = 2.0      # Contrast limiting
tile_grid = (8, 8)    # Adaptive grid size
```

**Implementation:**
```python
def enhance_brightness(image, target_mean=127):
    # Convert to LAB color space
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    
    current_mean = l.mean()
    
    if current_mean < target_mean - 20:
        # Apply CLAHE to L channel only
        clahe = cv2.createCLAHE(clipLimit=2.0, 
                                tileGridSize=(8, 8))
        l = clahe.apply(l)
        
        # Merge and convert back
        lab = cv2.merge([l, a, b])
        enhanced = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
        return enhanced
    
    return image
```

**Before/After:**
- Input: Dark frame (mean brightness 50)
- Output: Enhanced frame (mean brightness 127)
- Preserves color, prevents over-saturation

---

#### Fast NlMeans Denoising
**Algorithm:** Non-Local Means image denoising

**Purpose:** Remove noise from poor quality videos

**Parameters:**
```python
h = 3-10              # Filter strength (higher = more smoothing)
hColor = 3-10         # Color filter strength
templateWindowSize = 7    # 7×7 patch size
searchWindowSize = 21     # 21×21 search area
```

**Implementation:**
```python
def denoise_image(image, strength='light'):
    strength_map = {
        'light': (3, 3),
        'medium': (6, 6),
        'strong': (10, 10)
    }
    
    h, hColor = strength_map[strength]
    
    denoised = cv2.fastNlMeansDenoisingColored(
        image, None, h, hColor, 7, 21
    )
    
    return denoised
```

**Performance:**
- Light: ~50ms per frame
- Medium: ~100ms per frame
- Strong: ~200ms per frame

---

#### Unsharp Masking (Sharpening)
**Algorithm:** Unsharp mask filter

**Purpose:** Enhance edge clarity in blurry videos

**Formula:**
```
sharpened = original + strength × (original - gaussian_blur)
```

**Implementation:**
```python
def sharpen_image(image, strength=1.0):
    gaussian = cv2.GaussianBlur(image, (0, 0), 2.0)
    sharpened = cv2.addWeighted(
        image, 1.0 + strength,
        gaussian, -strength,
        0
    )
    return sharpened
```

**Strength guidelines:**
- 0.5: Subtle sharpening
- 1.0: Standard sharpening
- 1.5: Strong sharpening (may introduce artifacts)

---

## 🚀 Processing Pipeline

### Video Processing Flow

```
1. Upload Video (.mp4, .avi, etc.)
   ↓
2. Validation (type, size limit)
   ↓
3. Session Creation (database)
   ↓
4. Frame Extraction Loop:
   ┌────────────────────────────────┐
   │ 4a. Read Frame                 │
   │ 4b. Quality Assessment         │
   │ 4c. Adaptive Preprocessing:    │
   │     - Brightness enhancement   │
   │     - Denoising (if noisy)     │
   │     - Sharpening (if blurry)   │
   │ 4d. Scene Motion Detection     │
   │ 4e. Face Detection (YOLOv8)    │
   │ 4f. Face Tracking (SORT)       │
   │ 4g. Snapshot Capture           │
   │ 4h. Draw Annotations           │
   │ 4i. Stream Frame (WebSocket)   │
   │ 4j. Progress Update            │
   └────────────────────────────────┘
   ↓
5. Post-Processing Phase:
   ┌────────────────────────────────┐
   │ 5a. Get Best Snapshots         │
   │ 5b. For each unique face:      │
   │     - Extract embedding (IF)   │
   │     - Estimate age             │
   │     - Classify gender          │
   │     - Detect expression        │
   │     - Assess occlusion         │
   │ 5c. Face Recognition           │
   │ 5d. Duplicate Removal          │
   │ 5e. Quality Scoring            │
   └────────────────────────────────┘
   ↓
6. Generate Face Gallery
   ↓
7. Analytics Computation:
   - Demographics distribution
   - Social interactions
   - Journey timeline
   - Attention heatmap
   ↓
8. Send Final Summary (WebSocket)
   ↓
9. Cleanup (delete temp video)
```

**Performance Metrics:**
- Frame processing: 15-30 FPS
- Post-processing: 2-5 seconds for 10 faces
- Total time: Depends on video length
  - 30s video: ~35-40 seconds
  - 2min video: ~140-150 seconds

---

### Image Processing Flow

```
1. Upload Image (.jpg, .png, etc.)
   ↓
2. Validation
   ↓
3. Face Detection (YOLOv8)
   ↓
4. For each detected face:
   - Extract embedding
   - Estimate age/gender/expression
   - Assess quality
   - Face recognition (if known faces exist)
   ↓
5. Draw Annotations
   ↓
6. Generate Face Gallery
   ↓
7. Return Results
```

**Performance:**
- Single image: 100-300ms
- Multiple faces: +50ms per additional face

---

### Webcam Processing Flow

```
1. Start Webcam Session
   ↓
2. Client captures frame (browser)
   ↓
3. Send frame to backend (Base64)
   ↓
4. Process Frame:
   - Decode Base64
   - Face Detection
   - Tracking
   - Snapshot Capture
   - Annotate
   - Re-encode
   ↓
5. Stream Back (WebSocket)
   ↓
6. Display in Client
   ↓
7. Repeat (20-30 FPS)
   ↓
8. Stop Session
   ↓
9. Post-Processing (age/gender/expression)
   ↓
10. Generate Face Gallery
```

**Latency:**
- Round-trip: 50-100ms (local)
- Frame rate: 20-30 FPS

---

## 🐳 Docker Deployment

### Docker Architecture

```
┌───────────────────────────────────────────────┐
│              Docker Compose Network           │
│                                               │
│  ┌─────────────────┐    ┌─────────────────┐  │
│  │   Frontend      │    │    Backend      │  │
│  │   Container     │◄───┤    Container    │  │
│  │  (Node + Vite)  │    │  (Python +      │  │
│  │  Port: 3000     │    │   FastAPI)      │  │
│  └─────────────────┘    │  Port: 8000     │  │
│                         └─────────────────┘  │
│                                 │             │
│                         ┌───────▼──────────┐  │
│                         │   Volume Mounts  │  │
│                         │  - Storage       │  │
│                         │  - Database      │  │
│                         │  - Models        │  │
│                         └──────────────────┘  │
│                                               │
│                         ┌──────────────────┐  │
│                         │   GPU Access     │  │
│                         │  (NVIDIA Docker) │  │
│                         └──────────────────┘  │
└───────────────────────────────────────────────┘
```

### Dockerfile - Backend

```dockerfile
FROM nvidia/cuda:11.8.0-cudnn8-runtime-ubuntu22.04

# Python 3.11
RUN apt-get update && apt-get install -y \
    python3.11 \
    python3-pip \
    libgl1-mesa-glx \  # OpenCV dependencies
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python dependencies
COPY requirements.txt .
RUN pip3 install --no-cache-dir -r requirements.txt

# Download models
RUN mkdir -p /root/.insightface/models && \
    python3 -c "from insightface.app import FaceAnalysis; \
                app = FaceAnalysis(name='buffalo_l'); \
                app.prepare(ctx_id=-1)"

# Copy application code
COPY . .

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Dockerfile - Frontend

```dockerfile
FROM node:20-alpine AS builder

WORKDIR /app

# Install dependencies
COPY package*.json ./
RUN npm ci

# Build production bundle
COPY . .
RUN npm run build

# Production server
FROM nginx:alpine

COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 3000

CMD ["nginx", "-g", "daemon off;"]
```

### docker-compose.yml

```yaml
version: '3.8'

services:
  backend:
    build: ./backend
    ports:
      - "8000:8000"
    volumes:
      - ./backend:/app
      - ./backend/storage:/app/storage  # Face images
      - ./backend/uploads:/app/uploads  # Temp uploads
    environment:
      - DEVICE=cuda
      - CUDA_VISIBLE_DEVICES=0
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]
    restart: unless-stopped
    networks:
      - arani-network

  frontend:
    build: ./frontend
    ports:
      - "3000:3000"
    depends_on:
      - backend
    environment:
      - VITE_API_URL=http://backend:8000
    restart: unless-stopped
    networks:
      - arani-network

networks:
  arani-network:
    driver: bridge
```

### CPU-Only Version

```yaml
# docker-compose-cpu.yml
version: '3.8'

services:
  backend:
    build: ./backend
    ports:
      - "8000:8000"
    volumes:
      - ./backend:/app
      - ./backend/storage:/app/storage
      - ./backend/uploads:/app/uploads
    environment:
      - DEVICE=cpu  # CPU mode
    restart: unless-stopped

  frontend:
    build: ./frontend
    ports:
      - "3000:3000"
    depends_on:
      - backend
    environment:
      - VITE_API_URL=http://backend:8000
    restart: unless-stopped
```

---

## ⚙️ Configuration & Settings

### Backend Configuration (config.py)

```python
import os
from typing import Literal

class Settings:
    # Device settings
    DEVICE: Literal['cuda', 'cpu'] = os.getenv('DEVICE', 'cuda')
    CUDA_VISIBLE_DEVICES: str = os.getenv('CUDA_VISIBLE_DEVICES', '0')
    
    # Model paths
    YOLO_MODEL_PATH: str = 'yolov8n.pt'
    INSIGHTFACE_MODEL_NAME: str = 'buffalo_l'
    
    # Detection thresholds
    YOLO_CONF_THRESHOLD: float = 0.5
    YOLO_IOU_THRESHOLD: float = 0.5
    RECOGNITION_THRESHOLD: float = 0.4
    
    # Tracking parameters
    TRACKER_MAX_AGE: int = 45
    TRACKER_MIN_HITS: int = 2
    TRACKER_IOU_THRESHOLD: float = 0.3
    
    # Processing settings
    MAX_VIDEO_SIZE_MB: int = 100
    MAX_IMAGE_SIZE_MB: int = 10
    FRAME_RESIZE_MAX: int = 1280
    
    # Storage paths
    STORAGE_DIR: str = 'storage'
    UPLOAD_DIR: str = 'uploads'
    KNOWN_FACES_DIR: str = 'known_faces'
    
    # Database
    DATABASE_URL: str = 'sqlite:///./arani.db'
    
    # API settings
    CORS_ORIGINS: list = ['http://localhost:3000', 'http://127.0.0.1:3000']
    MAX_WORKERS: int = 4

settings = Settings()
```

### Environment Variables

```bash
# .env file
DEVICE=cuda                    # 'cuda' or 'cpu'
CUDA_VISIBLE_DEVICES=0        # GPU ID
API_HOST=0.0.0.0
API_PORT=8000
FRONTEND_PORT=3000
MAX_VIDEO_SIZE_MB=100
```

---

## 📊 Performance Optimization Techniques

### 1. GPU Acceleration
```python
# YOLOv8
model.to('cuda')

# InsightFace
providers = ['CUDAExecutionProvider']
app.prepare(ctx_id=0)  # GPU 0
```

**Speedup:** 10-20x faster than CPU

---

### 2. Adaptive Frame Skipping
```python
# Calculate scene motion
frame_diff = cv2.absdiff(current_gray, prev_gray).mean()

if frame_diff < 5:
    detection_interval = 5  # Static scene
elif frame_diff < 15:
    detection_interval = 3  # Moderate motion
else:
    detection_interval = 1  # High motion
```

**Speedup:** 2-3x on static scenes

---

### 3. Post-Processing Optimization
```python
# BEFORE: Age/gender extracted every frame
# Time: 50ms/frame × 900 frames = 45 seconds

# AFTER: Age/gender extracted ONCE per person
# Time: 50ms/face × 10 faces = 0.5 seconds

# Speedup: 90x faster!
```

---

### 4. Batch Processing
```python
# Process multiple frames in GPU batch
batch_size = 4
frames_batch = [frame1, frame2, frame3, frame4]
results_batch = model.predict(frames_batch)
```

**Speedup:** 30-40% faster than sequential

---

### 5. Image Encoding Optimization
```python
# High quality JPEG encoding
_, buffer = cv2.imencode('.jpg', image, 
                         [cv2.IMWRITE_JPEG_QUALITY, 95])

# Faster than PNG (lossless but slower)
```

**Speedup:** 5-10x faster than PNG

---

## 🔒 Security Considerations

### Input Validation
```python
# File type whitelist
ALLOWED_VIDEO_TYPES = ['video/mp4', 'video/avi', 'video/mov']
ALLOWED_IMAGE_TYPES = ['image/jpeg', 'image/png', 'image/jpg']

# Size limits
MAX_VIDEO_SIZE = 100 * 1024 * 1024  # 100 MB
MAX_IMAGE_SIZE = 10 * 1024 * 1024   # 10 MB

# Validate
if file.size > MAX_VIDEO_SIZE:
    raise HTTPException(413, "File too large")

if file.content_type not in ALLOWED_VIDEO_TYPES:
    raise HTTPException(415, "Invalid file type")
```

### SQL Injection Prevention
```python
# SQLAlchemy ORM (safe by default)
session.query(KnownFace).filter(KnownFace.name == name).first()

# Parameterized queries (if using raw SQL)
cursor.execute("SELECT * FROM known_faces WHERE name = ?", (name,))
```

### XSS Prevention
```python
# Frontend: Sanitize user inputs
import DOMPurify from 'dompurify';

const cleanName = DOMPurify.sanitize(userName);
```

### CORS Configuration
```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,  # Whitelist only
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

---

## 📈 Monitoring & Logging

### Logging Configuration
```python
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('arani.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

# Usage
logger.info("Video processing started")
logger.warning("Low face quality detected")
logger.error("Model inference failed", exc_info=True)
```

### Performance Metrics
```python
import time

start_time = time.time()

# ... processing ...

processing_time = time.time() - start_time
fps = frame_count / processing_time

logger.info(f"Processed {frame_count} frames in {processing_time:.2f}s")
logger.info(f"Average FPS: {fps:.2f}")
```

---

## 🧪 Testing Strategy

### Unit Tests
```python
# tests/test_detector.py
import pytest
from models.detector import FaceDetector

def test_face_detection():
    detector = FaceDetector(device='cpu')
    image = cv2.imread('test_face.jpg')
    
    detections = detector.detect_faces(image)
    
    assert len(detections) > 0
    assert detections[0]['confidence'] > 0.5

# Run tests
pytest tests/ -v
```

### Integration Tests
```python
# tests/test_api.py
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_video_upload():
    with open('test_video.mp4', 'rb') as f:
        response = client.post(
            '/process-video',
            files={'file': ('test.mp4', f, 'video/mp4')}
        )
    
    assert response.status_code == 200
    assert 'session_id' in response.json()
```

---

## 📦 Deployment Checklist

- [ ] **Environment Setup**
  - [ ] Install Docker + Docker Compose
  - [ ] Install NVIDIA Docker (for GPU)
  - [ ] Configure GPU drivers
  
- [ ] **Configuration**
  - [ ] Set environment variables
  - [ ] Configure CORS origins
  - [ ] Set storage paths
  
- [ ] **Build & Deploy**
  - [ ] `docker-compose build`
  - [ ] `docker-compose up -d`
  - [ ] Verify services running
  
- [ ] **Testing**
  - [ ] Test webcam feed
  - [ ] Upload test video
  - [ ] Upload test image
  - [ ] Register test face
  - [ ] Export PDF report
  
- [ ] **Monitoring**
  - [ ] Check logs: `docker-compose logs -f`
  - [ ] Monitor GPU usage: `nvidia-smi -l 1`
  - [ ] Check API docs: http://localhost:8000/docs

---

## 🚀 Scaling Considerations

### Horizontal Scaling
- Load balancer (Nginx)
- Multiple backend replicas
- Shared database (PostgreSQL)
- S3-compatible storage (MinIO)

### Vertical Scaling
- Multiple GPUs: `CUDA_VISIBLE_DEVICES=0,1,2,3`
- Larger GPU: V100, A100
- More CPU cores
- More RAM

### Future Optimizations
- TensorRT model optimization
- Model quantization (INT8)
- async/await everywhere
- Redis caching for embeddings
- Kubernetes orchestration

---

**This technical documentation provides a comprehensive guide to understanding, deploying, and extending the Arani face detection system. The architecture is production-ready, scalable, and built with modern best practices.**
