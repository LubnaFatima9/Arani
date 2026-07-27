from fastapi import FastAPI, File, UploadFile, WebSocket, WebSocketDisconnect, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List, Optional
import uvicorn
import cv2
import numpy as np
import os
import uuid
import json
import base64
from datetime import datetime
import asyncio
from websockets.exceptions import ConnectionClosed, ConnectionClosedError, ConnectionClosedOK
import logging

# Suppress websockets keepalive errors (not critical - just client disconnections)
logging.getLogger("websockets.legacy.protocol").setLevel(logging.CRITICAL)
logging.getLogger("websockets").setLevel(logging.WARNING)

from config import settings
from database import db
from processors.image_processor import ImageProcessor
from processors.video_processor import VideoProcessor
from processors.webcam_processor import WebcamProcessor
from evaluation import FaceRecognitionEvaluator, EvaluationVideoProcessor
from utils.pdf_export import create_pdf_report

# Initialize FastAPI app
app = FastAPI(
    title="Arani Face Detection API",
    description="AI-powered face detection and recognition system",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins + ["*"],  # Allow all origins for development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve upload directories
app.mount("/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")
app.mount("/known_faces", StaticFiles(directory=settings.known_faces_dir), name="known_faces")

# Initialize processors
image_processor = ImageProcessor()
video_processor = VideoProcessor()
webcam_processor = WebcamProcessor()

# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []
    
    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
    
    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
    
    async def send_json(self, websocket: WebSocket, data: dict):
        await websocket.send_json(data)
    
    async def broadcast(self, data: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(data)
            except:
                pass

manager = ConnectionManager()

# Pydantic models
class RegisterFaceRequest(BaseModel):
    name: str

class DetectionResponse(BaseModel):
    face_count: int
    recognized_faces: List[str]
    unique_faces: int
    processing_time: float

# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize database and models"""
    print("🚀 Starting Arani Face Detection System...")
    print(f"🖥️  Device: {settings.device_name}")
    print(f"📁 Upload dir: {settings.upload_dir}")
    
    # Initialize database
    await db.initialize()
    print("✅ Database initialized")
    
    print("✅ All systems ready!")

# Health check
@app.get("/")
async def root():
    return {
        "status": "running",
        "version": "1.0.0",
        "device": settings.device_name
    }

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "device": settings.device,
        "device_name": settings.device_name
    }

# Image processing endpoint
@app.post("/api/process-image")
async def process_image(file: UploadFile = File(...)):
    """Process a single image for face detection"""
    try:
        # Save uploaded file
        file_ext = os.path.splitext(file.filename)[1]
        file_path = os.path.join(settings.upload_dir, f"{uuid.uuid4()}{file_ext}")
        
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        # Process image
        session_id = str(uuid.uuid4())
        result = await image_processor.process_image(file_path, session_id)
        
        if 'error' in result:
            raise HTTPException(status_code=400, detail=result['error'])
        
        # Encode annotated image to base64
        _, buffer = cv2.imencode('.jpg', result['annotated_image'])
        img_base64 = base64.b64encode(buffer).decode('utf-8')
        
        # Clean up
        os.remove(file_path)
        
        return {
            'face_count': result['face_count'],
            'detections': result['detections'],
            'recognized_faces': result['recognized_faces'],
            'processing_time': result['processing_time'],
            'image': f"data:image/jpeg;base64,{img_base64}",
            'face_gallery': result.get('face_gallery', [])
        }
    
    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        print(f"❌ Error processing image: {e}")
        print(error_details)
        raise HTTPException(status_code=500, detail=str(e))

# Video processing endpoint
@app.post("/api/process-video")
async def process_video(file: UploadFile = File(...)):
    """Process a video file"""
    try:
        # Save uploaded file
        file_ext = os.path.splitext(file.filename)[1]
        file_path = os.path.join(settings.upload_dir, f"{uuid.uuid4()}{file_ext}")
        
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        # Start processing
        session_id = str(uuid.uuid4())
        
        return {
            'session_id': session_id,
            'video_path': file_path,
            'status': 'processing_started'
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Video processing WebSocket
@app.websocket("/ws/process-video/{session_id}")
async def process_video_ws(websocket: WebSocket, session_id: str):
    """Stream video processing results via WebSocket"""
    await manager.connect(websocket)
    
    try:
        # Receive video path
        data = await websocket.receive_json()
        video_path = data.get('video_path')
        
        if not video_path or not os.path.exists(video_path):
            await websocket.send_json({'error': 'Video not found'})
            return
        
        # Process video and stream results
        async for result in video_processor.process_video(video_path, session_id):
            # Encode frame if present - balanced quality
            if 'annotated_frame' in result:
                frame = result['annotated_frame']
                
                # Resize moderately for streaming (max 800px width for better quality)
                h, w = frame.shape[:2]
                if w > 800:
                    scale = 800 / w
                    frame = cv2.resize(frame, (800, int(h * scale)))
                
                # Better JPEG quality for clearer video (75 is good balance)
                _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 75])
                img_base64 = base64.b64encode(buffer).decode('utf-8')
                result['frame'] = f"data:image/jpeg;base64,{img_base64}"
                del result['annotated_frame']
            
            try:
                await websocket.send_json(result)
            except (ConnectionClosed, ConnectionClosedError, ConnectionClosedOK, WebSocketDisconnect):
                print("Client disconnected during video processing")
                break
        
        # Clean up
        video_processor.reset()
        if os.path.exists(video_path):
            os.remove(video_path)
    
    except (WebSocketDisconnect, ConnectionClosed, ConnectionClosedError, ConnectionClosedOK):
        print("WebSocket connection closed")
        manager.disconnect(websocket)
    except Exception as e:
        import traceback
        full_tb = traceback.format_exc()
        print(f"Video processing error: {e}")
        print(f"Full traceback:\n{full_tb}")
        try:
            await websocket.send_json({'error': str(e), 'traceback': full_tb})
        except:
            pass  # Connection already closed
    finally:
        manager.disconnect(websocket)

