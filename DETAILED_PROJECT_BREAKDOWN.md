# Arani - Full Technical Project Breakdown

This document is a deep technical walkthrough of the Arani project. It explains what every important file does, how the system works end to end, why the stack was chosen, and which code paths matter most in an interview.

## 1. What This Project Is

Arani is a full-stack face detection, face recognition, and analytics system.

The user can:
- upload a photo and get annotated face detection results,
- upload a video and watch detections stream in real time,
- open a webcam feed and see live face overlays,
- register known people into a local face database,
- run an evaluation workflow against ground-truth Excel data,
- export reports in PDF, JSON, CSV, and Excel-like outputs.

The architecture is intentionally split into a React frontend and a Python backend because the UI needs to be interactive and real-time, while the backend needs access to computer-vision libraries, model inference, file processing, and database storage.

---

## 2. High-Level Architecture

The system is organized into these layers:

1. Frontend presentation layer
   - React + TypeScript UI
   - webcam capture
   - file uploads
   - charts, dashboards, galleries
   - WebSocket clients for live updates

2. Backend API layer
   - FastAPI endpoints
   - WebSocket endpoints
   - file upload handling
   - session and result management

3. AI / CV processing layer
   - YOLOv8 face/person detection
   - InsightFace embedding extraction and recognition
   - tracking logic across frames
   - preprocessing for brightness, blur, and resizing

4. Persistence layer
   - SQLite database
   - registered faces
   - per-person embeddings
   - session statistics
   - detection history

5. Export / evaluation layer
   - PDF report generation
   - confusion matrix generation
   - CSV and JSON exports
   - evaluation against Excel ground truth

---

## 3. Why These Technologies Were Used

### Frontend choices

- React: the app is state-heavy and mode-driven. Each mode has different live data, controls, and result views, so React’s component model fits well.
- TypeScript: the frontend passes structured JSON from backend to many components. TypeScript reduces mistakes when handling detection objects, gallery records, and evaluation metrics.
- Vite: fast dev server, instant rebuilds, and a modern frontend build pipeline.
- Tailwind CSS: the UI contains many panels, overlays, badges, gradients, and cards. Tailwind is fast for building and iterating on this kind of dashboard-style interface.
- Lucide React: lightweight icon system for a polished UI without large dependencies.
- Recharts: charts for confidence distribution, timelines, FPS history, and analytics.
- WebSocket client code: needed because video/webcam processing is streaming, not one-shot.

### Backend choices

- FastAPI: async request handling, automatic OpenAPI docs, file uploads, and native WebSocket support.
- OpenCV: the core library for reading videos, resizing frames, drawing boxes, and encoding images.
- Ultralytics YOLOv8: fast object detection, used here as the primary face/person detector.
- InsightFace: embedding extraction, recognition, and also age/gender/landmark analysis.
- ONNX Runtime / ONNX Runtime GPU: efficient inference backend for FaceAnalysis models.
- PyTorch: device detection and CUDA checks; also commonly present in this stack for ML compatibility.
- SQLite + aiosqlite: local, simple persistence for a hackathon-friendly deployment.
- ReportLab / Pandas / scikit-learn / seaborn / matplotlib / openpyxl / xlsxwriter: evaluation and report generation.

### Deployment choices

- Docker / Docker Compose: the project is designed to run as a frontend + backend pair with an optional GPU.
- NVIDIA GPU support: accelerates inference and improves real-time performance.
- CPU fallback: the project can still run on machines without a GPU.

---

## 4. Repository Map, File by File

### Root files

#### [README.md](README.md)
The main project landing page. It explains the product vision, features, quick start, and architecture at a high level. It is useful for marketing and a quick demo explanation, but it is not the source of truth for the runtime code.

#### [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md)
Explains the problem statement, theme, why the project exists, and how it solves a real-world face detection problem. Good for interview answers about motivation and impact.

