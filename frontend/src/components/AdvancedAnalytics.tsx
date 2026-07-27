import React, { useState } from 'react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { Download, FileJson, FileSpreadsheet, TrendingUp, Clock, Users, Award } from 'lucide-react';
import { formatTimestampMs, formatDuration } from '../utils/timestamp';

interface AnalyticsData {
  totalDetections: number;
  uniqueFaces: number;
  averageConfidence: number;
  duration: number;
  fps: number;
  recognizedFaces: {
    name: string;
    count: number;
    avgConfidence: number;
    firstSeen: number;
    lastSeen: number;
  }[];
  confidenceDistribution: {
    range: string;
    count: number;
  }[];
  timeline: {
    timestamp: number;
    faceCount: number;
    recognizedNames: string[];
  }[];
}

interface AdvancedAnalyticsProps {
  sessionId?: string;
  analyticsData?: AnalyticsData;
  onExport?: (format: 'json' | 'csv') => void;
}

const AdvancedAnalytics: React.FC<AdvancedAnalyticsProps> = ({ 
  sessionId, 
  analyticsData,
  onExport 
}) => {
  const [selectedView, setSelectedView] = useState<'overview' | 'timeline' | 'faces'>('overview');

  // Mock data for demonstration (replace with actual data from props)
  const mockData: AnalyticsData = analyticsData || {
    totalDetections: 0,
    uniqueFaces: 0,
    averageConfidence: 0,
    duration: 0,
    fps: 0,
    recognizedFaces: [],
    confidenceDistribution: [
      { range: '0.0-0.2', count: 0 },
      { range: '0.2-0.4', count: 0 },
      { range: '0.4-0.6', count: 0 },
      { range: '0.6-0.8', count: 0 },
      { range: '0.8-1.0', count: 0 },
    ],
    timeline: [],
  };

  const handleExport = (format: 'json' | 'csv') => {
    if (onExport) {
      onExport(format);
      return;
    }

    // Default export behavior
    if (format === 'json') {
      const dataStr = JSON.stringify(mockData, null, 2);
      const dataUri = 'data:application/json;charset=utf-8,' + encodeURIComponent(dataStr);
      const exportFileDefaultName = `analytics_${sessionId || 'session'}_${Date.now()}.json`;
      
      const linkElement = document.createElement('a');
      linkElement.setAttribute('href', dataUri);
      linkElement.setAttribute('download', exportFileDefaultName);
      linkElement.click();
    } else if (format === 'csv') {
      // Generate CSV for timeline data
      let csv = 'Timestamp,Timestamp_Formatted,Face_Count,Recognized_Names\n';
      mockData.timeline.forEach(row => {
        csv += `${row.timestamp},${formatTimestampMs(row.timestamp)},${row.faceCount},"${row.recognizedNames.join(', ')}"\n`;
      });
      
      const dataUri = 'data:text/csv;charset=utf-8,' + encodeURIComponent(csv);
      const exportFileDefaultName = `timeline_${sessionId || 'session'}_${Date.now()}.csv`;
      
      const linkElement = document.createElement('a');
      linkElement.setAttribute('href', dataUri);
      linkElement.setAttribute('download', exportFileDefaultName);
      linkElement.click();
    }
  };

  return (
    <div className="space-y-6">
      {/* Header with Export Buttons */}
      <div className="flex items-center justify-between">
        <h2 className="text-xl font-bold text-white flex items-center space-x-2">
          <TrendingUp className="w-6 h-6 text-blue-400" />
          <span>Advanced Analytics</span>
        </h2>
        
        <div className="flex items-center space-x-2">
          <button
            onClick={() => handleExport('json')}
            className="px-3 py-2 bg-blue-600 hover:bg-blue-700 rounded-lg text-sm font-medium flex items-center space-x-2 transition-colors"
          >
            <FileJson className="w-4 h-4" />
            <span>Export JSON</span>
          </button>
          <button
            onClick={() => handleExport('csv')}
            className="px-3 py-2 bg-green-600 hover:bg-green-700 rounded-lg text-sm font-medium flex items-center space-x-2 transition-colors"
          >
            <FileSpreadsheet className="w-4 h-4" />
            <span>Export CSV</span>
          </button>
        </div>
      </div>

      {/* View Selector */}
      <div className="flex space-x-2 bg-gray-800/50 rounded-lg p-1">
        {(['overview', 'timeline', 'faces'] as const).map(view => (
          <button
            key={view}
            onClick={() => setSelectedView(view)}
            className={`flex-1 px-4 py-2 rounded-md text-sm font-medium transition-all ${
              selectedView === view
                ? 'bg-blue-600 text-white'
                : 'text-gray-400 hover:text-white hover:bg-gray-700/50'
            }`}
          >
            {view.charAt(0).toUpperCase() + view.slice(1)}
          </button>
        ))}
      </div>

      {/* Overview Tab */}
      {selectedView === 'overview' && (
        <div className="space-y-4">
          {/* Summary Cards */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="bg-gray-800/50 rounded-xl p-4 border border-gray-700">
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs text-gray-400">Total Detections</span>
                <Users className="w-4 h-4 text-blue-400" />
              </div>
              <div className="text-2xl font-bold text-white">{mockData.totalDetections.toLocaleString()}</div>
            </div>

            <div className="bg-gray-800/50 rounded-xl p-4 border border-gray-700">
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs text-gray-400">Unique Faces</span>
                <Award className="w-4 h-4 text-green-400" />
              </div>
              <div className="text-2xl font-bold text-white">{mockData.uniqueFaces}</div>
            </div>

            <div className="bg-gray-800/50 rounded-xl p-4 border border-gray-700">
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs text-gray-400">Avg Confidence</span>
                <TrendingUp className="w-4 h-4 text-yellow-400" />
              </div>
              <div className="text-2xl font-bold text-white">
                {(mockData.averageConfidence * 100).toFixed(1)}%
              </div>
            </div>

            <div className="bg-gray-800/50 rounded-xl p-4 border border-gray-700">
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs text-gray-400">Duration</span>
                <Clock className="w-4 h-4 text-purple-400" />
              </div>
              <div className="text-2xl font-bold text-white">
                {formatDuration(mockData.duration)}
              </div>
            </div>
          </div>

          {/* Confidence Distribution */}
          <div className="bg-gray-800/50 rounded-xl p-6 border border-gray-700">
            <h3 className="text-lg font-semibold text-white mb-4">Detection Confidence Distribution</h3>
            <ResponsiveContainer width="100%" height={250}>
              <BarChart data={mockData.confidenceDistribution}>
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                <XAxis dataKey="range" stroke="#9ca3af" />
                <YAxis stroke="#9ca3af" />
                <Tooltip 
                  contentStyle={{ 
                    backgroundColor: '#1f2937', 
                    border: '1px solid #374151',
                    borderRadius: '8px'
                  }}
                />
                <Bar dataKey="count" fill="#3b82f6" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {/* Timeline Tab */}
      {selectedView === 'timeline' && (
        <div className="bg-gray-800/50 rounded-xl p-6 border border-gray-700">
          <h3 className="text-lg font-semibold text-white mb-4">Detection Timeline</h3>
          {mockData.timeline.length > 0 ? (
            <div className="space-y-2 max-h-96 overflow-y-auto">
              {mockData.timeline.map((entry, index) => (
                <div key={index} className="flex items-center justify-between p-3 bg-gray-900/50 rounded-lg">
                  <div className="flex items-center space-x-4">
                    <span className="text-sm font-mono text-blue-400">
                      {formatTimestampMs(entry.timestamp)}
                    </span>
                    <span className="text-sm text-gray-300">
                      {entry.faceCount} {entry.faceCount === 1 ? 'face' : 'faces'}
                    </span>
                  </div>
                  {entry.recognizedNames.length > 0 && (
                    <div className="flex flex-wrap gap-1">
                      {entry.recognizedNames.map((name, i) => (
                        <span key={i} className="px-2 py-1 bg-green-500/20 text-green-300 rounded text-xs">
                          {name}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          ) : (
            <p className="text-center text-gray-500 py-8">No timeline data available</p>
          )}
        </div>
      )}

      {/* Faces Tab */}
      {selectedView === 'faces' && (
        <div className="bg-gray-800/50 rounded-xl p-6 border border-gray-700">
          <h3 className="text-lg font-semibold text-white mb-4">Recognized Faces Statistics</h3>
          {mockData.recognizedFaces.length > 0 ? (
            <div className="space-y-3">
              {mockData.recognizedFaces.map((face, index) => (
                <div key={index} className="p-4 bg-gray-900/50 rounded-lg">
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-lg font-semibold text-white">{face.name}</span>
                    <span className="text-sm text-gray-400">{face.count} appearances</span>
                  </div>
                  <div className="grid grid-cols-3 gap-4 text-sm">
                    <div>
                      <span className="text-gray-500">Avg Confidence:</span>
                      <span className="ml-2 text-green-400 font-semibold">
                        {(face.avgConfidence * 100).toFixed(1)}%
                      </span>
                    </div>
                    <div>
                      <span className="text-gray-500">First Seen:</span>
                      <span className="ml-2 text-blue-400 font-mono">
                        {formatTimestampMs(face.firstSeen)}
                      </span>
                    </div>
                    <div>
                      <span className="text-gray-500">Last Seen:</span>
                      <span className="ml-2 text-blue-400 font-mono">
                        {formatTimestampMs(face.lastSeen)}
                      </span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-center text-gray-500 py-8">No recognized faces data available</p>
          )}
        </div>
      )}

      {/* Export Info */}
      <div className="bg-blue-500/10 border border-blue-500/20 rounded-lg p-4">
        <h4 className="text-sm font-semibold text-blue-300 mb-2 flex items-center space-x-2">
          <Download className="w-4 h-4" />
          <span>Export Options</span>
        </h4>
        <ul className="text-xs text-gray-400 space-y-1">
          <li>• <strong>JSON Export:</strong> Complete analytics data with all metrics and timestamps</li>
          <li>• <strong>CSV Export:</strong> Timeline data with millisecond-precision timestamps for spreadsheet analysis</li>
          <li>• All timestamps include millisecond precision (MM:SS.mmm format)</li>
        </ul>
      </div>
    </div>
  );
};

export default AdvancedAnalytics;
