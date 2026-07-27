import React from 'react';
import { Users, TrendingUp } from 'lucide-react';

interface InteractionDetectionProps {
  faceGallery: any[];
}

const InteractionDetection: React.FC<InteractionDetectionProps> = ({ faceGallery }) => {
  if (faceGallery.length < 2) return null; // Need at least 2 people for interactions

  // Calculate proximity-based interactions
  // Group faces by timestamp intervals (1 second)
  const timeIntervals = new Map<number, any[]>();

  const calculateDistance = (bbox1: any, bbox2: any) => {
    // Calculate center points
    const center1 = {
      x: (bbox1[0] + bbox1[2]) / 2,
      y: (bbox1[1] + bbox1[3]) / 2
    };
    const center2 = {
      x: (bbox2[0] + bbox2[2]) / 2,
      y: (bbox2[1] + bbox2[3]) / 2
    };
    
    // Euclidean distance
    return Math.sqrt(
      Math.pow(center2.x - center1.x, 2) + 
      Math.pow(center2.y - center1.y, 2)
    );
  };

  // Analyze each time interval
  const interactionMap = new Map<string, {
    person1: string;
    person2: string;
    distances: number[];
    count: number;
  }>();

  timeIntervals.forEach(facesInInterval => {
    if (facesInInterval.length < 2) return;

    // Check all pairs in this interval
    for (let i = 0; i < facesInInterval.length; i++) {
      for (let j = i + 1; j < facesInInterval.length; j++) {
        const face1 = facesInInterval[i];
        const face2 = facesInInterval[j];
        
        // Skip if same person
        if (face1.track_id === face2.track_id) continue;

        const distance = calculateDistance(face1.bbox || [0,0,100,100], face2.bbox || [0,0,100,100]);
        
        // Consider it an interaction if distance is less than 300 pixels (close together)
        if (distance < 300) {
          const name1 = face1.name || `Person ${face1.track_id}`;
          const name2 = face2.name || `Person ${face2.track_id}`;
          
          // Create consistent key (sort names alphabetically)
          const pairKey = [name1, name2].sort().join('-');
          
          if (!interactionMap.has(pairKey)) {
            interactionMap.set(pairKey, {
              person1: name1 < name2 ? name1 : name2,
              person2: name1 < name2 ? name2 : name1,
              distances: [],
              count: 0
            });
          }
          
          const interaction = interactionMap.get(pairKey)!;
          interaction.distances.push(distance);
          interaction.count++;
        }
      }
    }
  });

  // Convert to array and calculate averages
  const interactionsList = Array.from(interactionMap.values())
    .map(interaction => ({
      person1: interaction.person1,
      person2: interaction.person2,
      count: interaction.count,
      avgDistance: interaction.distances.reduce((a, b) => a + b, 0) / interaction.distances.length
    }))
    .sort((a, b) => b.count - a.count); // Sort by interaction count

  if (interactionsList.length === 0) {
    return (
      <div className="bg-gradient-to-br from-gray-900/50 to-gray-800/50 rounded-xl p-6 space-y-3 border border-gray-700">
        <div className="flex items-center space-x-3">
          <div className="p-2 bg-gray-700 rounded-lg">
            <Users className="w-6 h-6 text-gray-400" />
          </div>
          <div>
            <h3 className="text-lg font-semibold text-white">No Close Interactions Detected</h3>
            <p className="text-sm text-gray-400">
              People in the video maintained social distance and weren't captured together in close proximity.
            </p>
          </div>
        </div>
      </div>
    );
  }

  const totalInteractions = interactionsList.reduce((sum, i) => sum + i.count, 0);

  return (
    <div className="bg-gradient-to-br from-green-900/30 to-emerald-900/20 rounded-xl p-6 space-y-4 border-2 border-green-500/40 shadow-xl">
      <div className="flex items-center justify-between">
        <h3 className="text-xl font-bold text-white flex items-center space-x-3">
          <div className="p-2 bg-gradient-to-br from-green-600 to-emerald-600 rounded-lg animate-pulse">
            <Users className="w-6 h-6 text-white" />
          </div>
          <span>👥 People Interactions Found!</span>
        </h3>
        <div className="px-4 py-2 bg-green-500/20 border border-green-400/40 rounded-full">
          <span className="text-lg font-bold text-green-300">
            {totalInteractions} times
          </span>
        </div>
      </div>
      
      <p className="text-gray-300 text-sm">
        We detected {interactionsList.length} {interactionsList.length === 1 ? 'pair' : 'pairs'} of people interacting closely in the video.
      </p>

      <div className="grid gap-3">
        {interactionsList.slice(0, 8).map((interaction, index) => {
          const proximityLevel = 
            interaction.avgDistance < 150 ? 'Very Close' :
            interaction.avgDistance < 200 ? 'Close' :
            interaction.avgDistance < 250 ? 'Moderate' : 'Distant';
          
          const proximityColor = 
            interaction.avgDistance < 150 ? 'text-red-400' :
            interaction.avgDistance < 200 ? 'text-orange-400' :
            interaction.avgDistance < 250 ? 'text-yellow-400' : 'text-green-400';

          return (
            <div
              key={index}
              className="bg-gray-900/50 rounded-lg p-3 border border-gray-700 hover:border-green-500/50 transition-colors"
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-2">
                  <div className="flex items-center space-x-1">
                    <span className="text-sm font-semibold text-purple-300">
                      {interaction.person1}
                    </span>
                    <span className="text-gray-500">⟷</span>
                    <span className="text-sm font-semibold text-blue-300">
                      {interaction.person2}
                    </span>
                  </div>
                </div>
                <div className="flex items-center space-x-3 text-xs">
                  <span className={`font-medium ${proximityColor}`}>
                    {proximityLevel}
                  </span>
                  <span className="text-green-400 font-bold">
                    {interaction.count}s
                  </span>
                </div>
              </div>

              {/* Interaction bar */}
              <div className="mt-2 h-1.5 bg-gray-700 rounded-full overflow-hidden">
                <div
                  className="h-full bg-gradient-to-r from-green-500 to-blue-500"
                  style={{ 
                    width: `${Math.min((interaction.count / totalInteractions) * 100, 100)}%` 
                  }}
                />
              </div>
            </div>
          );
        })}
      </div>

      {/* Summary stats */}
      <div className="grid grid-cols-3 gap-3 pt-3 border-t border-gray-700">
        <div className="text-center">
          <p className="text-lg font-bold text-green-400">
            {interactionsList.length}
          </p>
          <p className="text-xs text-gray-400">Unique Pairs</p>
        </div>
        <div className="text-center">
          <p className="text-lg font-bold text-white">
            {totalInteractions}s
          </p>
          <p className="text-xs text-gray-400">Total Time</p>
        </div>
        <div className="text-center">
          <p className="text-lg font-bold text-blue-400">
            {(totalInteractions / Math.max(interactionsList.length, 1)).toFixed(1)}s
          </p>
          <p className="text-xs text-gray-400">Avg per Pair</p>
        </div>
      </div>

      <div className="flex items-center space-x-2 pt-2 px-3 py-2 bg-green-900/20 rounded-lg border border-green-500/30">
        <TrendingUp className="w-4 h-4 text-green-400" />
        <span className="text-sm text-green-200">
          💡 <strong>Tip:</strong> Close interactions mean people were within 300 pixels (about 2-3 feet) in the video frame.
        </span>
      </div>
    </div>
  );
};

export default InteractionDetection;