#### [TECHNICAL_IMPLEMENTATION.md](TECHNICAL_IMPLEMENTATION.md)
The technical design document. It describes the stack, system architecture, and major implementation choices. This is the best file for a structured technical explanation.

#### [FEATURES_DETAILED.md](FEATURES_DETAILED.md)
The feature specification document. It goes feature by feature and explains the intended behavior, algorithms, and UX details.

#### [EVALUATION_GUIDE.md](EVALUATION_GUIDE.md)
Documentation for the evaluation workflow and how to use the evaluation mode.

#### [docker-compose.yml](docker-compose.yml)
Production-like Docker Compose file for GPU-capable systems. It runs backend and frontend containers, maps ports, mounts upload/known-face storage, and enables NVIDIA runtime.

#### [docker-compose-cpu.yml](docker-compose-cpu.yml)
CPU-only Docker Compose variant. Same architecture as the GPU version, but forces CPU mode through environment variables and removes GPU-specific runtime settings.

#### [start.ps1](start.ps1)
Windows startup helper script. It is the easiest entry point for a local demo on Windows because the repository is clearly targeting that platform.

#### [.env.example](.env.example)
Template for environment variables. Usually includes backend host/port, CORS, GPU settings, and frontend/backend URLs.

#### [.gitignore](.gitignore)
Standard ignore rules. It keeps generated files, local environments, build artifacts, and large runtime outputs out of version control.

---

### backend/

#### [backend/main.py](backend/main.py)
This is the FastAPI application entry point.

What it does:
- creates the FastAPI app,
- configures CORS,
- mounts static upload directories,
- instantiates the processors,
- defines health, upload, WebSocket, registration, export, and evaluation routes,
- initializes the database at startup.

This file is the orchestration layer. It does not implement the full AI logic itself; instead, it coordinates the processors and database.

Important routes:
- `/` and `/health` for health checks,
- `/api/process-image` for image analysis,
- `/api/process-video` for video upload initiation,
- `/ws/process-video/{session_id}` for streaming processed video results,
- `/ws/webcam/{session_id}` for live webcam streams,
- `/api/register-face` and `/api/register-face-bulk` for face registration,
- `/api/known-faces` and `/api/known-faces/{face_id}` for face registry CRUD,
- `/api/session/{session_id}/history` and `/api/session/{session_id}/stats` for stored results,
- `/api/export/pdf` and `/api/session/{session_id}/export/pdf` for reports,
- `/api/evaluate` and `/api/evaluate/{eval_id}/download/{report_type}` for the evaluation pipeline.

Representative code path:

```python
@app.post("/api/process-image")
async def process_image(file: UploadFile = File(...)):
    # save upload
    # call image_processor.process_image(...)
    # encode annotated image as base64
    # return detections and gallery
```

Why this file matters in an interview:
- it shows how the whole system is wired,
- it proves the app is async and supports WebSockets,
- it shows that the backend is the control plane for all processing modes.

#### [backend/config.py](backend/config.py)
Configuration and environment management.

What it does:
- defines a Pydantic settings class,
- reads `.env` values,
- stores backend host/port, CORS, GPU mode, database path, upload directories, and limits,
- exposes `device` and `device_name` helpers,
- creates upload directories on startup.

Why it matters:
- it centralizes runtime configuration,
- it handles GPU vs CPU fallback,
- it ensures storage paths exist before processing begins.

#### [backend/database.py](backend/database.py)
Async SQLite data access layer.

What it stores:
- `known_faces`: one averaged embedding per registered person,
- `face_embeddings_multi`: multiple embeddings per person for better recognition accuracy,
- `detection_history`: frame-by-frame or timestamped detection logs,
- `sessions`: summary rows per video/webcam session.

What it does:
- initializes tables,
- inserts and deletes registered faces,
- loads embeddings into memory for recognition,
- stores per-session detection history,
- updates session statistics.

Why the dual embedding tables exist:
- `known_faces` is the simple display/fallback representation,
- `face_embeddings_multi` is the more accurate recognition representation because the matcher can compare against multiple photos per identity rather than one averaged vector.

