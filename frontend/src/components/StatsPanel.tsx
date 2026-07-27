import React, { useEffect, useState } from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, AreaChart, Area } from 'recharts';
import { Users, TrendingUp, Zap, Clock, User, Timer, CheckCircle, Activity } from 'lucide-react';
import { formatTimestampMs } from '../utils/timestamp';

interface StatsProps {
  stats: {
    faceCount: number;
    fps: number;
    uniqueFaces: number;
    processingTime: number;
  };
  recognizedFaces: string[];
}

const StatsPanel: React.FC<StatsProps> = ({ stats, recognizedFaces }) => {
  const [fpsHistory, setFpsHistory] = useState<{ time: number; fps: number }[]>([]);
  const [faceCountHistory, setFaceCountHistory] = useState<{ time: number; count: number }[]>([]);

  useEffect(() => {
    const now = Date.now();
    
    // Update FPS history
    setFpsHistory(prev => {
      const newHistory = [...prev, { time: now, fps: stats.fps }].slice(-20);
      return newHistory;
    });

    // Update face count history
    setFaceCountHistory(prev => {
      const newHistory = [...prev, { time: now, count: stats.faceCount }].slice(-20);
      return newHistory;
    });
  }, [stats]);

  const statCards = [
    {
      title: 'Faces Detected',
      value: stats.faceCount,
      icon: Users,
      color: 'from-blue-500 to-cyan-500',
      suffix: '',
    },
    {
      title: 'Processing Speed',
      value: stats.fps.toFixed(1),
      icon: Zap,
      color: 'from-yellow-500 to-orange-500',
      suffix: 'FPS',
    },
    {
      title: 'Unique Faces',
      value: stats.uniqueFaces,
      icon: TrendingUp,
      color: 'from-green-500 to-emerald-500',
      suffix: '',
    },
    {
      title: 'Processing Time',
      value: (stats.processingTime * 1000).toFixed(0),
      icon: Clock,
      color: 'from-purple-500 to-pink-500',
      suffix: 'ms',
    },
  ];

  return (
    <div className="space-y-6">
      {/* Stat Cards */}
      <div className="grid grid-cols-2 gap-4">
        {statCards.map((stat) => {
          const Icon = stat.icon;
          return (
            <div
              key={stat.title}
              className="bg-gray-800/50 backdrop-blur-lg rounded-xl border border-gray-700 p-4 hover:border-gray-600 transition-all duration-300"
            >
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs text-gray-400 font-medium">{stat.title}</span>
                <div className={`p-2 rounded-lg bg-gradient-to-br ${stat.color}`}>
                  <Icon className="w-3 h-3 text-white" />
                </div>
              </div>
              <div className="flex items-baseline space-x-1">
                <span className="text-2xl font-bold text-white">{stat.value}</span>
                {stat.suffix && <span className="text-sm text-gray-400">{stat.suffix}</span>}
              </div>
            </div>
          );
        })}
      </div>

      {/* FPS Chart */}
      <div className="bg-gray-800/50 backdrop-blur-lg rounded-xl border border-gray-700 p-4">
        <h3 className="text-sm font-semibold text-gray-300 mb-3 flex items-center space-x-2">
          <Zap className="w-4 h-4" />
          <span>Performance Monitor</span>
        </h3>
        <ResponsiveContainer width="100%" height={120}>
          <AreaChart data={fpsHistory}>
            <defs>
              <linearGradient id="fpsGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.8}/>
                <stop offset="95%" stopColor="#3b82f6" stopOpacity={0}/>
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
            <XAxis dataKey="time" hide />
            <YAxis stroke="#9ca3af" tick={{ fontSize: 10 }} />
            <Tooltip 
              contentStyle={{ 
                backgroundColor: '#1f2937', 
                border: '1px solid #374151',
                borderRadius: '8px',
                fontSize: '12px'
              }}
              labelFormatter={() => 'FPS'}
            />
            <Area 
              type="monotone" 
              dataKey="fps" 
              stroke="#3b82f6" 
              fillOpacity={1}
              fill="url(#fpsGradient)"
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>

      {/* Face Count Timeline */}
      <div className="bg-gray-800/50 backdrop-blur-lg rounded-xl border border-gray-700 p-4">
        <h3 className="text-sm font-semibold text-gray-300 mb-3 flex items-center space-x-2">
          <Users className="w-4 h-4" />
          <span>Face Count Timeline</span>
        </h3>
        <ResponsiveContainer width="100%" height={120}>
          <LineChart data={faceCountHistory}>
            <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
            <XAxis dataKey="time" hide />
            <YAxis stroke="#9ca3af" tick={{ fontSize: 10 }} />
            <Tooltip 
              contentStyle={{ 
                backgroundColor: '#1f2937', 
                border: '1px solid #374151',
                borderRadius: '8px',
                fontSize: '12px'
              }}
              labelFormatter={() => 'Faces'}
            />
            <Line 
              type="monotone" 
              dataKey="count" 
              stroke="#10b981" 
              strokeWidth={2}
              dot={false}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>

      {/* Recognized Faces */}
      <div className="bg-gray-800/50 backdrop-blur-lg rounded-xl border border-gray-700 p-4">
        <h3 className="text-sm font-semibold text-gray-300 mb-3 flex items-center space-x-2">
          <User className="w-4 h-4" />
          <span>Recognized Faces ({recognizedFaces.length})</span>
        </h3>
        {recognizedFaces.length > 0 ? (
          <div className="flex flex-wrap gap-2">
            {recognizedFaces.map((name, index) => (
              <div
                key={index}
                className="px-3 py-1.5 bg-gradient-to-r from-green-500/20 to-emerald-500/20 border border-green-500/30 rounded-full text-xs font-medium text-green-300 animate-fade-in"
              >
                {name}
              </div>
            ))}
          </div>
        ) : (
          <p className="text-xs text-gray-500 italic">No faces recognized yet</p>
        )}
      </div>

      {/* AI Capabilities Showcase */}
      <div className="bg-gradient-to-br from-purple-600/10 via-pink-600/10 to-blue-600/10 border border-purple-500/30 rounded-xl p-4">
        <h4 className="text-xs font-semibold text-purple-300 mb-3 flex items-center space-x-2">
          <Activity className="w-4 h-4" />
          <span>AI Capabilities</span>
        </h4>
        <div className="space-y-2">
          <div className="flex items-center space-x-2 text-xs">
            <CheckCircle className="w-3 h-3 text-green-400 flex-shrink-0" />
            <span className="text-gray-300"><span className="text-orange-400 font-semibold">YOLOv8</span> + <span className="text-purple-400 font-semibold">InsightFace</span> Ensemble</span>
          </div>
          <div className="flex items-center space-x-2 text-xs">
            <CheckCircle className="w-3 h-3 text-green-400 flex-shrink-0" />
            <span className="text-gray-300">Millisecond timestamp precision</span>
          </div>
          <div className="flex items-center space-x-2 text-xs">
            <CheckCircle className="w-3 h-3 text-green-400 flex-shrink-0" />
            <span className="text-gray-300">512×512 HQ face captures</span>
          </div>
          <div className="flex items-center space-x-2 text-xs">
            <CheckCircle className="w-3 h-3 text-green-400 flex-shrink-0" />
            <span className="text-gray-300">Adaptive bbox sizing (small-distant faces)</span>
          </div>
          <div className="flex items-center space-x-2 text-xs">
            <CheckCircle className="w-3 h-3 text-green-400 flex-shrink-0" />
            <span className="text-gray-300">ArcFace embeddings (0.45 threshold)</span>
          </div>
          <div className="flex items-center space-x-2 text-xs">
            <CheckCircle className="w-3 h-3 text-green-400 flex-shrink-0" />
            <span className="text-gray-300">Multi-resolution processing</span>
          </div>
          <div className="flex items-center space-x-2 text-xs">
            <CheckCircle className="w-3 h-3 text-green-400 flex-shrink-0" />
            <span className="text-gray-300">Real-time WebSocket streaming</span>
          </div>
          <div className="flex items-center space-x-2 text-xs">
            <CheckCircle className="w-3 h-3 text-green-400 flex-shrink-0" />
            <span className="text-gray-300">JSON/CSV export capabilities</span>
          </div>
        </div>
      </div>

      {/* Performance Info */}
      <div className="bg-gradient-to-r from-blue-500/10 to-purple-500/10 border border-blue-500/20 rounded-xl p-4">
        <h4 className="text-xs font-semibold text-blue-300 mb-2">💡 Performance Tips</h4>
        <ul className="text-xs text-gray-400 space-y-1">
          <li>• Optimal FPS: 20-30 for real-time</li>
          <li>• Good lighting improves accuracy</li>
          <li>• Register faces for recognition</li>
        </ul>
      </div>
    </div>
  );
};

export default StatsPanel;
