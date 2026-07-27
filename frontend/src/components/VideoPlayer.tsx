import React, { useState, useRef } from 'react';
import { Upload, Video, Play, Pause, Loader, AlertCircle, CheckCircle, Users, BarChart3, Star, Download } from 'lucide-react';
import { api } from '../services/api';
import { VideoWebSocket } from '../services/websocket';
import { formatTimestampMs, formatTimestampWithFrame } from '../utils/timestamp';
import AdvancedAnalytics from './AdvancedAnalytics';
import JourneyTimeline from './JourneyTimeline';
import InteractionDetection from './InteractionDetection';
import AttentionHeatmap from './AttentionHeatmap';

// Transform backend data to AdvancedAnalytics format
const transformToAnalyticsData = (summary: any, faceGallery: any[]) => {
  // Calculate statistics from face gallery
  const confidences = faceGallery
    .filter(face => face.confidence != null)
    .map(face => face.confidence);
  
  const avgConfidence = confidences.length > 0
    ? confidences.reduce((sum, c) => sum + c, 0) / confidences.length
    : 0;

  // Build recognized faces map with statistics
  const facesMap = new Map<string, {
    name: string;
    count: number;
    totalConfidence: number;
    firstSeen: number;
    lastSeen: number;
  }>();

  faceGallery.forEach(face => {
    if (face.name && face.name !== 'Unknown') {
      const existing = facesMap.get(face.name);
      if (existing) {
        existing.count++;
        existing.totalConfidence += face.confidence || 0;
        existing.firstSeen = Math.min(existing.firstSeen, face.timestamp);
        existing.lastSeen = Math.max(existing.lastSeen, face.timestamp);
      } else {
        facesMap.set(face.name, {
          name: face.name,
          count: 1,
          totalConfidence: face.confidence || 0,
          firstSeen: face.timestamp,
          lastSeen: face.timestamp,
        });
      }
    }
  });

  const recognizedFaces = Array.from(facesMap.values()).map(face => ({
    name: face.name,
    count: face.count,
    avgConfidence: face.totalConfidence / face.count,
    firstSeen: face.firstSeen,
    lastSeen: face.lastSeen,
  }));

  // Build confidence distribution
  const distribution = [
    { range: '0.0-0.2', count: 0 },
    { range: '0.2-0.4', count: 0 },
    { range: '0.4-0.6', count: 0 },
    { range: '0.6-0.8', count: 0 },
    { range: '0.8-1.0', count: 0 },
  ];

  confidences.forEach(conf => {
    if (conf < 0.2) distribution[0].count++;
    else if (conf < 0.4) distribution[1].count++;
    else if (conf < 0.6) distribution[2].count++;
    else if (conf < 0.8) distribution[3].count++;
    else distribution[4].count++;
  });

  // Build timeline (group by 5-second intervals)
  const timeline: any[] = [];
  if (faceGallery.length > 0) {
    const maxTime = Math.max(...faceGallery.map(f => f.timestamp));
    const intervalSec = 5;
    for (let t = 0; t <= maxTime; t += intervalSec) {
      const facesInInterval = faceGallery.filter(
        f => f.timestamp >= t && f.timestamp < t + intervalSec
      );
      const recognizedNames = [...new Set(
        facesInInterval
          .filter(f => f.name && f.name !== 'Unknown')
          .map(f => f.name)
      )];
      
      timeline.push({
        timestamp: t * 1000, // Convert to ms
        faceCount: facesInInterval.length,
        recognizedNames,
      });
    }
  }

  // Calculate video duration and FPS
  const duration = summary.total_frames && summary.processed_frames
    ? (summary.total_frames / 30) // Assuming 30 FPS default
    : 0;

  return {
    totalDetections: faceGallery.length,
    uniqueFaces: summary.unique_faces || 0,
    averageConfidence: avgConfidence,
    duration,
    fps: 30, // Default FPS
    recognizedFaces,
    confidenceDistribution: distribution,
    timeline,
  };
};

interface VideoPlayerProps {
  onStatsUpdate: (stats: any) => void;
}