Representative concept:

```python
# known_faces -> one averaged embedding per person
# face_embeddings_multi -> all individual embeddings per person
```

This is one of the most important design choices in the project.

#### [backend/migrate_known_faces.py](backend/migrate_known_faces.py)
Utility script for migrating existing registered face embeddings from `known_faces` into `face_embeddings_multi`.

What it does:
- opens the SQLite DB directly,
- creates the multi-embedding table if needed,
- clears old multi-embedding rows,
- copies normalized embeddings from `known_faces` to `face_embeddings_multi`.

Why it exists:
- it upgrades older registrations without forcing the user to re-upload faces,
- it is a quick maintenance tool, not part of the main runtime.

#### [backend/Dockerfile](backend/Dockerfile)
Container build definition for the backend. It installs Python dependencies and sets up the FastAPI runtime environment.

#### [backend/requirements.txt](backend/requirements.txt)
Pinned Python dependency list.

Main categories:
- web/API: FastAPI, Uvicorn, python-multipart, websockets, pydantic,
- vision/AI: OpenCV, Ultralytics, MediaPipe, InsightFace, ONNX Runtime, Torch, Torchvision, NumPy, Pillow,
- storage: aiosqlite,
- analytics/reporting: pandas, scikit-learn, matplotlib, seaborn, reportlab, openpyxl, xlsxwriter, scipy,
- utilities: tqdm.

The dependencies are not random; they map directly to the runtime architecture.

#### [backend/models/__init__.py](backend/models/__init__.py)
Package initializer for the model layer. It enables clean imports from the `models` package.

#### [backend/models/detector.py](backend/models/detector.py)
Detection layer.

What it does:
- loads a YOLOv8 model,
- tries to load a face-specific model if available,
- falls back to standard YOLOv8n if needed,
- optionally uses InsightFace for more accurate photo detection,
- applies non-maximum suppression to remove duplicate boxes,
- extracts face crops from bounding boxes.

Core behavior:
- fast mode uses YOLO only,
- accurate mode uses InsightFace only,
- ensemble mode combines YOLO + InsightFace and suppresses overlaps.

Why it matters:
- this is the actual face localization engine,
- it drives every downstream step: tracking, recognition, gallery capture, and analytics.

Representative code path:

```python
def detect(self, frame, use_ensemble=False, use_accurate=False):
    if use_ensemble and self.insightface_app is not None:
        yolo_detections = self.detect_yolo(frame)
        insightface_detections = self.detect_insightface(frame)
        return self.non_max_suppression(yolo_detections + insightface_detections)
```

#### [backend/models/recognizer.py](backend/models/recognizer.py)
Recognition layer.

What it does:
- loads InsightFace FaceAnalysis,
- extracts embeddings from face crops,
- optionally extracts age and gender,
- stores known embeddings per person,
- compares query embeddings to registered embeddings using cosine similarity,
- applies a threshold and a confidence-gap filter.

Why it matters:
- this is the identity engine,
- it determines whether a detected face becomes a named person or remains unknown.

Important design detail:
- instead of one template per person, the recognizer can work with multiple embeddings for the same person,
- this improves robustness against angle, blur, occlusion, and lighting variation.

Representative code path:

```python
def recognize_face(self, face_embedding, confidence_gap=0.02):
    # compare against every embedding for every person
    # keep best similarity per person
    # reject if below threshold or too close to runner-up
```

#### [backend/models/tracker.py](backend/models/tracker.py)
Tracking and gallery management layer.

What it does:
- maintains track IDs across frames,
- matches detections to tracks using IoU,
- removes stale tracks,
- smooths bbox motion,
- stores face snapshots per track,
- deduplicates gallery entries,
- optionally smooths demographic estimates across multiple samples.

Why it matters:
- tracking prevents the same person from being counted as a new face every frame,
- the face gallery is cleaner because the tracker stores the best snapshot per track,
- analytics like journey timelines depend on consistent IDs.