# Webcam processing WebSocket
@app.websocket("/ws/webcam/{session_id}")
async def webcam_ws(websocket: WebSocket, session_id: str):
    """Real-time webcam processing via WebSocket"""
    await manager.connect(websocket)
    
    try:
        # Start session
        await webcam_processor.start_session(session_id)
        
        while webcam_processor.is_running:
            try:
                # Receive frame from client
                data = await asyncio.wait_for(websocket.receive_json(), timeout=10.0)
                
                if data.get('action') == 'stop':
                    break
                
                # Decode frame
                frame_data = data.get('frame', '')
                if not frame_data:
                    continue
                
                # Remove data:image/jpeg;base64, prefix
                if ',' in frame_data:
                    frame_data = frame_data.split(',')[1]
                
                # Decode base64 to image
                frame_bytes = base64.b64decode(frame_data)
                nparr = np.frombuffer(frame_bytes, np.uint8)
                frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                
                if frame is None:
                    continue
                
                # Process frame
                result = await webcam_processor.process_frame(frame)
                
                # Skip if processor says to skip this frame
                if result.get('skip'):
                    continue
                
                # Send result directly (no frame encoding needed - frontend displays raw feed)
                try:
                    await websocket.send_json(result)
                except (ConnectionClosed, ConnectionClosedError, ConnectionClosedOK, WebSocketDisconnect):
                    # Connection lost, stop processing gracefully
                    print("Webcam connection closed by client")
                    break
            
            except asyncio.TimeoutError:
                # Send keepalive
                try:
                    await websocket.send_json({'keepalive': True})
                except (ConnectionClosed, ConnectionClosedError, ConnectionClosedOK):
                    print("Keepalive failed - client disconnected")
                    break  # Connection lost, exit loop
            except (ConnectionClosed, ConnectionClosedError, ConnectionClosedOK, WebSocketDisconnect):
                print("WebSocket connection closed")
                break
            except Exception as e:
                print(f"Frame processing error: {e}")
                continue
        
        # Finalize session and send final face gallery
        final_data = await webcam_processor.finalize_session()
        try:
            await websocket.send_json({
                'done': True,
                'session_complete': True,
                **final_data
            })
        except (ConnectionClosed, ConnectionClosedError, ConnectionClosedOK, WebSocketDisconnect):
            print("Connection closed before sending final data")
        
        webcam_processor.stop_session()
    
    except (WebSocketDisconnect, ConnectionClosed, ConnectionClosedError, ConnectionClosedOK):
        print("WebSocket connection closed")
        webcam_processor.stop_session()
        manager.disconnect(websocket)
    except Exception as e:
        print(f"Unexpected webcam error: {e}")
        webcam_processor.stop_session()
    finally:
        manager.disconnect(websocket)

