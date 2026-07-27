import aiosqlite
import numpy as np
import json
from typing import List, Dict, Optional, Tuple
from datetime import datetime
import os
from config import settings


class Database:
    def __init__(self, db_path: str = settings.database_path):
        self.db_path = db_path
        
    async def initialize(self):
        """Create database tables"""
        async with aiosqlite.connect(self.db_path) as db:
            # Known faces table (stores one averaged embedding per person — used as fallback)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS known_faces (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    embedding BLOB NOT NULL,
                    image_path TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Per-image embeddings table — stores ALL individual embeddings for a person.
            # Using these for nearest-neighbour recognition is significantly more accurate
            # than a single averaged embedding, especially with blurry/low-quality video.
            await db.execute("""
                CREATE TABLE IF NOT EXISTS face_embeddings_multi (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    embedding BLOB NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            await db.execute("CREATE INDEX IF NOT EXISTS idx_fem_name ON face_embeddings_multi(name)")
            
            # Detection history table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS detection_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    timestamp REAL NOT NULL,
                    face_count INTEGER NOT NULL,
                    recognized_faces TEXT,
                    frame_number INTEGER,
                    processing_time REAL
                )
            """)
            
            # Sessions table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS sessions (
                    id TEXT PRIMARY KEY,
                    mode TEXT NOT NULL,
                    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    ended_at TIMESTAMP,
                    total_frames INTEGER DEFAULT 0,
                    unique_faces INTEGER DEFAULT 0
                )
            """)
            
            await db.commit()
    
    async def add_known_face(self, name: str, embedding: np.ndarray, image_path: Optional[str] = None) -> int:
        """Add a known face to the database"""
        embedding_blob = embedding.tobytes()
        
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "INSERT OR REPLACE INTO known_faces (name, embedding, image_path) VALUES (?, ?, ?)",
                (name, embedding_blob, image_path)
            )
            await db.commit()
            return cursor.lastrowid
    
    async def get_known_faces(self) -> List[Dict]:
        """Get all known faces"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("SELECT id, name, image_path, created_at FROM known_faces")
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
    
    async def get_face_embeddings(self) -> Dict[str, np.ndarray]:
        """Get all face embeddings for recognition"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("SELECT name, embedding FROM known_faces")
            rows = await cursor.fetchall()
            
            embeddings = {}
            for name, embedding_blob in rows:
                embedding = np.frombuffer(embedding_blob, dtype=np.float32)
                embeddings[name] = embedding
            
            return embeddings

    async def add_face_embedding_multi(self, name: str, embedding: np.ndarray):
        """Store one individual embedding for a person (call once per photo)."""
        blob = embedding.tobytes()
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT INTO face_embeddings_multi (name, embedding) VALUES (?, ?)",
                (name, blob)
            )
            await db.commit()

    async def delete_face_embeddings_multi(self, name: str):
        """Remove all individual embeddings for a person (called before re-registration)."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("DELETE FROM face_embeddings_multi WHERE name = ?", (name,))
            await db.commit()

    async def get_face_embeddings_multi(self) -> Dict[str, List[np.ndarray]]:
        """
        Return all per-image embeddings grouped by person name.
        Falls back to the single averaged embedding from known_faces if no multi-embeddings
        exist for a person (backward compatible with old registrations).
        """
        result: Dict[str, List[np.ndarray]] = {}

        async with aiosqlite.connect(self.db_path) as db:
            # Load all individual embeddings
            cursor = await db.execute("SELECT name, embedding FROM face_embeddings_multi")
            rows = await cursor.fetchall()
            for name, blob in rows:
                emb = np.frombuffer(blob, dtype=np.float32).copy()
                result.setdefault(name, []).append(emb)

            # For any person who only has the old averaged embedding (no multi rows),
            # include the averaged one so we still work with older registrations.
            cursor = await db.execute("SELECT name, embedding FROM known_faces")
            rows = await cursor.fetchall()
            for name, blob in rows:
                if name not in result:
                    emb = np.frombuffer(blob, dtype=np.float32).copy()
                    result[name] = [emb]

        total = sum(len(v) for v in result.values())
        print(f"📚 Loaded {len(result)} people, {total} total embeddings from DB")
        return result

    async def delete_known_face(self, face_id: int):
        """Delete a known face and all its individual embeddings"""
        async with aiosqlite.connect(self.db_path) as db:
            # Get the name first so we can also delete multi-embeddings
            cursor = await db.execute("SELECT name FROM known_faces WHERE id = ?", (face_id,))
            row = await cursor.fetchone()
            if row:
                name = row[0]
                await db.execute("DELETE FROM face_embeddings_multi WHERE name = ?", (name,))
            await db.execute("DELETE FROM known_faces WHERE id = ?", (face_id,))
            await db.commit()
    
    async def create_session(self, session_id: str, mode: str):
        """Create a new detection session"""
        async with aiosqlite.connect(self.db_path) as db:
            # Delete existing session if it exists
            await db.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
            await db.execute(
                "INSERT INTO sessions (id, mode) VALUES (?, ?)",
                (session_id, mode)
            )
            await db.commit()
    
    async def add_detection(self, session_id: str, timestamp: float, face_count: int, 
                           recognized_faces: List[str], frame_number: int = 0, 
                           processing_time: float = 0.0):
        """Add detection result to history"""
        recognized_json = json.dumps(recognized_faces)
        
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """INSERT INTO detection_history 
                   (session_id, timestamp, face_count, recognized_faces, frame_number, processing_time)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (session_id, timestamp, face_count, recognized_json, frame_number, processing_time)
            )
            await db.commit()
    
    async def get_session_history(self, session_id: str) -> List[Dict]:
        """Get detection history for a session"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM detection_history WHERE session_id = ? ORDER BY timestamp",
                (session_id,)
            )
            rows = await cursor.fetchall()
            
            history = []
            for row in rows:
                data = dict(row)
                data['recognized_faces'] = json.loads(data['recognized_faces'])
                history.append(data)
            
            return history
    
    async def update_session_stats(self, session_id: str, total_frames: int, unique_faces: int):
        """Update session statistics"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """UPDATE sessions 
                   SET ended_at = CURRENT_TIMESTAMP, total_frames = ?, unique_faces = ?
                   WHERE id = ?""",
                (total_frames, unique_faces, session_id)
            )
            await db.commit()
    
    async def get_session_stats(self, session_id: str) -> Optional[Dict]:
        """Get session statistics"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM sessions WHERE id = ?",
                (session_id,)
            )
            row = await cursor.fetchone()
            return dict(row) if row else None


# Global database instance
db = Database()
