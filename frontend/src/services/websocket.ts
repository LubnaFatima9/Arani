const WS_URL = import.meta.env.VITE_WS_URL || 'ws://localhost:8000';

export type MessageHandler = (data: any) => void;

export class WebSocketService {
  private ws: WebSocket | null = null;
  private handlers: Set<MessageHandler> = new Set();
  private reconnectAttempts = 0;
  private maxReconnectAttempts = 5;
  private reconnectDelay = 2000;

  connect(endpoint: string): Promise<void> {
    return new Promise((resolve, reject) => {
      try {
        this.ws = new WebSocket(`${WS_URL}${endpoint}`);

        this.ws.onopen = () => {
          console.log('WebSocket connected');
          this.reconnectAttempts = 0;
          resolve();
        };

        this.ws.onmessage = (event) => {
          try {
            const data = JSON.parse(event.data);
            this.handlers.forEach(handler => handler(data));
          } catch (error) {
            console.error('Failed to parse WebSocket message:', error);
          }
        };

        this.ws.onerror = (error) => {
          console.error('WebSocket error:', error);
          reject(error);
        };

        this.ws.onclose = () => {
          console.log('WebSocket disconnected');
          this.attemptReconnect(endpoint);
        };
      } catch (error) {
        reject(error);
      }
    });
  }

  private attemptReconnect(endpoint: string) {
    if (this.reconnectAttempts < this.maxReconnectAttempts) {
      this.reconnectAttempts++;
      console.log(`Attempting to reconnect... (${this.reconnectAttempts}/${this.maxReconnectAttempts})`);
      
      setTimeout(() => {
        this.connect(endpoint).catch(console.error);
      }, this.reconnectDelay);
    }
  }

  send(data: any) {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(data));
    } else {
      console.error('WebSocket is not connected');
    }
  }

  onMessage(handler: MessageHandler) {
    this.handlers.add(handler);
  }

  offMessage(handler: MessageHandler) {
    this.handlers.delete(handler);
  }

  disconnect() {
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
    this.handlers.clear();
  }

  isConnected(): boolean {
    return this.ws !== null && this.ws.readyState === WebSocket.OPEN;
  }
}

// Video processing WebSocket
export class VideoWebSocket extends WebSocketService {
  async startProcessing(sessionId: string, videoPath: string) {
    await this.connect(`/ws/process-video/${sessionId}`);
    this.send({ video_path: videoPath });
  }
}

// Webcam WebSocket
export class WebcamWebSocket extends WebSocketService {
  async startWebcam(sessionId: string) {
    await this.connect(`/ws/webcam/${sessionId}`);
  }

  sendFrame(frameData: string) {
    this.send({ frame: frameData });
  }

  stop() {
    this.send({ action: 'stop' });
    this.disconnect();
  }
}
