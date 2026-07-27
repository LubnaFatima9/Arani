import os
from pydantic_settings import BaseSettings
from typing import List
import torch


class Settings(BaseSettings):
    # Server Configuration
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000
    cors_origins: List[str] = ["http://localhost:5173", "http://localhost:3000"]
    
    # Processing Configuration
    max_video_length: int = 600  # seconds
    detection_confidence: float = 0.15  # Very low for tiny background people
    recognition_threshold: float = 0.35  # Lowered for video frames (worse quality than registration photos)
    max_workers: int = 4
    # Real-time streaming: Process ALL frames at video FPS (like YouTube)
    
    # GPU Configuration
    use_gpu: str = "auto"  # auto, cuda, cpu
    cuda_visible_devices: str = "0"
    
    # Database
    database_path: str = "./face_database.db"
    
    # Directories
    upload_dir: str = "./uploads"
    known_faces_dir: str = "./known_faces"
    
    # Upload Limits
    max_upload_size: int = 100 * 1024 * 1024  # 100MB
    
    class Config:
        env_file = ".env"
        case_sensitive = False
    
    @property
    def device(self) -> str:
        """Auto-detect device (GPU/CPU)"""
        if self.use_gpu == "cpu":
            return "cpu"
        elif self.use_gpu == "cuda":
            return "cuda" if torch.cuda.is_available() else "cpu"
        else:  # auto
            return "cuda" if torch.cuda.is_available() else "cpu"
    
    @property
    def device_name(self) -> str:
        """Get readable device name"""
        if self.device == "cuda":
            return f"GPU ({torch.cuda.get_device_name(0)})"
        return "CPU"


# Create settings instance
settings = Settings()

# Ensure directories exist
os.makedirs(settings.upload_dir, exist_ok=True)
os.makedirs(settings.known_faces_dir, exist_ok=True)
