const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export interface Detection {
  bbox: number[];
  confidence: number;
  method: string;
  name?: string;
  recognition_confidence?: number;
  track_id?: number;
}

export interface ProcessImageResponse {
  face_count: number;
  detections: Detection[];
  recognized_faces: string[];
  processing_time: number;
  image: string;
}

export interface ProcessVideoResponse {
  session_id: string;
  video_path: string;
  status: string;
}

export interface KnownFace {
  id: number;
  name: string;
  image_path: string;
  created_at: string;
}

export const api = {
  // Process image
  processImage: async (file: File): Promise<ProcessImageResponse> => {
    const formData = new FormData();
    formData.append('file', file);

    const response = await fetch(`${API_URL}/api/process-image`, {
      method: 'POST',
      body: formData,
    });

    if (!response.ok) {
      throw new Error('Failed to process image');
    }

    return response.json();
  },

  // Start video processing
  processVideo: async (file: File): Promise<ProcessVideoResponse> => {
    const formData = new FormData();
    formData.append('file', file);

    const response = await fetch(`${API_URL}/api/process-video`, {
      method: 'POST',
      body: formData,
    });

    if (!response.ok) {
      throw new Error('Failed to start video processing');
    }

    return response.json();
  },

  // Register face
  registerFace: async (name: string, file: File): Promise<any> => {
    const formData = new FormData();
    formData.append('name', name);
    formData.append('file', file);

    const response = await fetch(`${API_URL}/api/register-face`, {
      method: 'POST',
      body: formData,
    });

    if (!response.ok) {
      throw new Error('Failed to register face');
    }

    return response.json();
  },

  // Get known faces
  getKnownFaces: async (): Promise<KnownFace[]> => {
    const response = await fetch(`${API_URL}/api/known-faces`);

    if (!response.ok) {
      throw new Error('Failed to fetch known faces');
    }

    const data = await response.json();
    return data.faces;
  },

  // Delete known face
  deleteKnownFace: async (id: number): Promise<void> => {
    const response = await fetch(`${API_URL}/api/known-faces/${id}`, {
      method: 'DELETE',
    });

    if (!response.ok) {
      throw new Error('Failed to delete face');
    }
  },

  // Get session history
  getSessionHistory: async (sessionId: string): Promise<any> => {
    const response = await fetch(`${API_URL}/api/session/${sessionId}/history`);

    if (!response.ok) {
      throw new Error('Failed to fetch session history');
    }

    return response.json();
  },

  // Get session stats
  getSessionStats: async (sessionId: string): Promise<any> => {
    const response = await fetch(`${API_URL}/api/session/${sessionId}/stats`);

    if (!response.ok) {
      throw new Error('Failed to fetch session stats');
    }

    return response.json();
  },

  // Export face gallery as PDF
  exportPDF: async (faceGallery: any[], summary: any, sessionId?: string): Promise<Blob> => {
    const response = await fetch(`${API_URL}/api/export/pdf`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        face_gallery: faceGallery,
        summary: summary,
        session_id: sessionId || `session_${Date.now()}`,
      }),
    });

    if (!response.ok) {
      throw new Error('Failed to generate PDF');
    }

    return response.blob();
  },
};