const VideoPlayer: React.FC<VideoPlayerProps> = ({ onStatsUpdate }) => {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [isProcessing, setIsProcessing] = useState(false);
  const [progress, setProgress] = useState(0);
  const [currentFrame, setCurrentFrame] = useState<string>('');
  const [error, setError] = useState<string>('');
  const [summary, setSummary] = useState<any>(null);
  const [faceGallery, setFaceGallery] = useState<any[]>([]);
  const [showAdvancedAnalytics, setShowAdvancedAnalytics] = useState(false);
  const [processingStartTime, setProcessingStartTime] = useState<number>(0);
  const [estimatedTimeRemaining, setEstimatedTimeRemaining] = useState<string>('');
  const [exportingPDF, setExportingPDF] = useState(false);
  const [postProcessing, setPostProcessing] = useState(false);
  const [postProcessingStatus, setPostProcessingStatus] = useState<string>('');
  const fileInputRef = useRef<HTMLInputElement>(null);
  const wsRef = useRef<VideoWebSocket | null>(null);

  const handleFileSelect = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;

    // Validate file type
    if (!file.type.startsWith('video/')) {
      setError('Please select a video file');
      return;
    }

    // Validate file size (max 100MB)
    if (file.size > 100 * 1024 * 1024) {
      setError('File size must be less than 100MB');
      return;
    }

    setSelectedFile(file);
    setError('');
    setSummary(null);
    setCurrentFrame('');
    setProgress(0);
  };

  const handleProcess = async () => {
    if (!selectedFile) return;

    setIsProcessing(true);
    setError('');
    setProgress(0);
    setProcessingStartTime(Date.now());
    setEstimatedTimeRemaining('Calculating...');

    try {
      // Upload video and get session ID
      const uploadResult = await api.processVideo(selectedFile);
      const { session_id, video_path } = uploadResult;

      // Connect WebSocket for real-time updates
      wsRef.current = new VideoWebSocket();
      
      wsRef.current.onMessage((data) => {
        if (data.error) {
          setError(data.error);
          setIsProcessing(false);
          setPostProcessing(false);
          return;
        }

        // Handle post-processing messages
        if (data.post_processing) {
          setPostProcessing(true);
          setPostProcessingStatus(data.status || 'Generating detailed analysis...');
          setProgress(100); // Keep progress at 100%
          return;
        }

        if (data.done) {
          setSummary(data);
          setIsProcessing(false);
          setPostProcessing(false);
          setEstimatedTimeRemaining('');
          // Capture face gallery
          if (data.face_gallery && Array.isArray(data.face_gallery)) {
            setFaceGallery(data.face_gallery);
          }
        } else {
          const currentProgress = data.progress || 0;
          setProgress(currentProgress);
          
          // Calculate ETA
          if (currentProgress > 0 && currentProgress < 100) {
            const elapsedMs = Date.now() - processingStartTime;
            const estimatedTotalMs = (elapsedMs / currentProgress) * 100;
            const remainingMs = estimatedTotalMs - elapsedMs;
            
            if (remainingMs > 0) {
              const remainingSec = Math.ceil(remainingMs / 1000);
              const mins = Math.floor(remainingSec / 60);
              const secs = remainingSec % 60;
              
              if (mins > 0) {
                setEstimatedTimeRemaining(`~${mins}m ${secs}s remaining`);
              } else {
                setEstimatedTimeRemaining(`~${secs}s remaining`);
              }
            }
          }
          
          if (data.frame) {
            setCurrentFrame(data.frame);
          }
          onStatsUpdate(data);
        }
      });

      await wsRef.current.startProcessing(session_id, video_path);

    } catch (err: any) {
      setError(err.message || 'Failed to process video');
      setIsProcessing(false);
    }
  };

  const handleExportPDF = async () => {
    if (faceGallery.length === 0) {
      setError('No faces to export');
      return;
    }

    setExportingPDF(true);
    try {
      const pdfBlob = await api.exportPDF(faceGallery, summary);
      
      // Download PDF
      const url = window.URL.createObjectURL(pdfBlob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `arani_report_${new Date().toISOString().slice(0, 10)}.pdf`;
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

  const handleDragOver = (event: React.DragEvent) => {
    event.preventDefault();
    event.stopPropagation();
  };

  const handleDrop = (event: React.DragEvent) => {
    event.preventDefault();
    event.stopPropagation();

    const file = event.dataTransfer.files[0];
    if (file && file.type.startsWith('video/')) {
      setSelectedFile(file);
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-xl font-bold text-white flex items-center space-x-2">
          <Video className="w-6 h-6" />
          <span>Video Processing</span>
        </h2>
      </div>

      {/* Upload Area */}
      {!selectedFile ? (
        <div
          onClick={() => fileInputRef.current?.click()}
          onDragOver={handleDragOver}
          onDrop={handleDrop}
          className="border-2 border-dashed border-gray-600 hover:border-purple-500 rounded-xl p-12 text-center cursor-pointer transition-all duration-300 bg-gray-800/30"
        >
          <Upload className="w-12 h-12 text-gray-400 mx-auto mb-4" />
          <p className="text-lg font-medium text-gray-300 mb-2">
            Click to upload or drag and drop
          </p>
          <p className="text-sm text-gray-500">
            MP4, WebM, AVI up to 100MB (5-10 min recommended)
          </p>
          <input
            ref={fileInputRef}
            type="file"
            accept="video/*"
            onChange={handleFileSelect}
            className="hidden"
          />
        </div>
      ) : (
        <>
          {/* Video Info */}
          <div className="bg-gray-800/50 rounded-lg p-4 flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <Video className="w-5 h-5 text-purple-400" />
              <div>
                <p className="font-medium text-white">{selectedFile.name}</p>
                <p className="text-sm text-gray-400">
                  {(selectedFile.size / (1024 * 1024)).toFixed(2)} MB
                </p>
              </div>
            </div>
            <button
              onClick={() => {
                setSelectedFile(null);
                setCurrentFrame('');
                setSummary(null);
                setProgress(0);
              }}
              className="text-gray-400 hover:text-white transition-colors"
            >
              ✕
            </button>
          </div>

          {/* Video Display */}
          <div className="bg-black rounded-xl overflow-hidden aspect-video">
            {!currentFrame && !isProcessing && (
              <div className="h-full flex flex-col items-center justify-center text-gray-400">
                <Video className="w-16 h-16 mb-4" />
                <p className="text-lg font-medium">Click "Process Video" to start</p>
              </div>
            )}

            {isProcessing && !currentFrame && (
              <div className="h-full flex flex-col items-center justify-center">
                <Loader className="w-16 h-16 text-purple-500 animate-spin mb-4" />
                <p className="text-lg font-medium text-white">Starting video processing...</p>
              </div>
            )}

            {currentFrame && (
              <img
                src={currentFrame}
                alt="Processing"
                className="w-full h-full object-contain"
              />
            )}
          </div>

          {/* Progress Bar */}
          {isProcessing && (
            <div className="space-y-2">
              <div className="flex items-center justify-between text-sm">
                <div className="flex items-center space-x-2">
                  {postProcessing ? (
                    <>
                      <Loader className="w-4 h-4 animate-spin text-green-400" />
                      <span className="text-green-300 font-medium animate-pulse">
                        ✨ {postProcessingStatus}
                      </span>
                    </>
                  ) : (
                    <>
                      <span className="text-gray-300 font-medium">Processing video...</span>
                      {estimatedTimeRemaining && (
                        <span className="text-blue-400 text-xs">({estimatedTimeRemaining})</span>
                      )}
                    </>
                  )}
                </div>
                <span className="text-purple-400 font-bold">{progress.toFixed(1)}%</span>
              </div>
              <div className="w-full bg-gray-700 rounded-full h-2 overflow-hidden">
                {postProcessing ? (
                  <div className="h-full bg-gradient-to-r from-green-400 via-emerald-500 to-green-400 rounded-full animate-pulse" 
                       style={{ width: '100%' }} />
                ) : (
                  <div
                    className="h-full bg-gradient-to-r from-purple-500 to-pink-500 transition-all duration-300 rounded-full"
                    style={{ width: `${progress}%` }}
                  />
                )}
              </div>
            </div>
          )}

          {/* Process Button */}
          {!isProcessing && !summary && (
            <button
              onClick={handleProcess}
              className="w-full px-6 py-3 bg-gradient-to-r from-purple-500 to-pink-500 hover:from-purple-600 hover:to-pink-600 rounded-lg font-semibold flex items-center justify-center space-x-2 transition-all duration-300 transform hover:scale-105 shadow-lg"
            >
              <Play className="w-5 h-5" />
              <span>Process Video</span>
            </button>
          )}

          {/* Summary */}
          {summary && (
            <div className="bg-gradient-to-br from-green-900/30 to-emerald-900/30 border-2 border-green-500/40 rounded-xl p-6 space-y-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-2 text-green-400 font-semibold">
                  <CheckCircle className="w-6 h-6" />
                  <span className="text-lg">Processing Complete!</span>
                </div>
                
                {/* Export Buttons */}
                <div className="flex items-center space-x-2">
                  <button
                    onClick={() => {
                      const data = {
                        video_info: {
                          filename: selectedFile?.name,
                          processing_date: new Date().toISOString(),
                          ...summary
                        },
                        faces: faceGallery.map(f => ({
                          track_id: f.track_id,
                          name: f.name,
                          timestamp: f.timestamp,
                          time_formatted: f.time_formatted
                        }))
                      };
                      const dataStr = JSON.stringify(data, null, 2);
                      const dataUri = 'data:application/json;charset=utf-8,' + encodeURIComponent(dataStr);
                      const exportFileDefaultName = `video_results_${Date.now()}.json`;
                      const linkElement = document.createElement('a');
                      linkElement.setAttribute('href', dataUri);
                      linkElement.setAttribute('download', exportFileDefaultName);
                      linkElement.click();
                    }}
                    className="px-3 py-1.5 bg-blue-600 hover:bg-blue-700 rounded-lg text-xs font-medium transition-colors flex items-center space-x-1"
                    title="Export as JSON"
                  >
                    <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                    </svg>
                    <span>JSON</span>
                  </button>
                  
                  <button
                    onClick={() => {
                      // Export timeline CSV
                      let csv = 'Track_ID,Name,Timestamp_Seconds,Timestamp_Formatted\\n';
                      faceGallery.forEach(face => {
                        csv += `${face.track_id},"${face.name || 'Unknown'}",${face.timestamp},"${face.time_formatted}"\\n`;
                      });
                      const dataUri = 'data:text/csv;charset=utf-8,' + encodeURIComponent(csv);
                      const exportFileDefaultName = `video_timeline_${Date.now()}.csv`;
                      const linkElement = document.createElement('a');
                      linkElement.setAttribute('href', dataUri);
                      linkElement.setAttribute('download', exportFileDefaultName);
                      linkElement.click();
                    }}
                    className="px-3 py-1.5 bg-green-600 hover:bg-green-700 rounded-lg text-xs font-medium transition-colors flex items-center space-x-1"
                    title="Export as CSV"
                  >
                    <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                    </svg>
                    <span>CSV</span>
                  </button>
                </div>
              </div>
              
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-sm">
                <div className="bg-gray-900/70 rounded-lg p-4 border border-gray-700 hover:border-green-500/50 transition-colors">
                  <p className="text-gray-400 text-xs">Total Frames</p>
                  <p className="text-2xl font-bold text-white mt-1">{summary.total_frames?.toLocaleString()}</p>
                </div>
                <div className="bg-gray-900/70 rounded-lg p-4 border border-gray-700 hover:border-green-500/50 transition-colors">
                  <p className="text-gray-400 text-xs">Processed Frames</p>
                  <p className="text-2xl font-bold text-white mt-1">{summary.processed_frames?.toLocaleString()}</p>
                </div>
                <div className="bg-gray-900/70 rounded-lg p-4 border border-gray-700 hover:border-green-500/50 transition-colors">
                  <p className="text-gray-400 text-xs">Faces Detected</p>
                  <p className="text-2xl font-bold text-white mt-1">{summary.total_faces_detected?.toLocaleString()}</p>
                </div>
                <div className="bg-gray-900/70 rounded-lg p-4 border border-gray-700 hover:border-green-500/50 transition-colors">
                  <p className="text-gray-400 text-xs">Unique Faces</p>
                  <p className="text-2xl font-bold text-white mt-1">{summary.unique_faces}</p>
                </div>
              </div>

              {summary.recognized_faces && summary.recognized_faces.length > 0 && (
                <div>
                  <p className="text-sm text-gray-400 mb-2 font-medium">Recognized People:</p>
                  <div className="flex flex-wrap gap-2">
                    {summary.recognized_faces.map((name: string, index: number) => (
                      <span
                        key={index}
                        className="px-3 py-1.5 bg-green-500/20 border border-green-500/40 rounded-full text-sm font-semibold text-green-300 hover:bg-green-500/30 transition-colors"
                      >
                        {name}
                      </span>
                    ))}
                  </div>
                </div>
              )}
              
              {/* Advanced Analytics Toggle */}
              <button
                onClick={() => setShowAdvancedAnalytics(!showAdvancedAnalytics)}
                className="w-full mt-4 px-4 py-2 bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700 rounded-lg font-medium transition-colors flex items-center justify-center space-x-2"
              >
                <BarChart3 className="w-4 h-4" />
                <span>{showAdvancedAnalytics ? 'Hide' : 'Show'} Advanced Analytics</span>
              </button>

              {/* PDF Export Button */}
              {faceGallery.length > 0 && (
                <button
                  onClick={handleExportPDF}
                  disabled={exportingPDF}
                  className="w-full mt-3 px-4 py-2 bg-gradient-to-r from-green-600 to-emerald-600 hover:from-green-700 hover:to-emerald-700 disabled:from-gray-600 disabled:to-gray-700 disabled:cursor-not-allowed rounded-lg font-medium transition-all transform hover:scale-105 disabled:scale-100 flex items-center justify-center space-x-2 shadow-lg"
                >
                  {exportingPDF ? (
                    <>
                      <div className="relative flex items-center space-x-2">
                        <div className="relative">
                          <Loader className="w-5 h-5 animate-spin text-white" />
                          <div className="absolute inset-0 bg-green-300 blur-md opacity-60 animate-pulse" />
                        </div>
                        <span className="animate-pulse">✨ Creating Your Report...</span>
                      </div>
                    </>
                  ) : (
                    <>
                      <Download className="w-4 h-4" />
                      <span>💾 Save Full Report as PDF</span>
                    </>
                  )}
                </button>
              )}
            </div>
          )}
          
          {/* Advanced Analytics Component */}
          {showAdvancedAnalytics && summary && (
            <AdvancedAnalytics analyticsData={transformToAnalyticsData(summary, faceGallery)} />
          )}
          
          {/* NEW FEATURES SHOWCASE - Make them prominent! */}
          {faceGallery.length > 0 && (
            <div className="bg-gradient-to-br from-purple-900/20 to-blue-900/20 rounded-xl p-6 space-y-6 border-2 border-purple-500/30">
              <div className="flex items-center justify-between">
                <h2 className="text-2xl font-bold text-white flex items-center space-x-3">
                  <div className="p-2 bg-gradient-to-br from-purple-600 to-blue-600 rounded-lg">
                    <BarChart3 className="w-6 h-6" />
                  </div>
                  <span>Advanced Analytics & Insights</span>
                </h2>
                <span className="px-3 py-1 bg-purple-500/20 border border-purple-400/40 rounded-full text-sm font-semibold text-purple-300">
                  {faceGallery.length} unique {faceGallery.length === 1 ? 'person' : 'people'} detected
                </span>
              </div>
              
              <p className="text-gray-300 text-sm">
                Comprehensive analysis of detected faces including timeline visualization, social interactions, activity heatmaps, and quality metrics.
              </p>
              
              {/* Journey Timeline - always show when face gallery is available */}
              <JourneyTimeline 
                faceGallery={faceGallery} 
                videoDuration={summary?.total_frames && summary?.processed_frames ? summary.total_frames / 30 : undefined} 
              />
              
              {/* Interaction Detection - show when multiple faces detected */}
              {faceGallery.length > 1 && (
                <InteractionDetection faceGallery={faceGallery} />
              )}

              {/* Attention Heatmap - show when faces detected */}
              {summary?.frame_width && summary?.frame_height && (
                <AttentionHeatmap 
                  faceGallery={faceGallery}
                  videoWidth={summary.frame_width}
                  videoHeight={summary.frame_height}
                />
              )}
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
                      {face.quality_score != null && (
                        <div className="flex items-center justify-center space-x-1" title={`Quality: ${face.quality_score.toFixed(1)}`}>
                          {[1, 2, 3, 4, 5].map((star) => {
                            const score = face.quality_score;
                            const maxScore = 100000; // Typical max quality_score (face_area * confidence)
                            const normalizedScore = Math.min(score / maxScore * 5, 5); // Normalize to 0-5 range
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
                      {face.time_formatted && face.frame_number && (
                        <p className="text-xs text-gray-500">
                          {formatTimestampWithFrame(face.timestamp, face.frame_number)}
                        </p>
                      )}
                      {face.time_formatted && !face.frame_number && (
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
        </>
      )}

      {/* Error Message */}
      {error && (
        <div className="bg-red-500/10 border border-red-500/30 rounded-lg p-3 flex items-center space-x-2">
          <AlertCircle className="w-5 h-5 text-red-400" />
          <span className="text-sm text-red-300">{error}</span>
        </div>
      )}
    </div>
  );
};

export default VideoPlayer;