# Face registration
@app.post("/api/register-face")
async def register_face(name: str = Form(...), file: UploadFile = File(...)):
    """Register a new face"""
    try:
        # Save uploaded file
        file_ext = os.path.splitext(file.filename)[1]
        file_path = os.path.join(settings.known_faces_dir, f"{name}_{uuid.uuid4()}{file_ext}")
        
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        # Register face
        success = await image_processor.register_face(file_path, name)
        
        if not success:
            os.remove(file_path)
            raise HTTPException(status_code=400, detail="No face detected in image")
        
        return {
            'success': True,
            'name': name,
            'image_path': file_path
        }
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error registering face: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/register-face-bulk")
async def register_face_bulk(name: str = Form(...), files: List[UploadFile] = File(...)):
    """
    Register a face from multiple images.
    Embeddings from all images are averaged → better accuracy across angles/lighting.
    Re-registering the same name replaces the old embedding with the new average.
    """
    try:
        if not files or len(files) == 0:
            raise HTTPException(status_code=400, detail="No files uploaded")

        # Save all uploaded files
        saved_paths = []
        for file in files:
            ext = os.path.splitext(file.filename)[1] or '.jpg'
            path = os.path.join(settings.known_faces_dir, f"{name}_{uuid.uuid4()}{ext}")
            with open(path, "wb") as f:
                f.write(await file.read())
            saved_paths.append(path)

        # Register with averaged embedding
        result = await image_processor.register_face_multi(saved_paths, name)

        # Remove files that failed (no face detected)
        if not result['success']:
            for p in saved_paths:
                try:
                    os.remove(p)
                except Exception:
                    pass
            raise HTTPException(status_code=400, detail=result.get('error', 'No face detected in any image'))

        return {
            'success': True,
            'name': name,
            'images_accepted': result['accepted'],
            'images_failed': result['failed'],
            'message': f"Registered {name} using {result['accepted']} image(s). "
                       f"Embedding averaged across all photos for better accuracy."
        }

    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Bulk register error: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

# Get known faces
@app.get("/api/known-faces")
async def get_known_faces():
    """Get list of all registered faces"""
    faces = await db.get_known_faces()
    return {'faces': faces}

# Delete known face
@app.delete("/api/known-faces/{face_id}")
async def delete_known_face(face_id: int):
    """Delete a registered face"""
    await db.delete_known_face(face_id)
    return {'success': True}

# Get session history
@app.get("/api/session/{session_id}/history")
async def get_session_history(session_id: str):
    """Get detection history for a session"""
    history = await db.get_session_history(session_id)
    return {'history': history}

# Get session stats
@app.get("/api/session/{session_id}/stats")
async def get_session_stats(session_id: str):
    """Get session statistics"""
    stats = await db.get_session_stats(session_id)
    if not stats:
        raise HTTPException(status_code=404, detail="Session not found")
    return stats

