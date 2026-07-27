"""
Fast migration script: copy averaged embeddings from known_faces DB table
into face_embeddings_multi — no InsightFace processing needed.

The known_faces table already has a valid averaged embedding for every
registered person (InsightFace validated them at upload time).

Run from the backend directory:
    python migrate_known_faces.py
"""

import sqlite3
import numpy as np
from pathlib import Path

DB_PATH = "./face_database.db"


def main():
    db = Path(DB_PATH)
    if not db.exists():
        print(f"❌ Database not found: {db.resolve()}")
        return

    conn = sqlite3.connect(str(db))

    # Ensure face_embeddings_multi table exists
    conn.execute("""
        CREATE TABLE IF NOT EXISTS face_embeddings_multi (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT NOT NULL,
            embedding  BLOB NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("""
        CREATE INDEX IF NOT EXISTS idx_fem_name ON face_embeddings_multi(name)
    """)

    # Clear old rows
    deleted = conn.execute("DELETE FROM face_embeddings_multi").rowcount
    if deleted:
        print(f"🗑️  Cleared {deleted} existing rows")

    # Read all people from known_faces
    rows = conn.execute(
        "SELECT name, embedding FROM known_faces"
    ).fetchall()

    if not rows:
        print("⚠️  known_faces table is empty — register people via the UI first.")
        conn.close()
        return

    print(f"📋 Found {len(rows)} registered people in known_faces table")
    print("⚡ Copying embeddings (no InsightFace needed)...\n")

    count = 0
    for name, blob in rows:
        # Normalise the stored averaged embedding just in case
        emb = np.frombuffer(blob, dtype=np.float32).copy()
        norm = np.linalg.norm(emb)
        if norm > 0:
            emb = emb / norm
        conn.execute(
            "INSERT INTO face_embeddings_multi (name, embedding) VALUES (?, ?)",
            (name, emb.tobytes())
        )
        print(f"  ✅ {name}")
        count += 1

    conn.commit()
    conn.close()

    print(f"\n{'='*60}")
    print(f"✅ DONE — {count} people migrated in seconds")
    print(f"   Database: {db.resolve()}")
    print(f"{'='*60}")
    print("\n→ Restart the backend server to load the new embeddings.")


if __name__ == "__main__":
    main()
