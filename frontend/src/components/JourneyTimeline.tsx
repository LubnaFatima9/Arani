import React from 'react';
import { Clock, User } from 'lucide-react';

interface JourneyTimelineProps {
  faceGallery: any[];
  videoDuration?: number;
}

const JourneyTimeline: React.FC<JourneyTimelineProps> = ({ faceGallery, videoDuration }) => {
  if (faceGallery.length === 0) return null;

  // Group faces by person (track_id or name)
  const journeys = new Map<string, {
    name: string;
    track_id: number;
    first_seen: number;
    last_seen: number;
    total_duration: number;
    age?: number;
    gender?: string;
    confidence?: number;
  }>();

  faceGallery.forEach(face => {
    const key = face.name || `ID:${face.track_id}`;
    const existing = journeys.get(key);
    
    if (existing) {
      existing.first_seen = Math.min(existing.first_seen, face.timestamp);
      existing.last_seen = Math.max(existing.last_seen, face.timestamp);
      existing.total_duration = existing.last_seen - existing.first_seen;
    } else {
      journeys.set(key, {
        name: face.name || `Person ${face.track_id}`,
        track_id: face.track_id,
        first_seen: face.timestamp,
        last_seen: face.timestamp,
        total_duration: 0,
        age: face.age,
        gender: face.gender,
        confidence: face.confidence
      });
    }
  });

  // Sort by first appearance
  const sortedJourneys = Array.from(journeys.values()).sort((a, b) => a.first_seen - b.first_seen);
  
  // Calculate video duration if not provided
  const maxTime = videoDuration || Math.max(...faceGallery.map(f => f.timestamp));

  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  };

  const formatDuration = (seconds: number) => {
    if (seconds < 60) return `${Math.floor(seconds)}s`;
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}m ${secs}s`;
  };

  return (
    <div className="bg-gray-800/50 rounded-xl p-5 space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="text-lg font-semibold text-white flex items-center space-x-2">
          <Clock className="w-5 h-5 text-blue-400" />
          <span>Journey Timeline</span>
        </h3>
        <span className="text-sm text-gray-400">
          {sortedJourneys.length} {sortedJourneys.length === 1 ? 'person' : 'people'}
        </span>
      </div>

      <div className="space-y-3">
        {sortedJourneys.map((journey) => {
          const startPercent = (journey.first_seen / maxTime) * 100;
          const widthPercent = ((journey.last_seen - journey.first_seen) / maxTime) * 100 || 2; // Min 2% width for visibility

          return (
            <div key={journey.track_id} className="space-y-1.5">
              {/* Person info */}
              <div className="flex items-center justify-between text-sm">
                <div className="flex items-center space-x-2">
                  <User className="w-4 h-4 text-purple-400" />
                  <span className="font-semibold text-purple-300">{journey.name}</span>
                  {(journey.gender || journey.age) && (
                    <span className="text-xs text-blue-400">
                      {journey.gender}{journey.gender && journey.age ? ', ' : ''}{journey.age ? `~${journey.age}` : ''}
                    </span>
                  )}
                </div>
                <div className="flex items-center space-x-3 text-xs text-gray-400">
                  <span>{formatTime(journey.first_seen)} → {formatTime(journey.last_seen)}</span>
                  <span className="text-green-400 font-medium">
                    {formatDuration(journey.total_duration)} duration
                  </span>
                </div>
              </div>

              {/* Timeline bar */}
              <div className="relative h-8 bg-gray-700/50 rounded-lg overflow-hidden">
                {/* Background grid */}
                <div className="absolute inset-0 flex">
                  {[...Array(10)].map((_, i) => (
                    <div key={i} className="flex-1 border-r border-gray-600/30" />
                  ))}
                </div>

                {/* Journey segment */}
                <div
                  className="absolute h-full bg-gradient-to-r from-purple-500 to-blue-500 opacity-80 hover:opacity-100 transition-opacity rounded flex items-center justify-center"
                  style={{
                    left: `${startPercent}%`,
                    width: `${Math.max(widthPercent, 2)}%`
                  }}
                  title={`${journey.name}: ${formatTime(journey.first_seen)} - ${formatTime(journey.last_seen)}`}
                >
                  {widthPercent > 10 && (
                    <span className="text-xs font-bold text-white drop-shadow-lg">
                      {formatDuration(journey.total_duration)}
                    </span>
                  )}
                </div>

                {/* Start marker */}
                <div
                  className="absolute top-0 bottom-0 w-1 bg-green-400"
                  style={{ left: `${startPercent}%` }}
                  title={`Start: ${formatTime(journey.first_seen)}`}
                />

                {/* End marker */}
                <div
                  className="absolute top-0 bottom-0 w-1 bg-red-400"
                  style={{ left: `${Math.min(startPercent + widthPercent, 100)}%` }}
                  title={`End: ${formatTime(journey.last_seen)}`}
                />
              </div>
            </div>
          );
        })}
      </div>

      {/* Timeline axis */}
      <div className="relative h-6 border-t border-gray-600 pt-2">
        <div className="flex justify-between text-xs text-gray-500">
          {[0, 0.25, 0.5, 0.75, 1].map((fraction, i) => (
            <span key={i}>{formatTime(maxTime * fraction)}</span>
          ))}
        </div>
      </div>

      {/* Summary stats */}
      <div className="grid grid-cols-3 gap-3 pt-2 border-t border-gray-700">
        <div className="text-center">
          <p className="text-lg font-bold text-white">
            {formatTime(maxTime)}
          </p>
          <p className="text-xs text-gray-400">Total Duration</p>
        </div>
        <div className="text-center">
          <p className="text-lg font-bold text-purple-400">
            {sortedJourneys.length}
          </p>
          <p className="text-xs text-gray-400">Unique People</p>
        </div>
        <div className="text-center">
          <p className="text-lg font-bold text-blue-400">
            {formatDuration(
              sortedJourneys.reduce((sum, j) => sum + j.total_duration, 0) / 
              Math.max(sortedJourneys.length, 1)
            )}
          </p>
          <p className="text-xs text-gray-400">Avg. Appearance</p>
        </div>
      </div>
    </div>
  );
};

export default JourneyTimeline;