Very important behavior:
- `get_face_gallery(filtered=True)` returns only the best snapshot per track,
- it also applies duplicate suppression based on IoU, relative size, and time difference.

Representative concept:

```python
# same person may appear in multiple frames
# tracker keeps a single identity over time
# gallery stores snapshots, then filters to the best one
```

#### [backend/processors/__init__.py](backend/processors/__init__.py)
Package initializer for the processor layer.

#### [backend/processors/image_processor.py](backend/processors/image_processor.py)
Single-image pipeline.

What it does:
- loads known embeddings from the database,
- preprocesses the image,
- runs accurate face detection,
- extracts embeddings for each face,
- recognizes identities,
- computes quality and occlusion information,
- builds an annotated image,
- creates a face gallery with high-quality crops,
- optionally stores detection history.

Important details:
- it prefers accurate detection for photos,
- it falls back to YOLO if InsightFace detection fails,
- it creates base64-encoded crops for the frontend,
- it validates crop size and quality before accepting a face.

This is the best file to understand the photo upload feature.

#### [backend/processors/video_processor.py](backend/processors/video_processor.py)
Video pipeline.

What it does:
- loads known embeddings,
- creates a detection session,
- opens the uploaded video with OpenCV,
- measures FPS, duration, and frame count,
- adaptively decides how often to run detection,
- uses the tracker to carry detections across skipped frames,
- captures face snapshots from the original full-resolution frame,
- stores periodic detection history,
- does post-processing to compute age, gender, expression, and occlusion on the best snapshots,
- returns a final face gallery and summary.

Why this file is important:
- it is the most technically interesting runtime path,
- it balances performance and accuracy,
- it explains how the system can stream a long video without freezing the UI.

Important behavior:
- detection interval changes based on scene motion,
- ensemble detection is used periodically rather than every frame,
- tracked faces are predicted on skipped frames to keep the overlay smooth,
- gallery snapshots are taken from the original frame, not the resized processing frame,
- demographic analysis happens after playback so the live stream stays responsive.

Representative code path:

```python
should_detect = (frame_number - last_detection_frame >= detection_interval)
if should_detect:
    processed_frame, scale = preprocess_frame(frame, enhance=True, resize_max=640)
    detections = self.detector.detect(processed_frame, use_ensemble=use_ensemble)
    current_detections = self.tracker.update(detections)
else:
    current_detections = self.tracker.predict_tracks()
```

#### [backend/processors/webcam_processor.py](backend/processors/webcam_processor.py)
Live webcam pipeline.

What it does:
- starts a webcam session in the database,
- processes every second frame for better responsiveness,
- uses lightweight preprocessing and low-latency detection,
- recognizes faces only periodically,
- streams back detection coordinates instead of full annotated frames,
- stores face gallery snapshots,
- finalizes the session with demographics post-processing.

Why it matters:
- this is the smoothest real-time mode,
- the browser keeps the raw webcam feed and only draws overlays,
- that reduces latency and bandwidth use.

Key design choice:
- the backend does not send a fully annotated video stream for webcam mode;
- instead, it sends coordinates and stats so the browser can overlay boxes locally.

#### [backend/evaluation/__init__.py](backend/evaluation/__init__.py)
Package initializer that exposes the evaluation classes.

#### [backend/evaluation/video_processor.py](backend/evaluation/video_processor.py)
Evaluation video processor.

What it does:
- opens a test video,
- runs detection and tracking,
- extracts identity predictions with timestamps,
- optionally writes an annotated output video,
- produces a list of prediction records for later scoring.

Why it exists:
- it is separate from the main video pipeline because evaluation wants repeatable predictions and scoring-friendly output,
- it intentionally optimizes for analysis and metrics, not for fancy live UI effects.

#### [backend/evaluation/evaluator.py](backend/evaluation/evaluator.py)
Evaluation scoring and report generation.

