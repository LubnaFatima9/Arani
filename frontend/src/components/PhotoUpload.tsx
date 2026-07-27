import React, { useState, useRef } from 'react';
import { Upload, Image as ImageIcon, AlertCircle, CheckCircle, Loader, Users, Star, Download } from 'lucide-react';
import { api } from '../services/api';

interface PhotoUploadProps {
  onStatsUpdate: (stats: any) => void;
}

const PhotoUpload: React.FC<PhotoUploadProps> = ({ onStatsUpdate }) => {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string>('');
  const [processedImage, setProcessedImage] = useState<string>('');
  const [isProcessing, setIsProcessing] = useState(false);
  const [error, setError] = useState<string>('');
  const [faceGallery, setFaceGallery] = useState<any[]>([]);
  const [exportingPDF, setExportingPDF] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFileSelect = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;

    // Validate file type
    if (!file.type.startsWith('image/')) {
      setError('Please select an image file');
      return;
    }

    // Validate file size (max 10MB)
    if (file.size > 10 * 1024 * 1024) {
      setError('File size must be less than 10MB');
      return;
    }

    setSelectedFile(file);
    setError('');
    setProcessedImage('');

    // Create preview
    const reader = new FileReader();
    reader.onloadend = () => {
      setPreview(reader.result as string);
    };
    reader.readAsDataURL(file);
  };

  const handleProcess = async () => {
    if (!selectedFile) return;

    setIsProcessing(true);
    setError('');

    try {
      const result = await api.processImage(selectedFile);
      setProcessedImage(result.image);
      setFaceGallery(result.face_gallery || []);
      onStatsUpdate(result);
    } catch (err: any) {
      setError(err.message || 'Failed to process image');
    } finally {
      setIsProcessing(false);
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
    if (file && file.type.startsWith('image/')) {
      setSelectedFile(file);
      const reader = new FileReader();
      reader.onloadend = () => {
        setPreview(reader.result as string);
      };
      reader.readAsDataURL(file);
    }
  };

  const handleExportPDF = async () => {
    if (faceGallery.length === 0) {
      setError('No faces to export');
      return;
    }

    setExportingPDF(true);
    try {
      const pdfBlob = await api.exportPDF(faceGallery, { session_type: 'image' });
      
      // Download PDF
      const url = window.URL.createObjectURL(pdfBlob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `arani_photo_report_${new Date().toISOString().slice(0, 10)}.pdf`;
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

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-xl font-bold text-white flex items-center space-x-2">
          <ImageIcon className="w-6 h-6" />
          <span>Photo Upload & Detection</span>
        </h2>
      </div>

      {/* Upload Area */}
      {!preview ? (
        <div
          onClick={() => fileInputRef.current?.click()}
          onDragOver={handleDragOver}
          onDrop={handleDrop}
          className="border-2 border-dashed border-gray-600 hover:border-blue-500 rounded-xl p-12 text-center cursor-pointer transition-all duration-300 bg-gray-800/30"
        >
          <Upload className="w-12 h-12 text-gray-400 mx-auto mb-4" />
          <p className="text-lg font-medium text-gray-300 mb-2">
            Click to upload or drag and drop
          </p>
          <p className="text-sm text-gray-500">
            JPG, PNG, WebP up to 10MB
          </p>
          <input
            ref={fileInputRef}
            type="file"
            accept="image/*"
            onChange={handleFileSelect}
            className="hidden"
          />
        </div>
      ) : (
        <>
          {/* Image Preview */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {/* Original */}
            <div className="space-y-2">
              <h3 className="text-sm font-semibold text-gray-300">Original Image</h3>
              <div className="bg-black rounded-xl overflow-hidden">
                <img
                  src={preview}
                  alt="Original"
                  className="w-full h-auto object-contain"
                />
              </div>
            </div>

            {/* Processed */}
            <div className="space-y-2">
              <h3 className="text-sm font-semibold text-gray-300">
                {processedImage ? 'Detected Faces' : 'Processing...'}
              </h3>
              <div className="bg-black rounded-xl overflow-hidden min-h-[200px] flex items-center justify-center">
                {!processedImage && !isProcessing && (
                  <div className="text-gray-500 text-center">
                    <ImageIcon className="w-12 h-12 mx-auto mb-2 opacity-50" />
                    <p className="text-sm">Click "Detect Faces" to process</p>
                  </div>
                )}
                {isProcessing && (
                  <div className="text-center">
                    <Loader className="w-12 h-12 text-blue-500 animate-spin mx-auto mb-2" />
                    <p className="text-sm text-gray-400">Detecting faces...</p>
                  </div>
                )}
                {processedImage && (
                  <img
                    src={processedImage}
                    alt="Processed"
                    className="w-full h-auto object-contain"
                  />
                )}
              </div>
            </div>
          </div>

          {/* Actions */}
          <div className="flex items-center space-x-3">
            <button
              onClick={handleProcess}
              disabled={isProcessing}
              className="flex-1 px-6 py-3 bg-gradient-to-r from-blue-500 to-purple-500 hover:from-blue-600 hover:to-purple-600 disabled:from-gray-600 disabled:to-gray-700 rounded-lg font-semibold flex items-center justify-center space-x-2 transition-all duration-300 transform hover:scale-105 shadow-lg disabled:transform-none disabled:cursor-not-allowed"
            >
              {isProcessing ? (
                <>
                  <Loader className="w-5 h-5 animate-spin" />
                  <span>Processing...</span>
                </>
              ) : (
                <>
                  <CheckCircle className="w-5 h-5" />
                  <span>Detect Faces</span>
                </>
              )}
            </button>

            <button
              onClick={() => {
                setSelectedFile(null);
                setPreview('');
                setProcessedImage('');
                setFaceGallery([]);
                setError('');
              }}
              className="px-6 py-3 bg-gray-700 hover:bg-gray-600 rounded-lg font-semibold transition-all duration-300"
            >
              Clear
            </button>
          </div>
        </>
      )}

      {/* Error Message */}
      {error && (
        <div className="bg-red-500/10 border border-red-500/30 rounded-lg p-3 flex items-center space-x-2">
          <AlertCircle className="w-5 h-5 text-red-400" />
          <span className="text-sm text-red-300">{error}</span>
        </div>
      )}

      {/* Success Message */}
      {processedImage && !error && (
        <div className="bg-green-500/10 border border-green-500/30 rounded-lg p-3 flex items-center space-x-2">
          <CheckCircle className="w-5 h-5 text-green-400" />
          <span className="text-sm text-green-300">Face detection completed successfully!</span>
        </div>
      )}

      {/* Face Gallery */}
      {faceGallery.length > 0 && (
        <div className="bg-gray-800/50 rounded-xl p-4 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-lg font-semibold text-white flex items-center space-x-2">
              <Users className="w-5 h-5 text-purple-400" />
              <span>Detected Faces</span>
              <span className="text-sm text-gray-400 font-normal">
                ({faceGallery.length} {faceGallery.length === 1 ? 'face' : 'faces'})
              </span>
            </h3>
            
            {/* Export Options */}
            <div className="flex items-center space-x-2">
              <button
                onClick={() => {
                  const data = {
                    image_info: {
                      filename: selectedFile?.name,
                      processing_date: new Date().toISOString(),
                      total_faces: faceGallery.length
                    },
                    faces: faceGallery.map((f, idx) => ({
                      face_id: idx + 1,
                      name: f.name || 'Unknown',
                      age: f.age ? `${f.age} years` : 'Unknown',
                      gender: f.gender || 'Unknown',
                      confidence: f.quality_confidence || 'N/A'
                    }))
                  };
                  const dataStr = JSON.stringify(data, null, 2);
                  const dataUri = 'data:application/json;charset=utf-8,' + encodeURIComponent(dataStr);
                  const exportFileDefaultName = `photo_results_${Date.now()}.json`;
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
                  let csv = 'Face_ID,Name,Age,Gender,Confidence\\n';
                  faceGallery.forEach((face, idx) => {
                    csv += `${idx + 1},"${face.name || 'Unknown'}","${face.age ? face.age + ' years' : 'Unknown'}","${face.gender || 'Unknown'}","${face.quality_confidence || 'N/A'}"\\n`;
                  });
                  const dataUri = 'data:text/csv;charset=utf-8,' + encodeURIComponent(csv);
                  const exportFileDefaultName = `photo_results_${Date.now()}.csv`;
                  const linkElement = document.createElement('a');
                  linkElement.setAttribute('href', dataUri);
                  linkElement.setAttribute('download', exportFileDefaultName);
                  linkElement.click();
                }}
                className="px-3 py-1.5 bg-purple-600 hover:bg-purple-700 rounded-lg text-xs font-medium transition-colors flex items-center space-x-1"
                title="Export as CSV"
              >
                <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
                <span>CSV</span>
              </button>
              
              <button
                onClick={handleExportPDF}
                disabled={exportingPDF}
                className="px-3 py-1.5 bg-green-600 hover:bg-green-700 disabled:bg-gray-600 disabled:cursor-not-allowed rounded-lg text-xs font-medium transition-all transform hover:scale-105 disabled:scale-100 flex items-center space-x-1 shadow-lg"
                title="Save as PDF"
              >
                {exportingPDF ? (
                  <>
                    <div className="relative">
                      <Loader className="w-3.5 h-3.5 animate-spin" />
                      <div className="absolute inset-0 bg-green-400 blur-sm opacity-50 animate-pulse" />
                    </div>
                    <span className="animate-pulse text-xs">Creating...</span>
                  </>
                ) : (
                  <>
                    <Download className="w-3.5 h-3.5" />
                    <span>PDF</span>
                  </>
                )}
              </button>
            </div>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 gap-3">
            {faceGallery.map((face: any) => (
              <div
                key={face.id}
                className="bg-gray-900/50 rounded-lg overflow-hidden border border-gray-700 hover:border-purple-500 transition-all duration-300 hover:scale-105"
              >
                <img
                  src={`data:image/jpeg;base64,${face.image}`}
                  alt={`Face ${face.id}`}
                  className="w-full aspect-square object-cover"
                  loading="lazy"
                  style={{ imageRendering: 'high-quality' }}
                />
                <div className="p-3 text-center space-y-1.5">
                  <p className="text-sm font-semibold text-purple-300">
                    {face.name || `Face ${face.id}`}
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
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

export default PhotoUpload;
