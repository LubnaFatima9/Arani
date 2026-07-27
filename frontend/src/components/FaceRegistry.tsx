import React, { useState, useEffect, useRef } from 'react';
import { Users, Upload, Trash2, CheckCircle, AlertCircle, Loader, UserPlus, LayoutGrid, Image, FolderOpen, X } from 'lucide-react';
import { api, KnownFace } from '../services/api';

type UploadMode = 'single' | 'multi' | 'folder';

const FaceRegistry: React.FC = () => {
  const [knownFaces, setKnownFaces] = useState<KnownFace[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [showAddForm, setShowAddForm] = useState(false);
  const [newFaceName, setNewFaceName] = useState('');
  const [uploadMode, setUploadMode] = useState<UploadMode>('multi');
  // Single mode
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string>('');
  // Multi / folder mode
  const [selectedFiles, setSelectedFiles] = useState<File[]>([]);
  const [previews, setPreviews] = useState<string[]>([]);

  const [isAdding, setIsAdding] = useState(false);
  const [addProgress, setAddProgress] = useState<string>('');
  const [error, setError] = useState<string>('');
  const [success, setSuccess] = useState<string>('');
  const fileInputRef = useRef<HTMLInputElement>(null);
  const multiInputRef = useRef<HTMLInputElement>(null);
  const folderInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => { loadKnownFaces(); }, []);

  const loadKnownFaces = async () => {
    try {
      setIsLoading(true);
      const faces = await api.getKnownFaces();
      setKnownFaces(faces);
    } catch (err) {
      console.error('Failed to load faces:', err);
    } finally {
      setIsLoading(false);
    }
  };

  const handleFileSelect = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;
    setSelectedFile(file);
    setError('');
    const reader = new FileReader();
    reader.onloadend = () => setPreview(reader.result as string);
    reader.readAsDataURL(file);
  };

  const addFilesFromList = (files: File[]) => {
    const imageFiles = files.filter(f => f.type.startsWith('image/'));
    if (imageFiles.length === 0) return;
    setSelectedFiles(prev => [...prev, ...imageFiles]);
    setError('');
    imageFiles.forEach(file => {
      const reader = new FileReader();
      reader.onloadend = () => setPreviews(prev => [...prev, reader.result as string]);
      reader.readAsDataURL(file);
    });
  };

  const handleMultiFileSelect = (event: React.ChangeEvent<HTMLInputElement>) => {
    addFilesFromList(Array.from(event.target.files || []));
    event.target.value = '';
  };

  const handleFolderSelect = (event: React.ChangeEvent<HTMLInputElement>) => {
    addFilesFromList(Array.from(event.target.files || []));
    event.target.value = '';
  };

  const removeMultiFile = (idx: number) => {
    setSelectedFiles(prev => prev.filter((_, i) => i !== idx));
    setPreviews(prev => prev.filter((_, i) => i !== idx));
  };

  const resetForm = () => {
    setNewFaceName('');
    setSelectedFile(null);
    setPreview('');
    setSelectedFiles([]);
    setPreviews([]);
    setAddProgress('');
    setShowAddForm(false);
  };

  const handleAddFace = async () => {
    if (!newFaceName.trim()) { setError('Please enter a name'); return; }
    if (uploadMode === 'single') {
      if (!selectedFile) { setError('Please select an image'); return; }
    } else {
      if (selectedFiles.length === 0) { setError('Please select at least one image'); return; }
    }

    setIsAdding(true);
    setError('');
    setSuccess('');
    setAddProgress('');

    try {
      if (uploadMode === 'single') {
        await api.registerFace(newFaceName.trim(), selectedFile!);
        setSuccess(`Registered "${newFaceName}" successfully!`);
      } else {
        setAddProgress(`Uploading ${selectedFiles.length} photo(s)...`);
        const formData = new FormData();
        formData.append('name', newFaceName.trim());
        selectedFiles.forEach(f => formData.append('files', f));
        const resp = await fetch('http://localhost:8000/api/register-face-bulk', {
          method: 'POST', body: formData
        });
        const data = await resp.json();
        if (!resp.ok) throw new Error(data.detail || 'Registration failed');
        const skipped = data.images_failed > 0
          ? ` (${data.images_failed} skipped — blurry or no face detected)`
          : '';
        setSuccess(`Registered "${newFaceName}" using ${data.images_accepted} photo(s).${skipped} Embeddings averaged for best accuracy!`);
      }
      resetForm();
      await loadKnownFaces();
      setTimeout(() => setSuccess(''), 9000);
    } catch (err: any) {
      setError(err.message || 'Failed to register face');
    } finally {
      setIsAdding(false);
      setAddProgress('');
    }
  };

  const handleDeleteFace = async (id: number, name: string) => {
    if (!confirm(`Are you sure you want to delete ${name}?`)) return;
    try {
      await api.deleteKnownFace(id);
      setSuccess(`Deleted ${name}`);
      await loadKnownFaces();
      setTimeout(() => setSuccess(''), 3000);
    } catch (err) {
      setError('Failed to delete face');
    }
  };

  const canSubmit = newFaceName.trim() && (uploadMode === 'single' ? !!selectedFile : selectedFiles.length > 0);

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-xl font-bold text-white flex items-center space-x-2">
          <Users className="w-6 h-6" />
          <span>Face Registry ({knownFaces.length})</span>
        </h2>
        <button
          onClick={() => { setShowAddForm(!showAddForm); setError(''); }}
          className="px-4 py-2 bg-gradient-to-r from-green-500 to-emerald-500 hover:from-green-600 hover:to-emerald-600 rounded-lg font-semibold flex items-center space-x-2 transition-all duration-300 transform hover:scale-105 shadow-lg"
        >
          <UserPlus className="w-4 h-4" />
          <span>{showAddForm ? 'Cancel' : 'Add Face'}</span>
        </button>
      </div>

      {success && (
        <div className="bg-green-500/10 border border-green-500/30 rounded-lg p-3 flex items-center space-x-2">
          <CheckCircle className="w-5 h-5 text-green-400 flex-shrink-0" />
          <span className="text-sm text-green-300">{success}</span>
        </div>
      )}
      {error && (
        <div className="bg-red-500/10 border border-red-500/30 rounded-lg p-3 flex items-center space-x-2">
          <AlertCircle className="w-5 h-5 text-red-400 flex-shrink-0" />
          <span className="text-sm text-red-300">{error}</span>
        </div>
      )}

      {/* Add Face Form */}
      {showAddForm && (
        <div className="bg-gray-800/50 rounded-xl p-6 border border-gray-700 space-y-4">
          <h3 className="text-lg font-semibold text-white">Register New Face</h3>

          {/* Mode toggle */}
          <div className="grid grid-cols-3 gap-2">
            <button
              onClick={() => { setUploadMode('single'); setSelectedFiles([]); setPreviews([]); }}
              className={`py-2 rounded-lg text-xs font-medium flex flex-col items-center justify-center gap-1 transition-colors ${uploadMode === 'single' ? 'bg-green-600 text-white' : 'bg-gray-700 text-gray-300 hover:bg-gray-600'}`}
            >
              <Image className="w-4 h-4" />
              Single Photo
            </button>
            <button
              onClick={() => { setUploadMode('multi'); setSelectedFile(null); setPreview(''); }}
              className={`py-2 rounded-lg text-xs font-medium flex flex-col items-center justify-center gap-1 transition-colors ${uploadMode === 'multi' ? 'bg-green-600 text-white' : 'bg-gray-700 text-gray-300 hover:bg-gray-600'}`}
            >
              <LayoutGrid className="w-4 h-4" />
              Multiple Files
              <span className="bg-yellow-500 text-black text-xs px-1 rounded font-bold leading-tight">Better</span>
            </button>
            <button
              onClick={() => { setUploadMode('folder'); setSelectedFile(null); setPreview(''); }}
              className={`py-2 rounded-lg text-xs font-medium flex flex-col items-center justify-center gap-1 transition-colors ${uploadMode === 'folder' ? 'bg-green-600 text-white' : 'bg-gray-700 text-gray-300 hover:bg-gray-600'}`}
            >
              <FolderOpen className="w-4 h-4" />
              Entire Folder
              <span className="bg-yellow-500 text-black text-xs px-1 rounded font-bold leading-tight">Best</span>
            </button>
          </div>

          {uploadMode !== 'single' && (
            <p className="text-xs text-green-400 bg-green-900/20 rounded-lg px-3 py-2">
              {uploadMode === 'folder'
                ? 'Select the folder containing all photos of this person. Blurry/undetectable photos are automatically skipped.'
                : 'Select multiple photos (different angles & lighting). Blurry photos where no face is detected are skipped automatically.'}
              {' '}All accepted embeddings are averaged for best recognition accuracy.
            </p>
          )}

          {/* Name input */}
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-2">Person's Name</label>
            <input
              type="text"
              value={newFaceName}
              onChange={(e) => setNewFaceName(e.target.value)}
              placeholder="e.g. Person 1"
              className="w-full px-4 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-green-500"
            />
          </div>

          {/* Single photo upload */}
          {uploadMode === 'single' && (
            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">Face Photo</label>
              {!preview ? (
                <div
                  onClick={() => fileInputRef.current?.click()}
                  className="border-2 border-dashed border-gray-600 hover:border-green-500 rounded-lg p-8 text-center cursor-pointer transition-all"
                >
                  <Upload className="w-10 h-10 text-gray-400 mx-auto mb-2" />
                  <p className="text-sm text-gray-400">Click to upload photo</p>
                  <input ref={fileInputRef} type="file" accept="image/*" onChange={handleFileSelect} className="hidden" />
                </div>
              ) : (
                <div className="relative">
                  <img src={preview} alt="Preview" className="w-full h-48 object-cover rounded-lg" />
                  <button
                    onClick={() => { setPreview(''); setSelectedFile(null); }}
                    className="absolute top-2 right-2 p-2 bg-red-500 hover:bg-red-600 rounded-full text-white"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              )}
            </div>
          )}

          {/* Multi / folder photo upload */}
          {(uploadMode === 'multi' || uploadMode === 'folder') && (
            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">
                Face Photos
                {selectedFiles.length > 0 && <span className="ml-2 text-green-400 font-normal">{selectedFiles.length} selected</span>}
              </label>

              {/* Multi-file picker */}
              {uploadMode === 'multi' && (
                <div
                  onClick={() => multiInputRef.current?.click()}
                  className="border-2 border-dashed border-gray-600 hover:border-green-500 rounded-lg p-6 text-center cursor-pointer transition-all mb-3"
                >
                  <LayoutGrid className="w-8 h-8 text-gray-400 mx-auto mb-2" />
                  <p className="text-sm text-gray-400">Click to select images</p>
                  <p className="text-xs text-gray-500 mt-1">You can select multiple files at once, or click again to add more</p>
                  <input ref={multiInputRef} type="file" accept="image/*" multiple onChange={handleMultiFileSelect} className="hidden" />
                </div>
              )}

              {/* Folder picker */}
              {uploadMode === 'folder' && (
                <div
                  onClick={() => folderInputRef.current?.click()}
                  className="border-2 border-dashed border-gray-600 hover:border-green-500 rounded-lg p-6 text-center cursor-pointer transition-all mb-3"
                >
                  <FolderOpen className="w-8 h-8 text-gray-400 mx-auto mb-2" />
                  <p className="text-sm text-gray-400">Click to select a folder</p>
                  <p className="text-xs text-gray-500 mt-1">All images inside the folder will be loaded automatically</p>
                  <input
                    ref={folderInputRef}
                    type="file"
                    accept="image/*"
                    onChange={handleFolderSelect}
                    className="hidden"
                    {...{ webkitdirectory: '', directory: '' } as any}
                  />
                </div>
              )}

              {previews.length > 0 && (
                <>
                  <div className="grid grid-cols-4 gap-2 max-h-56 overflow-y-auto pr-1">
                    {previews.slice(0, 40).map((src, idx) => (
                      <div key={idx} className="relative group aspect-square flex-shrink-0">
                        <img src={src} alt={`Photo ${idx + 1}`} className="w-full h-full object-cover rounded-lg" />
                        <button
                          onClick={() => removeMultiFile(idx)}
                          className="absolute top-1 right-1 p-0.5 bg-red-500 rounded-full text-white opacity-0 group-hover:opacity-100 transition-opacity"
                        >
                          <Trash2 className="w-3 h-3" />
                        </button>
                        <span className="absolute bottom-1 left-1 bg-black/60 text-white text-xs px-1 rounded">
                          {idx + 1}
                        </span>
                      </div>
                    ))}
                  </div>
                  {previews.length > 40 && (
                    <p className="text-xs text-gray-400 mt-1 text-center">+{previews.length - 40} more photos selected</p>
                  )}
                  <button
                    onClick={() => { setSelectedFiles([]); setPreviews([]); }}
                    className="mt-2 text-xs text-red-400 hover:text-red-300 underline"
                  >
                    Clear all
                  </button>
                </>
              )}
            </div>
          )}

          <button
            onClick={handleAddFace}
            disabled={isAdding || !canSubmit}
            className="w-full px-6 py-3 bg-gradient-to-r from-green-500 to-emerald-500 hover:from-green-600 hover:to-emerald-600 disabled:from-gray-600 disabled:to-gray-700 rounded-lg font-semibold flex items-center justify-center space-x-2 transition-all disabled:cursor-not-allowed"
          >
            {isAdding ? (
              <div className="flex flex-col items-center gap-1 w-full">
                <div className="flex items-center gap-2">
                  <Loader className="w-5 h-5 animate-spin" />
                  <span>Registering...</span>
                </div>
                {addProgress && <span className="text-xs text-gray-200">{addProgress}</span>}
              </div>
            ) : (
              <>
                <CheckCircle className="w-5 h-5" />
                <span>
                  Register Face
                  {uploadMode !== 'single' && selectedFiles.length > 0
                    ? ` (${selectedFiles.length} photo${selectedFiles.length !== 1 ? 's' : ''})`
                    : ''}
                </span>
              </>
            )}
          </button>
        </div>
      )}

      {/* Known Faces List */}
      {isLoading ? (
        <div className="flex items-center justify-center py-12">
          <Loader className="w-8 h-8 text-blue-500 animate-spin" />
        </div>
      ) : knownFaces.length === 0 ? (
        <div className="bg-gray-800/30 rounded-xl p-12 text-center">
          <Users className="w-16 h-16 text-gray-500 mx-auto mb-4" />
          <p className="text-lg text-gray-400 mb-2">No registered faces yet</p>
          <p className="text-sm text-gray-500">Add faces to enable recognition</p>
        </div>
      ) : (
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-4">
          {knownFaces.map((face) => (
            <div
              key={face.id}
              className="bg-gray-800/50 rounded-xl overflow-hidden border border-gray-700 hover:border-gray-600 transition-all duration-300 transform hover:scale-105 group"
            >
              <div className="aspect-square bg-gray-700 relative">
                {face.image_path ? (
                  <img
                    src={`http://localhost:8000/${face.image_path}`}
                    alt={face.name}
                    className="w-full h-full object-cover"
                    onError={(e) => { e.currentTarget.style.display = 'none'; }}
                  />
                ) : (
                  <div className="w-full h-full flex items-center justify-center text-4xl font-bold text-gray-500">
                    {face.name[0].toUpperCase()}
                  </div>
                )}
                <button
                  onClick={() => handleDeleteFace(face.id, face.name)}
                  className="absolute top-2 right-2 p-2 bg-red-500 hover:bg-red-600 rounded-full text-white opacity-0 group-hover:opacity-100 transition-all"
                >
                  <Trash2 className="w-3 h-3" />
                </button>
              </div>
              <div className="p-3">
                <p className="font-semibold text-white text-center truncate">{face.name}</p>
                <p className="text-xs text-gray-400 text-center mt-1">
                  {new Date(face.created_at).toLocaleDateString()}
                </p>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default FaceRegistry;
