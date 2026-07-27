/**
 * Timestamp formatting utilities with millisecond precision
 */

/**
 * Format timestamp with millisecond precision (MM:SS.mmm)
 * @param seconds - Time in seconds (can include decimal for milliseconds)
 * @returns Formatted string like "01:23.456"
 */
export const formatTimestampMs = (seconds: number): string => {
  const mins = Math.floor(seconds / 60);
  const secs = Math.floor(seconds % 60);
  const ms = Math.floor((seconds % 1) * 1000);
  
  return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}.${ms.toString().padStart(3, '0')}`;
};

/**
 * Format timestamp without milliseconds (MM:SS)
 * @param seconds - Time in seconds
 * @returns Formatted string like "01:23"
 */
export const formatTimestamp = (seconds: number): string => {
  const mins = Math.floor(seconds / 60);
  const secs = Math.floor(seconds % 60);
  
  return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
};

/**
 * Format timestamp with frame number (MM:SS.mmm [Frame XXXX])
 * @param seconds - Time in seconds
 * @param frameNumber - Frame number (optional)
 * @param fps - Frames per second (optional, for calculation)
 * @returns Formatted string like "01:23.456 [Frame 2504]"
 */
export const formatTimestampWithFrame = (
  seconds: number, 
  frameNumber?: number, 
  fps?: number
): string => {
  const timeStr = formatTimestampMs(seconds);
  
  if (frameNumber !== undefined) {
    return `${timeStr} [Frame ${frameNumber}]`;
  } else if (fps !== undefined) {
    const calculatedFrame = Math.floor(seconds * fps);
    return `${timeStr} [Frame ${calculatedFrame}]`;
  }
  
  return timeStr;
};

/**
 * Parse timestamp string to seconds
 * @param timestamp - String like "01:23.456" or "01:23"
 * @returns Time in seconds
 */
export const parseTimestamp = (timestamp: string): number => {
  const parts = timestamp.split(':');
  if (parts.length !== 2) return 0;
  
  const mins = parseInt(parts[0]);
  const secParts = parts[1].split('.');
  const secs = parseInt(secParts[0]);
  const ms = secParts.length > 1 ? parseInt(secParts[1]) : 0;
  
  return mins * 60 + secs + ms / 1000;
};

/**
 * Format duration (total time) in human-readable format
 * @param seconds - Duration in seconds
 * @returns Formatted string like "5m 23s" or "1h 5m 23s"
 */
export const formatDuration = (seconds: number): string => {
  const hours = Math.floor(seconds / 3600);
  const mins = Math.floor((seconds % 3600) / 60);
  const secs = Math.floor(seconds % 60);
  
  if (hours > 0) {
    return `${hours}h ${mins}m ${secs}s`;
  } else if (mins > 0) {
    return `${mins}m ${secs}s`;
  } else {
    return `${secs}s`;
  }
};

/**
 * Get timestamp precision level
 * @param timestamp - Timestamp in seconds
 * @returns Precision level: 'second', 'millisecond', or 'microsecond'
 */
export const getTimestampPrecision = (timestamp: number): string => {
  const decimal = timestamp % 1;
  
  if (decimal === 0) return 'second';
  
  const microseconds = Math.round(decimal * 1000000);
  const milliseconds = Math.round(decimal * 1000);
  
  if (microseconds % 1000 !== 0) return 'microsecond';
  if (milliseconds !== 0) return 'millisecond';
  
  return 'second';
};