What it does:
- loads ground-truth Excel data,
- parses person names and timestamps,
- matches predictions to ground truth using a tolerance window,
- generates confusion matrices,
- computes accuracy, precision, recall, F1, and detection rate,
- exports JSON, CSV, Excel, and PDF reports.

Why it matters:
- it turns the project from a demo into something measurable,
- it is the reason the app has a full evaluation mode in the frontend.

Important reporting outputs:
- overall metrics,
- per-person metrics,
- timestamp log,
- confusion matrix image,
- raw predictions,
- ground truth export.

#### [backend/utils/__init__.py](backend/utils/__init__.py)
Package initializer for utility helpers.

#### [backend/utils/preprocessing.py](backend/utils/preprocessing.py)
Image preprocessing and overlay utilities.

What it does:
- brightness enhancement with CLAHE,
- adaptive resizing,
- denoising,
- sharpening,
- frame quality scoring,
- drawing detection boxes and stats overlays,
- occlusion-aware face analysis helper.

Why it matters:
- it improves detection quality on dark, blurry, or noisy images,
- it makes the drawn overlays resolution-aware,
- it centralizes visual annotation logic.

Representative code path:

```python
def preprocess_frame(frame, enhance=True, resize_max=1280):
    quality_metrics = assess_frame_quality(frame)
    frame = enhance_brightness(frame)
    if quality_metrics['noise_level'] > 30:
        frame = denoise_image(frame)
    if quality_metrics['sharpness'] < 100:
        frame = sharpen_image(frame)
    frame, scale = adaptive_resize(frame, max_size=resize_max)
    return frame, scale
```

#### [backend/utils/pdf_export.py](backend/utils/pdf_export.py)
PDF report generator used by export endpoints. It packages gallery and summary data into a downloadable PDF report.

---

### frontend/

#### [frontend/Dockerfile](frontend/Dockerfile)
Container build for the Vite frontend.

#### [frontend/index.html](frontend/index.html)
The Vite HTML shell that mounts the React app.

#### [frontend/package.json](frontend/package.json)
Frontend dependency and script manifest.

Important packages:
- React + React DOM,
- Recharts,
- Lucide React,
- Framer Motion,
- TypeScript,
- Vite,
- Tailwind CSS,
- PostCSS,
- Autoprefixer.

#### [frontend/tailwind.config.js](frontend/tailwind.config.js)
Tailwind configuration. It defines what files Tailwind scans and usually contains custom theme extensions.

#### [frontend/postcss.config.js](frontend/postcss.config.js)
PostCSS configuration needed for Tailwind and CSS processing.

#### [frontend/tsconfig.json](frontend/tsconfig.json)
TypeScript configuration for the app source code.

#### [frontend/tsconfig.node.json](frontend/tsconfig.node.json)
TypeScript config for Node-side Vite tooling files.

#### [frontend/vite.config.ts](frontend/vite.config.ts)
Vite bundler configuration.

#### [frontend/public/](frontend/public)
Static public assets served as-is by the frontend build.

#### [frontend/src/main.tsx](frontend/src/main.tsx)
Frontend bootstrap file. It mounts the React app into the DOM.

#### [frontend/src/index.css](frontend/src/index.css)
Global CSS entry. It imports Tailwind layers and any shared global styling.

#### [frontend/src/App.tsx](frontend/src/App.tsx)
Main React app shell.

What it does:
- controls the active mode,
- shows the top header and tech badges,
- renders the selected feature module,
- maintains overall stats state,
- connects the major views into one dashboard.

Why it matters:
- this file is the UX router of the app,
- it decides whether the user sees webcam, video, photo, registry, or evaluation.

Representative code path:

```tsx
const modes = [
  { id: 'webcam', name: 'Live Webcam', icon: Camera },
  { id: 'video', name: 'Video Upload', icon: Video },
  { id: 'photo', name: 'Photo Upload', icon: ImageIcon },
  { id: 'registry', name: 'Face Registry', icon: Users },
  { id: 'evaluation', name: 'Evaluation', icon: BarChart3 },
];
```