# Export session as PDF
@app.get("/api/session/{session_id}/export/pdf")
async def export_session_pdf(session_id: str):
    """
    Export session data as PDF report
    Returns PDF file with face gallery and statistics
    """
    # Get session data
    session = await db.get_session_stats(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Get face gallery from database (stored as JSON in detections)
    # For now, we'll need to reconstruct from the tracker's face_gallery
    # In production, you'd store this in the database
    
    # Mock face gallery for testing - in production get from session storage
    face_gallery = []
    summary = {
        'unique_faces': session.get('unique_faces', 0),
        'total_frames': session.get('frame_count', 0),
    }
    
    # Generate PDF
    try:
        pdf_bytes = create_pdf_report(
            session_data={
                'id': session_id,
                'type': session.get('session_type', 'unknown'),
                'created_at': session.get('created_at', datetime.now().isoformat())
            },
            face_gallery=face_gallery,
            summary=summary
        )
        
        # Return PDF file
        from io import BytesIO
        return StreamingResponse(
            BytesIO(pdf_bytes),
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename=arani_report_{session_id[:8]}.pdf"
            }
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate PDF: {str(e)}")

# Export face gallery as PDF (from post-processed data)
@app.post("/api/export/pdf")
async def export_face_gallery_pdf(data: dict):
    """
    Export face gallery as PDF report
    Accepts face_gallery and summary from frontend
    """
    face_gallery = data.get('face_gallery', [])
    summary = data.get('summary', {})
    session_id = data.get('session_id', str(uuid.uuid4()))
    
    if not face_gallery:
        raise HTTPException(status_code=400, detail="No faces to export")
    
    try:
        pdf_bytes = create_pdf_report(
            session_data={
                'id': session_id,
                'type': summary.get('session_type', 'video'),
                'created_at': datetime.now().isoformat()
            },
            face_gallery=face_gallery,
            summary=summary
        )
        
        # Return PDF file
        from io import BytesIO
        return StreamingResponse(
            BytesIO(pdf_bytes),
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename=arani_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
            }
        )
    except Exception as e:
        print(f"PDF generation error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to generate PDF: {str(e)}")


