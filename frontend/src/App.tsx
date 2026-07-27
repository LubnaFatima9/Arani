import React, { useState, useEffect } from 'react';
import { Camera, Video, Image as ImageIcon, Users, TrendingUp, Zap, Cpu, Clock, BarChart3 } from 'lucide-react';
import WebcamView from './components/WebcamView';
import VideoPlayer from './components/VideoPlayer';
import PhotoUpload from './components/PhotoUpload';
import FaceRegistry from './components/FaceRegistry';
import StatsPanel from './components/StatsPanel';
import Evaluation from './components/Evaluation';

type Mode = 'webcam' | 'video' | 'photo' | 'registry' | 'evaluation';

function App() {
  const [mode, setMode] = useState<Mode>('webcam');
  const [stats, setStats] = useState({
    faceCount: 0,
    fps: 0,
    uniqueFaces: 0,
    processingTime: 0,
  });
  const [recognizedFaces, setRecognizedFaces] = useState<string[]>([]);

  const handleStatsUpdate = (newStats: any) => {
    setStats({
      faceCount: newStats.face_count || 0,
      fps: newStats.fps || 0,
      uniqueFaces: newStats.unique_faces || 0,
      processingTime: newStats.processing_time || 0,
    });
    
    if (newStats.recognized_faces) {
      setRecognizedFaces(Array.from(new Set([...recognizedFaces, ...newStats.recognized_faces])));
    }
  };

  const modes = [
    { id: 'webcam', name: 'Live Webcam', icon: Camera, color: 'bg-gradient-to-r from-blue-500 to-cyan-500' },
    { id: 'video', name: 'Video Upload', icon: Video, color: 'bg-gradient-to-r from-purple-500 to-pink-500' },
    { id: 'photo', name: 'Photo Upload', icon: ImageIcon, color: 'bg-gradient-to-r from-orange-500 to-red-500' },
    { id: 'registry', name: 'Face Registry', icon: Users, color: 'bg-gradient-to-r from-green-500 to-emerald-500' },
    { id: 'evaluation', name: 'Evaluation', icon: BarChart3, color: 'bg-gradient-to-r from-indigo-500 to-purple-500' },
  ];

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900 text-white">
      {/* Header */}
      <header className="border-b border-gray-700 bg-gray-900/50 backdrop-blur-lg sticky top-0 z-50">
        <div className="container mx-auto px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 bg-gradient-to-br from-blue-500 to-purple-600 rounded-lg flex items-center justify-center shadow-lg">
                <Zap className="w-6 h-6" />
              </div>
              <div>
                <h1 className="text-2xl font-bold bg-gradient-to-r from-blue-400 via-purple-400 to-pink-400 bg-clip-text text-transparent">
                  Arani
                </h1>
                <p className="text-xs text-gray-400">AI-Powered Face Detection • Millisecond Precision</p>
              </div>
            </div>
            
            <div className="flex items-center space-x-4">
              {/* Tech Stack Badges */}
              <div className="hidden lg:flex items-center space-x-2">
                <div className="px-3 py-1.5 bg-orange-600/20 border border-orange-500/30 rounded-full flex items-center space-x-1.5 hover:bg-orange-600/30 transition-colors">
                  <svg className="w-4 h-4 text-orange-400" viewBox="0 0 24 24" fill="currentColor">
                    <path d="M12 0L1.608 6v12L12 24l10.392-6V6L12 0zm-1.21 17.843l-4.134-2.384v-4.764l4.134 2.384v4.764zm0-6.305L6.657 9.154l4.134-2.384 4.133 2.384-4.133 2.384zm1.208 6.305v-4.764l4.134-2.384v4.764l-4.134 2.384z"/>
                  </svg>
                  <span className="text-xs font-semibold text-orange-300">YOLOv8</span>
                </div>
                <div className="px-3 py-1.5 bg-purple-600/20 border border-purple-500/30 rounded-full flex items-center space-x-1.5 hover:bg-purple-600/30 transition-colors">
                  <svg className="w-4 h-4 text-purple-400" fill="currentColor" viewBox="0 0 24 24">
                    <path d="M12 2C6.477 2 2 6.477 2 12s4.477 10 10 10 10-4.477 10-10S17.523 2 12 2zm0 18c-4.411 0-8-3.589-8-8s3.589-8 8-8 8 3.589 8 8-3.589 8-8 8z"/>
                    <path d="M12 6c-3.314 0-6 2.686-6 6s2.686 6 6 6 6-2.686 6-6-2.686-6-6-6z"/>
                  </svg>
                  <span className="text-xs font-semibold text-purple-300">InsightFace</span>
                </div>
                <div className="px-3 py-1.5 bg-green-600/20 border border-green-500/30 rounded-full flex items-center space-x-1.5 hover:bg-green-600/30 transition-colors">
                  <Cpu className="w-4 h-4 text-green-400" />
                  <span className="text-xs font-semibold text-green-300">GPU Accelerated</span>
                </div>
              </div>
              
              {/* Performance Badge */}
              <div className="px-4 py-2 bg-gradient-to-r from-green-600/20 to-emerald-600/20 border border-green-500/40 rounded-lg">
                <div className="flex items-center space-x-2 text-sm">
                  <TrendingUp className="w-4 h-4 text-green-400" />
                  <div>
                    <span className="text-green-300 font-bold">{stats.fps.toFixed(1)}</span>
                    <span className="text-gray-400 ml-1">FPS</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </header>

      {/* Feature Highlights Banner */}
      <div className="bg-gradient-to-r from-purple-900/20 via-pink-900/20 to-blue-900/20 border-b border-purple-500/20">
        <div className="container mx-auto px-6 py-3">
          <div className="flex flex-wrap justify-center items-center gap-6 text-xs">
            <div className="flex items-center space-x-2 px-3 py-1.5 bg-black/20 rounded-lg backdrop-blur-sm">
              <div className="w-1.5 h-1.5 bg-green-500 rounded-full animate-pulse"></div>
              <span className="text-gray-300">Real-time Detection</span>
            </div>
            <div className="flex items-center space-x-2 px-3 py-1.5 bg-black/20 rounded-lg backdrop-blur-sm">
              <Zap className="w-3 h-3 text-yellow-400" />
              <span className="text-gray-300">Ensemble AI</span>
            </div>
            <div className="flex items-center space-x-2 px-3 py-1.5 bg-black/20 rounded-lg backdrop-blur-sm">
              <TrendingUp className="w-3 h-3 text-blue-400" />
              <span className="text-gray-300">512×512 HQ Captures</span>
            </div>
            <div className="flex items-center space-x-2 px-3 py-1.5 bg-black/20 rounded-lg backdrop-blur-sm">
              <Clock className="w-3 h-3 text-purple-400" />
              <span className="text-gray-300">MS Precision</span>
            </div>
            <div className="flex items-center space-x-2 px-3 py-1.5 bg-black/20 rounded-lg backdrop-blur-sm">
              <Users className="w-3 h-3 text-pink-400" />
              <span className="text-gray-300">Face Recognition</span>
            </div>
          </div>
        </div>
      </div>

      {/* Mode Selector */}
      <div className="container mx-auto px-6 py-6">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
          {modes.map((m) => {
            const Icon = m.icon;
            const isActive = mode === m.id;
            
            return (
              <button
                key={m.id}
                onClick={() => setMode(m.id as Mode)}
                className={`
                  relative p-6 rounded-xl transition-all duration-300 transform hover:scale-105 hover:shadow-2xl overflow-hidden
                  ${isActive 
                    ? `${m.color} shadow-2xl` 
                    : 'bg-gray-800/50 hover:bg-gray-700/50 border border-gray-700'
                  }
                `}
              >
                {/* Animated background glow for active mode */}
                {isActive && (
                  <div className="absolute inset-0 bg-gradient-to-r from-transparent via-white/10 to-transparent animate-shimmer" />
                )}
                
                <div className="flex items-center space-x-3 relative z-10">
                  <Icon className={`w-6 h-6 ${isActive ? 'text-white animate-float' : 'text-gray-400'}`} />
                  <span className={`font-semibold ${isActive ? 'text-white' : 'text-gray-300'}`}>
                    {m.name}
                  </span>
                </div>
                
                {/* Pulse effect for active mode */}
                {isActive && (
                  <div className="absolute inset-0 bg-white/5 rounded-xl animate-pulse-slow pointer-events-none" />
                )}
              </button>
            );
          })}
        </div>

        {/* Main Content Area */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Main View */}
          <div className="lg:col-span-2">
            <div className="bg-gray-800/50 backdrop-blur-lg rounded-2xl border border-gray-700 p-6 shadow-2xl">
              {mode === 'webcam' && <WebcamView onStatsUpdate={handleStatsUpdate} />}
              {mode === 'video' && <VideoPlayer onStatsUpdate={handleStatsUpdate} />}
              {mode === 'photo' && <PhotoUpload onStatsUpdate={handleStatsUpdate} />}
              {mode === 'registry' && <FaceRegistry />}
              {mode === 'evaluation' && <Evaluation />}
            </div>
          </div>

          {/* Stats Panel */}
          <div className="lg:col-span-1">
            <StatsPanel stats={stats} recognizedFaces={recognizedFaces} />
          </div>
        </div>
      </div>

      {/* Footer */}
      <footer className="border-t border-gray-700 mt-12 py-8 bg-gray-900/50">
        <div className="container mx-auto px-6">
          {/* Technology Stack */}
          <div className="mb-6">
            <h3 className="text-center text-sm font-semibold text-gray-500 mb-4 uppercase tracking-wider">
              Built with Enterprise-Grade AI Technology
            </h3>
            <div className="flex flex-wrap justify-center gap-3">
              {/* Backend Technologies */}
              <div className="px-4 py-2 bg-gradient-to-r from-orange-600/20 to-red-600/20 border border-orange-500/40 rounded-lg hover:scale-105 transition-transform">
                <div className="flex items-center space-x-2">
                  <svg className="w-5 h-5 text-orange-400" viewBox="0 0 24 24" fill="currentColor">
                    <path d="M12 0L1.608 6v12L12 24l10.392-6V6L12 0zm-1.21 17.843l-4.134-2.384v-4.764l4.134 2.384v4.764zm0-6.305L6.657 9.154l4.134-2.384 4.133 2.384-4.133 2.384zm1.208 6.305v-4.764l4.134-2.384v4.764l-4.134 2.384z"/>
                  </svg>
                  <div className="text-left">
                    <p className="text-xs font-bold text-orange-300">YOLOv8</p>
                    <p className="text-[10px] text-gray-400">Object Detection</p>
                  </div>
                </div>
              </div>
              
              <div className="px-4 py-2 bg-gradient-to-r from-purple-600/20 to-pink-600/20 border border-purple-500/40 rounded-lg hover:scale-105 transition-transform">
                <div className="flex items-center space-x-2">
                  <svg className="w-5 h-5 text-purple-400" fill="currentColor" viewBox="0 0 24 24">
                    <path d="M12 2C6.477 2 2 6.477 2 12s4.477 10 10 10 10-4.477 10-10S17.523 2 12 2zm0 18c-4.411 0-8-3.589-8-8s3.589-8 8-8 8 3.589 8 8-3.589 8-8 8z"/>
                    <path d="M12 6c-3.314 0-6 2.686-6 6s2.686 6 6 6 6-2.686 6-6-2.686-6-6-6z"/>
                  </svg>
                  <div className="text-left">
                    <p className="text-xs font-bold text-purple-300">InsightFace</p>
                    <p className="text-[10px] text-gray-400">ArcFace Recognition</p>
                  </div>
                </div>
              </div>
              
              <div className="px-4 py-2 bg-gradient-to-r from-red-600/20 to-orange-600/20 border border-red-500/40 rounded-lg hover:scale-105 transition-transform">
                <div className="flex items-center space-x-2">
                  <svg className="w-5 h-5 text-red-400" viewBox="0 0 24 24" fill="currentColor">
                    <path d="M12 0L3.184 4.5v7.5C3.184 18.99 7.592 23.436 12 24c4.408-.564 8.816-5.01 8.816-12V4.5L12 0z"/>
                  </svg>
                  <div className="text-left">
                    <p className="text-xs font-bold text-red-300">PyTorch</p>
                    <p className="text-[10px] text-gray-400">Deep Learning</p>
                  </div>
                </div>
              </div>

              {/* Frontend Technologies */}
              <div className="px-4 py-2 bg-gradient-to-r from-cyan-600/20 to-blue-600/20 border border-cyan-500/40 rounded-lg hover:scale-105 transition-transform">
                <div className="flex items-center space-x-2">
                  <svg className="w-5 h-5 text-cyan-400" viewBox="0 0 24 24" fill="currentColor">
                    <path d="M14.23 12.004a2.236 2.236 0 0 1-2.235 2.236 2.236 2.236 0 0 1-2.236-2.236 2.236 2.236 0 0 1 2.235-2.236 2.236 2.236 0 0 1 2.236 2.236zm2.648-10.69c-1.346 0-3.107.96-4.888 2.622-1.78-1.653-3.542-2.602-4.887-2.602-.41 0-.783.093-1.106.278-1.375.793-1.683 3.264-.973 6.365C1.98 8.917 0 10.42 0 12.004c0 1.59 1.99 3.097 5.043 4.03-.704 3.113-.39 5.588.988 6.38.32.187.69.275 1.102.275 1.345 0 3.107-.96 4.888-2.624 1.78 1.654 3.542 2.603 4.887 2.603.41 0 .783-.09 1.106-.275 1.374-.792 1.683-3.263.973-6.365C22.02 15.096 24 13.59 24 12.004c0-1.59-1.99-3.097-5.043-4.032.704-3.11.39-5.587-.988-6.38-.318-.184-.688-.277-1.092-.278zm-.005 1.09v.006c.225 0 .406.044.558.127.666.382.955 1.835.73 3.704-.054.46-.142.945-.25 1.44-.96-.236-2.006-.417-3.107-.534-.66-.905-1.345-1.727-2.035-2.447 1.592-1.48 3.087-2.292 4.105-2.295zm-9.77.02c1.012 0 2.514.808 4.11 2.28-.686.72-1.37 1.537-2.02 2.442-1.107.117-2.154.298-3.113.538-.112-.49-.195-.964-.254-1.42-.23-1.868.054-3.32.714-3.707.19-.09.4-.127.563-.132zm4.882 3.05c.455.468.91.992 1.36 1.564-.44-.02-.89-.034-1.345-.034-.46 0-.915.01-1.36.034.44-.572.895-1.096 1.345-1.565zM12 8.1c.74 0 1.477.034 2.202.093.406.582.802 1.203 1.183 1.86.372.64.71 1.29 1.018 1.946-.308.655-.646 1.31-1.013 1.95-.38.66-.773 1.288-1.18 1.87-.728.063-1.466.098-2.21.098-.74 0-1.477-.035-2.202-.093-.406-.582-.802-1.204-1.183-1.86-.372-.64-.71-1.29-1.018-1.946.303-.657.646-1.313 1.013-1.954.38-.66.773-1.286 1.18-1.868.728-.064 1.466-.098 2.21-.098zm-3.635.254c-.24.377-.48.763-.704 1.16-.225.39-.435.782-.635 1.174-.265-.656-.49-1.31-.676-1.947.64-.15 1.315-.283 2.015-.386zm7.26 0c.695.103 1.365.23 2.006.387-.18.632-.405 1.282-.66 1.933-.2-.39-.41-.783-.64-1.174-.225-.392-.465-.774-.705-1.146zm3.063.675c.484.15.944.317 1.375.498 1.732.74 2.852 1.708 2.852 2.476-.005.768-1.125 1.74-2.857 2.475-.42.18-.88.342-1.355.493-.28-.958-.646-1.956-1.1-2.98.45-1.017.81-2.01 1.085-2.964zm-13.395.004c.278.96.645 1.957 1.1 2.98-.45 1.017-.812 2.01-1.086 2.964-.484-.15-.944-.318-1.37-.5-1.732-.737-2.852-1.706-2.852-2.474 0-.768 1.12-1.742 2.852-2.476.42-.18.88-.342 1.356-.494zm11.678 4.28c.265.657.49 1.312.676 1.948-.64.157-1.316.29-2.016.39.24-.375.48-.762.705-1.158.225-.39.435-.788.636-1.18zm-9.945.02c.2.392.41.783.64 1.175.23.39.465.772.705 1.143-.695-.102-1.365-.23-2.006-.386.18-.63.406-1.282.66-1.933zM17.92 16.32c.112.493.2.968.254 1.423.23 1.868-.054 3.32-.714 3.708-.147.09-.338.128-.563.128-1.012 0-2.514-.807-4.11-2.28.686-.72 1.37-1.536 2.02-2.44 1.107-.118 2.154-.3 3.113-.54zm-11.83.01c.96.234 2.006.415 3.107.532.66.905 1.345 1.727 2.035 2.446-1.595 1.483-3.092 2.295-4.11 2.295-.22-.005-.406-.05-.553-.132-.666-.38-.955-1.834-.73-3.703.054-.46.142-.944.25-1.438zm4.56.64c.44.02.89.034 1.345.034.46 0 .915-.01 1.36-.034-.44.572-.895 1.095-1.345 1.565-.455-.47-.91-.993-1.36-1.565z"/>
                  </svg>
                  <div className="text-left">
                    <p className="text-xs font-bold text-cyan-300">React 18</p>
                    <p className="text-[10px] text-gray-400">Modern UI</p>
                  </div>
                </div>
              </div>

              <div className="px-4 py-2 bg-gradient-to-r from-blue-600/20 to-indigo-600/20 border border-blue-500/40 rounded-lg hover:scale-105 transition-transform">
                <div className="flex items-center space-x-2">
                  <svg className="w-5 h-5 text-blue-400" viewBox="0 0 24 24" fill="currentColor">
                    <path d="M1.125 0C.502 0 0 .502 0 1.125v21.75C0 23.498.502 24 1.125 24h21.75c.623 0 1.125-.502 1.125-1.125V1.125C24 .502 23.498 0 22.875 0zm17.363 9.75c.612 0 1.154.037 1.627.111a6.38 6.38 0 0 1 1.306.34v2.458a3.95 3.95 0 0 0-.643-.361 5.093 5.093 0 0 0-.717-.26 5.453 5.453 0 0 0-1.426-.2c-.3 0-.573.028-.819.086a2.1 2.1 0 0 0-.623.242c-.17.104-.3.229-.393.374a.888.888 0 0 0-.14.49c0 .196.053.373.156.529.104.156.252.304.443.444s.423.276.696.41c.273.135.582.274.926.416.47.197.892.407 1.266.628.374.222.695.473.963.753.268.279.472.598.614.957.142.359.214.776.214 1.253 0 .657-.125 1.21-.373 1.656a3.033 3.033 0 0 1-1.012 1.085 4.38 4.38 0 0 1-1.487.596c-.566.12-1.163.18-1.79.18a9.916 9.916 0 0 1-1.84-.164 5.544 5.544 0 0 1-1.512-.493v-2.63a5.033 5.033 0 0 0 3.237 1.2c.333 0 .624-.03.872-.09.249-.06.456-.144.623-.25.166-.108.29-.234.373-.38a1.023 1.023 0 0 0-.074-1.089 2.12 2.12 0 0 0-.537-.5 5.597 5.597 0 0 0-.807-.444 27.72 27.72 0 0 0-1.007-.436c-.918-.383-1.602-.852-2.053-1.405-.45-.553-.676-1.222-.676-2.005 0-.614.123-1.141.369-1.582.246-.441.58-.804 1.004-1.089a4.494 4.494 0 0 1 1.47-.629 7.536 7.536 0 0 1 1.77-.201zm-15.113.188h9.563v2.166H9.506v9.646H6.789v-9.646H3.375z"/>
                  </svg>
                  <div className="text-left">
                    <p className="text-xs font-bold text-blue-300">TypeScript</p>
                    <p className="text-[10px] text-gray-400">Type Safety</p>
                  </div>
                </div>
              </div>

              <div className="px-4 py-2 bg-gradient-to-r from-green-600/20 to-emerald-600/20 border border-green-500/40 rounded-lg hover:scale-105 transition-transform">
                <div className="flex items-center space-x-2">
                  <Zap className="w-5 h-5 text-green-400" />
                  <div className="text-left">
                    <p className="text-xs font-bold text-green-300">FastAPI</p>
                    <p className="text-[10px] text-gray-400">Async Backend</p>
                  </div>
                </div>
              </div>

              <div className="px-4 py-2 bg-gradient-to-r from-indigo-600/20 to-purple-600/20 border border-indigo-500/40 rounded-lg hover:scale-105 transition-transform">
                <div className="flex items-center space-x-2">
                  <svg className="w-5 h-5 text-indigo-400" viewBox="0 0 24 24" fill="currentColor">
                    <path d="M11.2 11.2v1.6H7.6c.1 1.5 1.3 2.2 2.7 2.2.8 0 1.6-.2 2.3-.7v1.5c-.7.4-1.6.6-2.4.6-2.6 0-4.4-1.6-4.4-4.1 0-2.4 1.6-4.1 4-4.1s4.2 1.7 4.2 4.1v1zM7.6 9.9h2.8c-.1-1.1-.9-1.8-1.9-1.8s-1.8.7-1.9 1.8zM21.5 8.4l-2.9 7.4h-1.9l-2.9-7.4h1.9l1.9 5.4 1.9-5.4h2zm-15-4.3c0 .6-.5 1.1-1.1 1.1s-1.1-.5-1.1-1.1.5-1.1 1.1-1.1 1.1.5 1.1 1.1zM5.5 8.4h1.7v7.4H5.5V8.4z"/>
                  </svg>
                  <div className="text-left">
                    <p className="text-xs font-bold text-indigo-300">WebSocket</p>
                    <p className="text-[10px] text-gray-400">Real-time Stream</p>
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Key Features */}
          <div className="text-center text-gray-400 text-sm space-y-2">
            <div className="flex justify-center items-center space-x-6">
              <div className="flex items-center space-x-1">
                <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
                <span>Millisecond Precision Timestamps</span>
              </div>
              <div className="flex items-center space-x-1">
                <div className="w-2 h-2 bg-blue-500 rounded-full animate-pulse"></div>
                <span>Ensemble AI Detection</span>
              </div>
              <div className="flex items-center space-x-1">
                <div className="w-2 h-2 bg-purple-500 rounded-full animate-pulse"></div>
                <span>ArcFace Embeddings</span>
              </div>
            </div>
            <p className="text-xs text-gray-500">
              512x512 High-Quality Captures • GPU Accelerated Processing • Multi-Resolution Analysis
            </p>
          </div>
        </div>
      </footer>
    </div>
  );
}

export default App;