#### [frontend/src/services/api.ts](frontend/src/services/api.ts)
REST API client.

What it does:
- sends image uploads,
- starts video processing,
- registers faces,
- fetches known faces,
- deletes registered faces,
- retrieves session history and stats,
- requests PDF exports.

Why it matters:
- it is the typed bridge between React and FastAPI.

#### [frontend/src/services/websocket.ts](frontend/src/services/websocket.ts)
WebSocket client wrapper.

What it does:
- opens WebSocket connections,
- reconnects on failure,
- dispatches JSON messages to handlers,
- provides specialized wrappers for video and webcam workflows.

Why it matters:
- this is the real-time transport layer for streamed processing results.

#### [frontend/src/utils/timestamp.ts](frontend/src/utils/timestamp.ts)
Timestamp helpers.

What it does:
- formats timestamps as MM:SS.mmm,
- formats timestamps with frame numbers,
- parses timestamp strings,
- formats durations,
- infers precision level.

Why it matters:
- millisecond precision is one of the project’s main differentiators,
- this file explains how the UI shows that precision.

#### [frontend/src/components/WebcamView.tsx](frontend/src/components/WebcamView.tsx)
Live webcam UI.

What it does:
- requests camera access from the browser,
- starts a webcam session over WebSocket,
- captures frames periodically,
- sends compressed JPEG frames to the backend,
- draws detection overlays on a canvas,
- shows live stats and the face gallery,
- supports PDF export after the session.

Important implementation detail:
- the raw video is displayed directly from the browser camera stream,
- overlay boxes are drawn in the browser from backend detection coordinates.

#### [frontend/src/components/VideoPlayer.tsx](frontend/src/components/VideoPlayer.tsx)
Video upload and playback UI.

What it does:
- validates the selected video file,
- uploads it to the backend,
- opens a WebSocket to receive progress and frame updates,
- shows the current annotated frame,
- displays progress, ETA, and final summary,
- exposes export controls,
- transforms backend face gallery data into analytics-friendly structures.

Why it matters:
- this is the best place to understand how streaming backend work becomes a user-facing dashboard.

#### [frontend/src/components/PhotoUpload.tsx](frontend/src/components/PhotoUpload.tsx)
Single-image UI.

What it does:
- validates image files,
- shows preview,
- sends the image to the backend,
- renders original and processed versions side by side,
- exposes JSON, CSV, and PDF export actions,
- shows the detected face gallery.

#### [frontend/src/components/FaceRegistry.tsx](frontend/src/components/FaceRegistry.tsx)
Face registration UI.

What it does:
- lists existing registered faces,
- supports adding a face in three modes: single, multi-file, or folder upload,
- deletes faces,
- shows progress and success/error messaging.

Why it matters:
- this component reveals the project’s emphasis on better recognition through multiple reference images.

#### [frontend/src/components/StatsPanel.tsx](frontend/src/components/StatsPanel.tsx)
Dashboard stats card area.

What it does:
- shows the current face count, FPS, processing time, and recognition stats,
- likely uses charts and trend indicators,
- receives live updates from the feature mode components.

#### [frontend/src/components/AdvancedAnalytics.tsx](frontend/src/components/AdvancedAnalytics.tsx)
Advanced analytics view.

What it does:
- renders richer charts and summary insights,
- likely shows confidence distributions, totals, and timeline data.

#### [frontend/src/components/JourneyTimeline.tsx](frontend/src/components/JourneyTimeline.tsx)
Timeline visualization.

What it does:
- shows when faces appeared and how long they stayed,
- uses timestamps from gallery/session data.

#### [frontend/src/components/InteractionDetection.tsx](frontend/src/components/InteractionDetection.tsx)
Interaction analytics panel.

What it does:
- visualizes face-to-face proximity or interaction grouping,
- presents pairwise interaction metrics.

