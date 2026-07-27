import React, { useMemo } from 'react';
import { MapPin, Eye } from 'lucide-react';

interface AttentionHeatmapProps {
  faceGallery: any[];
  videoWidth?: number;
  videoHeight?: number;
}

const AttentionHeatmap: React.FC<AttentionHeatmapProps> = ({ 
  faceGallery, 
  videoWidth = 1920, 
  videoHeight = 1080 
}) => {
  // Calculate heatmap data from bbox positions
  const heatmapData = useMemo(() => {
    // Create a grid (divide video into cells)
    const gridSize = 50; // 50x50 pixel cells
    const gridCols = Math.ceil(videoWidth / gridSize);
    const gridRows = Math.ceil(videoHeight / gridSize);
    
    // Initialize grid with zeros
    const grid: number[][] = Array(gridRows).fill(0).map(() => Array(gridCols).fill(0));
    
    // Count face occurrences in each grid cell
    faceGallery.forEach(face => {
      if (face.bbox && Array.isArray(face.bbox) && face.bbox.length === 4) {
        const [x1, y1, x2, y2] = face.bbox;
        const centerX = (x1 + x2) / 2;
        const centerY = (y1 + y2) / 2;
        
        const col = Math.floor(centerX / gridSize);
        const row = Math.floor(centerY / gridSize);
        
        if (row >= 0 && row < gridRows && col >= 0 && col < gridCols) {
          grid[row][col]++;
        }
      }
    });
    
    // Find max value for normalization
    const maxValue = Math.max(...grid.flat());
    
    // Convert to heatmap points
    const points: { x: number; y: number; intensity: number }[] = [];
    for (let row = 0; row < gridRows; row++) {
      for (let col = 0; col < gridCols; col++) {
        if (grid[row][col] > 0) {
          points.push({
            x: (col * gridSize + gridSize / 2) / videoWidth * 100, // Convert to percentage
            y: (row * gridSize + gridSize / 2) / videoHeight * 100,
            intensity: grid[row][col] / maxValue,
          });
        }
      }
    }
    
    return { points, maxValue, gridSize };
  }, [faceGallery, videoWidth, videoHeight]);

  // Find hotspots (top 5 locations)
  const hotspots = useMemo(() => {
    return heatmapData.points
      .sort((a, b) => b.intensity - a.intensity)
      .slice(0, 5)
      .map((point, index) => ({
        ...point,
        rank: index + 1,
      }));
  }, [heatmapData]);

  if (faceGallery.length === 0) {
    return null;
  }

  return (
    <div className="bg-gray-800/50 rounded-xl p-6 space-y-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-2">
          <Eye className="w-5 h-5 text-orange-400" />
          <h3 className="text-lg font-semibold text-white">Attention Heatmap</h3>
        </div>
        <span className="text-sm text-gray-400">
          {heatmapData.points.length} hotspots
        </span>
      </div>

      <p className="text-sm text-gray-400">
        Visual map showing where faces appeared most frequently in the frame
      </p>

      {/* Heatmap Visualization */}
      <div className="relative bg-gray-900 rounded-lg overflow-hidden" style={{ paddingBottom: '56.25%' }}>
        {/* 16:9 aspect ratio container */}
        <div className="absolute inset-0 flex items-center justify-center">
          <svg
            viewBox="0 0 100 56.25"
            className="w-full h-full"
            style={{ background: 'linear-gradient(to bottom, #1a1a2e 0%, #16213e 100%)' }}
          >
            {/* Grid lines */}
            <defs>
              <pattern id="grid" width="10" height="5.625" patternUnits="userSpaceOnUse">
                <path d="M 10 0 L 0 0 0 5.625" fill="none" stroke="rgba(255,255,255,0.05)" strokeWidth="0.1" />
              </pattern>
            </defs>
            <rect width="100" height="56.25" fill="url(#grid)" />

            {/* Heatmap points */}
            {heatmapData.points.map((point, index) => {
              const radius = 5 + point.intensity * 10; // 5-15 units radius
              const opacity = 0.2 + point.intensity * 0.6; // 0.2-0.8 opacity
              
              // Color gradient from blue (cold) to red (hot)
              const getHeatColor = (intensity: number) => {
                if (intensity < 0.33) return '#3b82f6'; // Blue
                if (intensity < 0.66) return '#f59e0b'; // Amber
                return '#ef4444'; // Red
              };

              return (
                <g key={index}>
                  {/* Outer glow */}
                  <circle
                    cx={point.x}
                    cy={point.y}
                    r={radius * 1.5}
                    fill={getHeatColor(point.intensity)}
                    opacity={opacity * 0.3}
                    filter="blur(2px)"
                  />
                  {/* Core */}
                  <circle
                    cx={point.x}
                    cy={point.y}
                    r={radius}
                    fill={getHeatColor(point.intensity)}
                    opacity={opacity}
                  />
                </g>
              );
            })}

            {/* Hotspot markers (top 5) */}
            {hotspots.map((hotspot) => (
              <g key={`hotspot-${hotspot.rank}`}>
                <circle
                  cx={hotspot.x}
                  cy={hotspot.y}
                  r="1.5"
                  fill="white"
                  stroke="#f59e0b"
                  strokeWidth="0.3"
                />
                <text
                  x={hotspot.x}
                  y={hotspot.y - 3}
                  textAnchor="middle"
                  fill="white"
                  fontSize="2"
                  fontWeight="bold"
                  style={{ textShadow: '0 0 3px rgba(0,0,0,0.8)' }}
                >
                  #{hotspot.rank}
                </text>
              </g>
            ))}
          </svg>
        </div>
      </div>

      {/* Hotspot Details */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        {hotspots.map((hotspot) => (
          <div
            key={hotspot.rank}
            className="bg-gray-900/50 rounded-lg p-3 border border-gray-700 hover:border-orange-500/50 transition-colors"
          >
            <div className="flex items-center justify-between">
              <div className="flex items-center space-x-2">
                <MapPin className="w-4 h-4 text-orange-400" />
                <span className="text-sm font-semibold text-white">
                  Hotspot #{hotspot.rank}
                </span>
              </div>
              <span className="text-xs text-gray-400">
                {(hotspot.intensity * 100).toFixed(0)}% intensity
              </span>
            </div>
            <p className="text-xs text-gray-500 mt-1">
              Position: ({hotspot.x.toFixed(1)}%, {hotspot.y.toFixed(1)}%)
            </p>
          </div>
        ))}
      </div>

      {/* Legend */}
      <div className="flex items-center justify-center space-x-6 pt-2">
        <div className="flex items-center space-x-2">
          <div className="w-3 h-3 rounded-full bg-blue-500"></div>
          <span className="text-xs text-gray-400">Low Activity</span>
        </div>
        <div className="flex items-center space-x-2">
          <div className="w-3 h-3 rounded-full bg-amber-500"></div>
          <span className="text-xs text-gray-400">Medium Activity</span>
        </div>
        <div className="flex items-center space-x-2">
          <div className="w-3 h-3 rounded-full bg-red-500"></div>
          <span className="text-xs text-gray-400">High Activity</span>
        </div>
      </div>

      <div className="flex items-center space-x-2 pt-2 text-xs text-gray-500">
        <Eye className="w-3.5 h-3.5" />
        <span>
          Heatmap based on face position data • Larger/brighter circles = more activity
        </span>
      </div>
    </div>
  );
};

export default AttentionHeatmap;