# ===== EVALUATION ENDPOINTS =====
@app.post("/api/evaluate")
async def evaluate_video(
    video: UploadFile = File(...),
    ground_truth: UploadFile = File(...),
    tolerance_seconds: float = Form(2.0)
):
    """
    Run complete evaluation pipeline on a video
    
    Args:
        video: Video file to evaluate
        ground_truth: Excel file with ground truth (Person, Timestamp columns)
        tolerance_seconds: Timestamp matching tolerance (default: 2.0 seconds)
    
    Returns:
        JSON with evaluation metrics and paths to generated reports
    """
    try:
        print(f"\n{'='*70}")
        print(f"🎯 STARTING EVALUATION")
        print(f"{'='*70}\n")
        
        # Create evaluation output directory
        eval_id = str(uuid.uuid4())[:8]
        eval_dir = os.path.join(settings.upload_dir, f"evaluation_{eval_id}")
        os.makedirs(eval_dir, exist_ok=True)
        
        # Save uploaded files
        video_path = os.path.join(eval_dir, f"eval_video_{video.filename}")
        gt_path = os.path.join(eval_dir, f"ground_truth_{ground_truth.filename}")
        
        print(f"💾 Saving uploaded files...")
        with open(video_path, "wb") as f:
            content = await video.read()
            f.write(content)
        
        with open(gt_path, "wb") as f:
            content = await ground_truth.read()
            f.write(content)
        
        print(f"✅ Files saved:")
        print(f"   📹 Video: {video_path}")
        print(f"   📊 Ground truth: {gt_path}\n")
        
        # Initialize evaluation video processor
        from models.tracker import FaceTracker
        
        detector = image_processor.detector
        recognizer = image_processor.recognizer
        
        # CRITICAL: Load all per-image embeddings from DB into recognizer.
        # Using nearest-neighbour across individual embeddings (not a single average)
        # is significantly more accurate, especially with blurry / low-quality video.
        known_embeddings = await db.get_face_embeddings_multi()
        recognizer.load_known_faces(known_embeddings)
        total_embs = sum(len(v) for v in known_embeddings.values())
        print(f"📚 Loaded {len(known_embeddings)} people, {total_embs} total embeddings into recognizer")

        if len(known_embeddings) == 0:
            raise HTTPException(status_code=400, detail="No registered faces found. Please register faces first.")
        
        tracker = FaceTracker()
        eval_video_processor = EvaluationVideoProcessor(detector, recognizer, tracker)
        
        # Process video and extract predictions
        print(f"🎬 Processing evaluation video...")
        # Skip annotated video generation — it writes every frame to disk and is very slow on CPU
        # The original video is still accessible for download
        predictions = eval_video_processor.process_video(video_path, None)
        
        print(f"\n✅ Video processed: {len(predictions)} predictions extracted\n")
        
        # Initialize evaluator
        print(f"📊 Initializing evaluator...")
        evaluator = FaceRecognitionEvaluator(gt_path, num_people=74)
        
        # Run full evaluation
        results_dir = os.path.join(eval_dir, "results")
        metrics = evaluator.run_full_evaluation(predictions, results_dir, tolerance_seconds)
        
        # Return results
        return {
            'success': True,
            'evaluation_id': eval_id,
            'metrics': metrics,
            'reports': {
                'pdf': f'/uploads/evaluation_{eval_id}/results/evaluation_report.pdf',
                'excel': f'/uploads/evaluation_{eval_id}/results/evaluation_report.xlsx',
                'json': f'/uploads/evaluation_{eval_id}/results/evaluation_report.json',
                'confusion_matrix_image': f'/uploads/evaluation_{eval_id}/results/confusion_matrix.png',
                'annotated_video': f'/uploads/evaluation_{eval_id}/eval_video_{video.filename}'
            },
            'predictions_count': len(predictions),
            'ground_truth_count': len(evaluator.ground_truth_df)
        }
    
    except Exception as e:
        print(f"❌ Evaluation error: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/evaluate/{eval_id}/download/{report_type}")
async def download_evaluation_report(eval_id: str, report_type: str):
    """
    Download evaluation report
    
    Args:
        eval_id: Evaluation ID
        report_type: Type of report (pdf, excel, json, csv)
    """
    eval_dir = os.path.join(settings.upload_dir, f"evaluation_{eval_id}", "results")
    
    file_paths = {
        'pdf': os.path.join(eval_dir, 'evaluation_report.pdf'),
        'excel': os.path.join(eval_dir, 'evaluation_report.xlsx'),
        'json': os.path.join(eval_dir, 'evaluation_report.json'),
        'confusion_matrix': os.path.join(eval_dir, 'confusion_matrix.png'),
    }

    media_types = {
        'pdf': 'application/pdf',
        'excel': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        'json': 'application/json',
        'confusion_matrix': 'image/png',
    }

    filenames = {
        'pdf': 'evaluation_report.pdf',
        'excel': 'evaluation_report.xlsx',
        'json': 'evaluation_report.json',
        'confusion_matrix': 'confusion_matrix.png',
    }
    
    if report_type not in file_paths:
        raise HTTPException(status_code=400, detail=f"Invalid report type: {report_type}")
    
    file_path = file_paths[report_type]
    
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail=f"Report not found: {report_type}")
    
    return FileResponse(
        file_path,
        media_type=media_types[report_type],
        filename=filenames[report_type]
    )


if __name__ == "__main__":
    print(f"""
    ╔══════════════════════════════════════════╗
    ║   🎯 Arani Face Detection System        ║
    ║   Running on: {settings.device_name:20s}   ║
    ║   Port: {settings.backend_port}                          ║
    ╚══════════════════════════════════════════╝
    """)
    
    uvicorn.run(
        "main:app",
        host=settings.backend_host,
        port=settings.backend_port,
        reload=False,
        log_level="info"
    )