#### [frontend/src/components/AttentionHeatmap.tsx](frontend/src/components/AttentionHeatmap.tsx)
Heatmap visualization.

What it does:
- presents attention or location-density information,
- is part of the analytics-heavy feature set.

#### [frontend/src/components/Evaluation.tsx](frontend/src/components/Evaluation.tsx)
Evaluation UI.

What it does:
- uploads video and ground-truth Excel data,
- submits an evaluation job,
- shows metrics, confusion matrix, and per-person tables,
- downloads report artifacts.

Why it matters:
- it shows the project is designed for measurable performance, not only visuals.

---

## 5. Supporting Data, Runtime, and Generated Files

These files and directories are part of how the app runs, but they are not all source code.

### backend runtime data

- `backend/face_database.db`
  - SQLite database storing registered faces, embeddings, sessions, and detection history.

- `backend/uploads/`
  - temporary uploads for images, videos, evaluation assets, and exported artifacts.

- `backend/known_faces/`
  - stored face image files used during registration.

- `backend/storage/`
  - persistent storage area for face-related assets.

- `backend/yolov8n.pt`
  - model file used by the detector when a face-specific YOLO model is not available.

- `backend/Arani_excel.xls`
  - sample evaluation input file.

- `backend/Face_Authenticate hackathon input video.mp4`
  - sample video for testing or evaluation.

### frontend runtime data

- `frontend/node_modules/`
  - installed frontend dependencies.

### virtual environment

- `.venv/`
  - local Python environment, not part of the app logic.

---

## 6. The Actual Runtime Flow

### A. Photo flow

