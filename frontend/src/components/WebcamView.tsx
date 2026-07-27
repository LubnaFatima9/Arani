import React, { useRef, useState, useEffect } from 'react';
import { Camera, StopCircle, Play, AlertCircle, Users, Star, Download, BarChart3 } from 'lucide-react';
import { WebcamWebSocket } from '../services/websocket';
import { api } from '../services/api';
import JourneyTimeline from './JourneyTimeline';
import AttentionHeatmap from './AttentionHeatmap';

interface WebcamViewProps {
  onStatsUpdate: (stats: any) => void;
}

const WebcamView: React.FC<WebcamViewProps> = ({ onStatsUpdate }) => {
  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const overlayCanvasRef = useRef<HTMLCanvasElement>(null);
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState<string>('');
  const [exportingPDF, setExportingPDF] = useState(false);
  const wsRef = useRef<WebcamWebSocket | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const animationFrameRef = useRef<number | null>(null);
  const drawAnimationRef = useRef<number | null>(null);
  const isProcessingRef = useRef<boolean>(false);
  const lastSendTimeRef = useRef<number>(0);
  const isStreamingRef = useRef<boolean>(false);
  const detectionsRef = useRef<any[]>([]);
  const statsRef = useRef<any>({});
  const [faceGallery, setFaceGallery] = useState<any[]>([]);
  const [finalGallery, setFinalGallery] = useState<any[]>([]); // Persistent gallery after stop
  const [sessionStats, setSessionStats] = useState<any>(null); // Final stats

  const startWebcam = async () => {
    try {
      setError('');
      console.log('🎥 Starting webcam...');
      
      // Get webcam stream with optimized resolution
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { 
          width: { ideal: 640 },
          height: { ideal: 480 },
          frameRate: { ideal: 30, max: 30 }
        },
        audio: false,
      });
      
      console.log('✅ Webcam stream obtained', stream);
      streamRef.current = stream;
      
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        
        // Wait for video to be ready
        videoRef.current.onloadedmetadata = () => {
          console.log('📹 Video metadata loaded');
          videoRef.current?.play().catch(err => {
            console.error('Play error:', err);
            setError('Failed to play video');
          });
        };
      }

      // Connect WebSocket
      const sessionId = `webcam_${Date.now()}`;
      wsRef.current = new WebcamWebSocket();
      
      await wsRef.current.startWebcam(sessionId);
      console.log('🔌 WebSocket connected');
      
      wsRef.current.onMessage((data) => {
        // Check if session complete (final data)
        if (data.done && data.session_complete) {
          // Store final gallery and stats
          if (data.face_gallery && Array.isArray(data.face_gallery)) {
            setFinalGallery(data.face_gallery);
          }
          setSessionStats({
            total_frames: data.total_frames || 0,
            unique_faces: data.unique_faces || 0
          });
          console.log('📸 Session complete, captured', data.face_gallery?.length || 0, 'unique faces');
          return;
        }
        
        // Update detections from backend (during streaming)
        if (data.detections) {
          detectionsRef.current = data.detections;
        }
        if (data.fps !== undefined) {
          statsRef.current = {
            face_count: data.face_count || 0,
            fps: data.fps,
            unique_faces: data.unique_faces || 0
          };
          onStatsUpdate(data);
        }
        // Update face gallery if present (during streaming)
        if (data.face_gallery && Array.isArray(data.face_gallery) && data.face_gallery.length > 0) {
          setFaceGallery(data.face_gallery);
        }
        // Mark as not processing to allow next frame
        isProcessingRef.current = false;
      });

      setIsStreaming(true);
      isStreamingRef.current = true;

      // Start sending frames periodically for detection (background)
      const captureLoop = () => {
        if (isStreamingRef.current) {
          captureAndSendFrame();
          animationFrameRef.current = requestAnimationFrame(captureLoop);
        }
      };
      captureLoop();

      // Start smooth drawing loop for overlay (60 FPS)
      const drawLoop = () => {
        if (isStreamingRef.current) {
          drawOverlay();
          drawAnimationRef.current = requestAnimationFrame(drawLoop);
        }
      };
      drawLoop();

    } catch (err: any) {
      setError(err.message || 'Failed to access webcam');
      console.error('Webcam error:', err);
      // Clean up on error
      stopWebcam();
    }
  };

  const captureAndSendFrame = () => {
    if (!videoRef.current || !canvasRef.current || !wsRef.current) return;

    // Skip if still processing previous frame (backpressure handling)
    if (isProcessingRef.current) return;

    // Send frames every ~500ms for detection (background, non-blocking)
    const now = performance.now();
    if (now - lastSendTimeRef.current < 500) return;
    lastSendTimeRef.current = now;

    const video = videoRef.current;
    const canvas = canvasRef.current;
    const ctx = canvas.getContext('2d');

    if (!ctx || video.readyState !== video.HAVE_ENOUGH_DATA) return;

    // Use smaller resolution for faster processing
    const targetWidth = 640;
    const targetHeight = 480;
    canvas.width = targetWidth;
    canvas.height = targetHeight;
    ctx.drawImage(video, 0, 0, targetWidth, targetHeight);

    // Convert to base64 with lower quality for speed
    canvas.toBlob((blob) => {
      if (blob) {
        const reader = new FileReader();
        reader.onloadend = () => {
          const frameData = reader.result as string;
          wsRef.current?.sendFrame(frameData);
          isProcessingRef.current = true; // Mark as processing
        };
        reader.readAsDataURL(blob);
      }
    }, 'image/jpeg', 0.5); // Low quality for speed
  };

  const drawOverlay = () => {
    if (!videoRef.current || !overlayCanvasRef.current) return;

    const video = videoRef.current;
    const canvas = overlayCanvasRef.current;
    const ctx = canvas.getContext('2d');

    if (!ctx) return;

    // Match canvas size to video display size
    const rect = video.getBoundingClientRect();
    if (canvas.width !== rect.width || canvas.height !== rect.height) {
      canvas.width = rect.width;
      canvas.height = rect.height;
    }

    // Clear canvas
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // Calculate scale from video native size to display size
    const scaleX = canvas.width / video.videoWidth;
    const scaleY = canvas.height / video.videoHeight;

    // Draw detections
    detectionsRef.current.forEach((detection: any) => {
      const [x1, y1, x2, y2] = detection.bbox;
      const scaledX = x1 * scaleX;
      const scaledY = y1 * scaleY;
      const scaledW = (x2 - x1) * scaleX;
      const scaledH = (y2 - y1) * scaleY;

      // Draw box
      ctx.strokeStyle = detection.name ? '#10b981' : '#3b82f6';
      ctx.lineWidth = 3;
      ctx.strokeRect(scaledX, scaledY, scaledW, scaledH);

      // Draw label background
      const label = detection.name || 'Unknown';
      const confidence = detection.recognition_confidence || detection.confidence;
      const text = confidence ? `${label} (${(confidence * 100).toFixed(0)}%)` : label;
      
      ctx.font = '14px system-ui, -apple-system, sans-serif';
      const textWidth = ctx.measureText(text).width;
      
      ctx.fillStyle = detection.name ? '#10b981' : '#3b82f6';
      ctx.fillRect(scaledX, scaledY - 25, textWidth + 12, 25);

      // Draw label text
      ctx.fillStyle = '#ffffff';
      ctx.fillText(text, scaledX + 6, scaledY - 8);
    });

    // Draw stats
    const stats = statsRef.current;
    if (stats.face_count !== undefined) {
      ctx.font = 'bold 16px system-ui, -apple-system, sans-serif';
      ctx.fillStyle = 'rgba(0, 0, 0, 0.6)';
      ctx.fillRect(10, 10, 200, 90);
      
      ctx.fillStyle = '#ffffff';
      ctx.fillText(`Faces: ${stats.face_count}`, 20, 35);
      ctx.fillText(`Unique: ${stats.unique_faces || 0}`, 20, 60);
      ctx.fillText(`FPS: ${(stats.fps || 0).toFixed(1)}`, 20, 85);
    }
  };

  const stopWebcam = () => {
    // Stop animation frames
    if (animationFrameRef.current) {
      cancelAnimationFrame(animationFrameRef.current);
      animationFrameRef.current = null;
    }
    if (drawAnimationRef.current) {
      cancelAnimationFrame(drawAnimationRef.current);
      drawAnimationRef.current = null;
    }

    // Update streaming state
    setIsStreaming(false);
    isStreamingRef.current = false;
    
    // Clear live detections but KEEP final gallery
    detectionsRef.current = [];
    // Don't clear finalGallery - it persists after stopping

    // Stop webcam stream
    if (streamRef.current) {
      streamRef.current.getTracks().forEach(track => track.stop());
      streamRef.current = null;
    }

    // Close WebSocket
    if (wsRef.current) {
      wsRef.current.stop();
      wsRef.current = null;
    }

    setIsStreaming(false);
  };

  const handleExportPDF = async () => {
    if (finalGallery.length === 0) {
      setError('No faces to export');
      return;
    }

    setExportingPDF(true);
    try {
      const pdfBlob = await api.exportPDF(finalGallery, { session_type: 'webcam' });
      
      // Download PDF
      const url = window.URL.createObjectURL(pdfBlob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `arani_webcam_report_${new Date().toISOString().slice(0, 10)}.pdf`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      window.URL.revokeObjectURL(url);
    } catch (err: any) {
      setError(err.message || 'Failed to export PDF');
    } finally {
      setExportingPDF(false);
    }
  };

  useEffect(() => {
    return () => {
      stopWebcam();
    };
  }, []);

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-xl font-bold text-white flex items-center space-x-2">
          <Camera className="w-6 h-6" />
          <span>Live Webcam Detection</span>
        </h2>
        
        {!isStreaming ? (
          <button
            onClick={startWebcam}
            className="px-6 py-2 bg-gradient-to-r from-green-500 to-emerald-500 hover:from-green-600 hover:to-emerald-600 rounded-lg font-semibold flex items-center space-x-2 transition-all duration-300 transform hover:scale-105 shadow-lg"
          >
            <Play className="w-4 h-4" />
            <span>Start Webcam</span>
          </button>
        ) : (
          <button
            onClick={stopWebcam}
            className="px-6 py-2 bg-gradient-to-r from-red-500 to-pink-500 hover:from-red-600 hover:to-pink-600 rounded-lg font-semibold flex items-center space-x-2 transition-all duration-300 transform hover:scale-105 shadow-lg"
          >
            <StopCircle className="w-4 h-4" />
            <span>Stop Webcam</span>
          </button>
        )}
      </div>

      {/* Video Display */}
      <div className="relative bg-black rounded-xl overflow-hidden aspect-video">
        {!isStreaming && !error && (
          <div className="absolute inset-0 flex flex-col items-center justify-center text-gray-400 z-10">
            <Camera className="w-16 h-16 mb-4" />
            <p className="text-lg font-medium">Click "Start Webcam" to begin</p>
            <p className="text-sm mt-2">Real-time face detection with AI</p>
          </div>
        )}

        {error && (
          <div className="absolute inset-0 flex flex-col items-center justify-center text-red-400 bg-red-900/20 z-10">
            <AlertCircle className="w-16 h-16 mb-4" />
            <p className="text-lg font-medium">{error}</p>
            <p className="text-sm mt-2">Please allow camera access</p>
          </div>
        )}

        {/* Live webcam feed (always present, visible when streaming) */}
        <video
          ref={videoRef}
          className={`w-full h-full object-contain ${isStreaming ? 'block' : 'hidden'}`}
          playsInline
          muted
          autoPlay
        />
        
        {/* Overlay canvas for drawing detection boxes */}
        <canvas
          ref={overlayCanvasRef}
          className={`absolute top-0 left-0 w-full h-full pointer-events-none ${isStreaming ? 'block' : 'hidden'}`}
        />

        {/* Hidden canvas for frame capture */}
        <canvas ref={canvasRef} className="hidden" />
      </div>

      {isStreaming && (
        <div className="bg-green-500/10 border border-green-500/30 rounded-lg p-3 flex items-center space-x-2">
          <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse" />
          <span className="text-sm text-green-300 font-medium">Live streaming and detecting faces in real-time</span>
        </div>
      )}

      {/* Face Gallery */}
      {faceGallery.length > 0 && (
        <div className="bg-gray-800/50 rounded-xl p-4 space-y-3">
          <h3 className="text-lg font-semibold text-white flex items-center justify-between">
            <div className="flex items-center space-x-2">
              <Users className="w-5 h-5 text-purple-400" />
              <span>Detected Faces Gallery</span>
            </div>
            <span className="text-sm text-gray-400 font-normal">
              {faceGallery.length} unique {faceGallery.length === 1 ? 'face' : 'faces'}
            </span>
          </h3>
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 gap-3">
            {faceGallery.map((face: any) => (
              <div
                key={face.track_id}
                className="bg-gray-900/50 rounded-lg overflow-hidden border border-gray-700 hover:border-purple-500 transition-all duration-300 hover:scale-105"
              >
                <img
                  src={`data:image/jpeg;base64,${face.image}`}
                  alt={`Face ${face.track_id}`}
                  className="w-full aspect-square object-cover"
                  loading="lazy"
                  style={{ imageRendering: 'high-quality' }}
                />
                <div className="p-3 text-center space-y-1.5">
                  <p className="text-sm font-semibold text-purple-300">
                    {face.name || `Person ${face.track_id}`}
                  </p>
                  {(face.age || face.gender) && (
                    <div className="flex items-center justify-center space-x-1 bg-blue-500/20 rounded-full px-2 py-1">
                      <span className="text-xs font-semibold text-blue-300">
                        {face.gender}{face.gender && face.age ? ', ' : ''}{face.age ? `Age ~${face.age}` : ''}
                      </span>
                    </div>
                  )}
                  {!face.age && !face.gender && (
                    <div className="text-xs text-gray-500 italic">
                      Processing...
                    </div>
                  )}
                  {face.confidence && (
                    <p className="text-xs text-green-400 font-medium">
                      {(face.confidence * 100).toFixed(0)}% conf
                    </p>
                  )}                  {face.quality_score != null && (
                    <div className="flex items-center justify-center space-x-1" title={`Quality: ${face.quality_score.toFixed(1)}`}>
                      {[1, 2, 3, 4, 5].map((star) => {
                        const score = face.quality_score;
                        const maxScore = 100000;
                        const normalizedScore = Math.min(score / maxScore * 5, 5);
                        const filled = star <= normalizedScore;
                        const partial = star === Math.ceil(normalizedScore) && normalizedScore % 1 !== 0;
                        
                        return (
                          <Star
                            key={star}
                            className={`w-3 h-3 ${
                              filled
                                ? 'fill-yellow-400 text-yellow-400'
                                : partial
                                ? 'fill-yellow-400/50 text-yellow-400'
                                : 'text-gray-600'
                            }`}
                          />
                        );
                      })}
                    </div>
                  )}                  {face.quality_score != null && (
                    <div className="flex items-center justify-center space-x-1" title={`Quality: ${face.quality_score.toFixed(1)}`}>
                      {[1, 2, 3, 4, 5].map((star) => {
                        const score = face.quality_score;
                        const maxScore = 100000;
                        const normalizedScore = Math.min(score / maxScore * 5, 5);
                        const filled = star <= normalizedScore;
                        const partial = star === Math.ceil(normalizedScore) && normalizedScore % 1 !== 0;
                        
                        return (
                          <Star
                            key={star}
                            className={`w-3 h-3 ${
                              filled
                                ? 'fill-yellow-400 text-yellow-400'
                                : partial
                                ? 'fill-yellow-400/50 text-yellow-400'
                                : 'text-gray-600'
                            }`}
                          />
                        );
                      })}
                    </div>
                  )}
                  {face.time_formatted && (
                    <p className="text-xs text-gray-500">
                      {face.time_formatted}
                    </p>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Final Face Gallery (Persists after stopping) */}
      {!isStreaming && finalGallery.length > 0 && (
        <div className="bg-gradient-to-br from-purple-900/30 to-blue-900/30 rounded-xl p-6 space-y-4 border-2 border-purple-500/30">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-xl font-bold text-white flex items-center space-x-2">
                <Users className="w-6 h-6 text-purple-400" />
                <span>Captured Faces</span>
              </h3>
              <p className="text-sm text-gray-400 mt-1">
                {finalGallery.length} unique {finalGallery.length === 1 ? 'face' : 'faces'} detected
                {sessionStats && ` • ${sessionStats.total_frames} frames processed`}
              </p>
            </div>
            <button
              onClick={() => {
                // Export as JSON
                const data = {
                  session_stats: sessionStats,
                  faces: finalGallery.map(f => ({
                    track_id: f.track_id,
                    name: f.name,
                    timestamp: f.timestamp,
                    time_formatted: f.time_formatted
                  }))
                };
                const dataStr = JSON.stringify(data, null, 2);
                const dataUri = 'data:application/json;charset=utf-8,' + encodeURIComponent(dataStr);
                const exportFileDefaultName = `webcam_faces_${Date.now()}.json`;
                const linkElement = document.createElement('a');
                linkElement.setAttribute('href', dataUri);
                linkElement.setAttribute('download', exportFileDefaultName);
                linkElement.click();
              }}
              className="px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded-lg text-sm font-medium transition-colors flex items-center space-x-2"
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
              </svg>
              <span>Download Results</span>
            </button>

            <button
              onClick={handleExportPDF}
              disabled={exportingPDF}
              className="px-4 py-2 bg-green-600 hover:bg-green-700 disabled:bg-gray-600 disabled:cursor-not-allowed rounded-lg text-sm font-medium transition-colors flex items-center space-x-2"
            >
              {exportingPDF ? (
                <>
                  <svg className="animate-spin h-4 w-4" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                  </svg>
                  <span>Generating...</span>
                </>
              ) : (
                <>
                  <Download className="w-4 h-4" />
                  <span>Export PDF</span>
                </>
              )}
            </button>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6 gap-4">
            {finalGallery.map((face: any) => (
              <div
                key={face.track_id}
                className="bg-gray-900/70 rounded-lg overflow-hidden border border-gray-700 hover:border-purple-400 transition-all duration-300 hover:scale-105 shadow-lg"
              >
                <img
                  src={`data:image/jpeg;base64,${face.image}`}
                  alt={`Face ${face.track_id}`}
                  className="w-full aspect-square object-cover"
                  loading="lazy"
                  style={{ imageRendering: 'high-quality' }}
                />
                <div className="p-3 text-center space-y-1.5">
                  <p className="text-sm font-bold text-purple-300">
                    {face.name || `Person ${face.track_id}`}
                  </p>
                  {(face.age || face.gender) && (
                    <div className="flex items-center justify-center space-x-1 bg-blue-500/20 rounded-full px-2 py-1">
                      <span className="text-xs font-semibold text-blue-300">
                        {face.gender}{face.gender && face.age ? ', ' : ''}{face.age ? `Age ~${face.age}` : ''}
                      </span>
                    </div>
                  )}
                  {!face.age && !face.gender && (
                    <div className="text-xs text-gray-500 italic">
                      No age/gender data
                    </div>
                  )}
                  {face.confidence && (
                    <p className="text-xs text-green-400 font-medium">
                      {(face.confidence * 100).toFixed(0)}% confidence
                    </p>
                  )}
                  {face.time_formatted && (
                    <p className="text-xs text-gray-500">
                      Seen {face.time_formatted}
                    </p>
                  )}
                </div>
              </div>
            ))}
          </div>

          <div className="flex items-center justify-center space-x-2 pt-2 text-xs text-gray-400">
            <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
              <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm1-11a1 1 0 10-2 0v2H7a1 1 0 100 2h2v2a1 1 0 102 0v-2h2a1 1 0 100-2h-2V7z" clipRule="evenodd" />
            </svg>
            <span>High-quality captures • 512x512 resolution • AI-enhanced</span>
          </div>
        </div>
      )}

      {/* Journey Timeline - show when final gallery is available */}
      {!isStreaming && finalGallery.length > 0 && (
        <div className="bg-gradient-to-br from-purple-900/20 to-blue-900/20 rounded-xl p-6 space-y-6 border-2 border-purple-500/30">
          <div className="flex items-center justify-between">
            <h2 className="text-2xl font-bold text-white flex items-center space-x-3">
              <div className="p-2 bg-gradient-to-br from-purple-600 to-blue-600 rounded-lg">
                <BarChart3 className="w-6 h-6" />
              </div>
              <span>Webcam Session Analytics</span>
            </h2>
            <span className="px-3 py-1 bg-purple-500/20 border border-purple-400/40 rounded-full text-sm font-semibold text-purple-300">
              {finalGallery.length} unique {finalGallery.length === 1 ? 'person' : 'people'} detected
            </span>
          </div>
          
          <p className="text-gray-300 text-sm">
            Complete analysis of your webcam session including timeline visualization, activity heatmaps, and quality metrics.
          </p>
          
          <JourneyTimeline faceGallery={finalGallery} />

          <AttentionHeatmap 
            faceGallery={finalGallery}
            videoWidth={1280}
            videoHeight={720}
          />
        </div>
      )}
    </div>
  );
};

export default WebcamView;