1. User uploads an image in [frontend/src/components/PhotoUpload.tsx](frontend/src/components/PhotoUpload.tsx#L1).
2. The frontend sends the file using [frontend/src/services/api.ts](frontend/src/services/api.ts#L1).
3. FastAPI receives it in [backend/main.py](backend/main.py#L123).
4. The backend writes the file to disk, then calls [backend/processors/image_processor.py](backend/processors/image_processor.py#L35).
5. The image is preprocessed in [backend/utils/preprocessing.py](backend/utils/preprocessing.py#L125).
6. The detector runs in [backend/models/detector.py](backend/models/detector.py#L10).
7. Each crop is recognized in [backend/models/recognizer.py](backend/models/recognizer.py#L100).
8. The result is annotated, encoded as base64, and returned.
9. The frontend displays the original, processed image, and gallery.

### B. Video flow

1. User uploads video in [frontend/src/components/VideoPlayer.tsx](frontend/src/components/VideoPlayer.tsx#L1).
2. The file is posted to `/api/process-video` via [frontend/src/services/api.ts](frontend/src/services/api.ts#L1).
3. The backend creates a session and returns a `session_id` and video path.
4. The frontend opens a WebSocket using [frontend/src/services/websocket.ts](frontend/src/services/websocket.ts#L5).
5. The backend stream processor in [backend/processors/video_processor.py](backend/processors/video_processor.py#L77) reads frames with OpenCV.
6. It preprocesses, detects, tracks, and periodically recognizes faces.
7. It streams annotated frames, progress, and stats back to the browser.
8. After playback ends, it runs post-processing for demographics and builds the final gallery.
9. The frontend shows final analytics and enables export.

### C. Webcam flow

1. User clicks Start Webcam in [frontend/src/components/WebcamView.tsx](frontend/src/components/WebcamView.tsx#L1).
2. Browser `getUserMedia` opens the camera.
3. Frames are captured and sent over WebSocket.
4. Backend processes every second frame in [backend/processors/webcam_processor.py](backend/processors/webcam_processor.py#L56).
5. The browser draws overlays from returned detections.
6. At session end, the backend finalizes the gallery and session stats.

### D. Face registration flow

1. User adds a face in [frontend/src/components/FaceRegistry.tsx](frontend/src/components/FaceRegistry.tsx#L1).
2. The backend stores the image in `known_faces/`.
3. [backend/processors/image_processor.py](backend/processors/image_processor.py#L192) extracts an embedding.
4. The embedding is stored in `known_faces` and `face_embeddings_multi` via [backend/database.py](backend/database.py#L19).
5. Recognition can now match future detections to that identity.

### E. Evaluation flow

1. User uploads a test video and ground-truth Excel file in [frontend/src/components/Evaluation.tsx](frontend/src/components/Evaluation.tsx#L1).
2. The backend evaluation route in [backend/main.py](backend/main.py#L537) saves the files.
3. [backend/evaluation/video_processor.py](backend/evaluation/video_processor.py#L18) extracts predictions.
4. [backend/evaluation/evaluator.py](backend/evaluation/evaluator.py#L756) compares predictions to ground truth.
5. Reports are generated and downloadable.

---

## 7. Important Code Snippets To Remember

### Detection and recognition split

```python
processed_frame, scale = preprocess_frame(frame, enhance=True, resize_max=640)
detections = self.detector.detect(processed_frame, use_ensemble=use_ensemble)
current_detections = self.tracker.update(detections)
```

This is the backbone of the runtime pipeline.

### Recognition with a threshold and confidence gap

```python
if best_sim < self.threshold:
    return None, best_sim

if best_sim - second_sim < confidence_gap:
    return None, best_sim
```

This is why the system avoids overconfident false matches.

### Multi-embedding registration idea

```python
avg_embedding = np.mean(embeddings, axis=0).astype(np.float32)
await db.add_known_face(name, avg_embedding, image_paths[0])

await db.delete_face_embeddings_multi(name)
for emb in embeddings:
    await db.add_face_embedding_multi(name, norm_emb)
```

This is the project’s strongest accuracy-improvement idea for identity registration.

### Gallery deduplication logic

```python
if (iou > 0.7) or (time_diff < 5 and size_ratio > 0.85 and iou > 0.3):
    is_duplicate = True
```

This is how the gallery stays clean instead of showing repeated snapshots.

---

## 8. What Is Most Important To Say In An Interview

If you need a concise technical answer, the strongest points are:

1. The project is a real-time face detection and recognition platform built with React, FastAPI, OpenCV, YOLOv8, and InsightFace.
2. Detection, recognition, and tracking are separated into different backend modules for maintainability and performance.
3. Webcam mode is optimized for low latency, while video mode is optimized for continuous streaming and post-processing.
4. Recognition uses multiple embeddings per person, which improves accuracy versus a single face template.
5. The tracker keeps identity stable over time and deduplicates gallery images.
6. The system includes a full evaluation pipeline with ground-truth Excel comparison and generated reports.
7. Docker and GPU fallback make the project portable and deployable.

---

## 9. Suggested Files To Study First

If you want the highest return on study time, read these first:

1. [backend/main.py](backend/main.py)
2. [backend/processors/video_processor.py](backend/processors/video_processor.py)
3. [backend/processors/webcam_processor.py](backend/processors/webcam_processor.py)
4. [backend/processors/image_processor.py](backend/processors/image_processor.py)
5. [backend/models/recognizer.py](backend/models/recognizer.py)
6. [backend/models/tracker.py](backend/models/tracker.py)
7. [frontend/src/components/VideoPlayer.tsx](frontend/src/components/VideoPlayer.tsx)
8. [frontend/src/components/WebcamView.tsx](frontend/src/components/WebcamView.tsx)
9. [frontend/src/components/FaceRegistry.tsx](frontend/src/components/FaceRegistry.tsx)
10. [backend/evaluation/evaluator.py](backend/evaluation/evaluator.py)

---

## 10. Closing Summary

Arani is not just a UI demo around an AI model. It is a full system with:
- real-time capture,
- model inference,
- tracking,
- gallery management,
- analytics,
- export/report generation,
- evaluation against ground truth,
- deployment support,
- and local persistence.

That combination is what makes it interview-worthy: it shows end-to-end engineering, not just model usage.