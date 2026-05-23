import sqlite3
import numpy as np
import structlog

logger = structlog.get_logger(__name__)

class MetadataStore:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self._create_table()

    def _create_table(self):
        with self.conn:
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS files (
                    path TEXT PRIMARY KEY,
                    filename TEXT,
                    extension TEXT,
                    size_bytes INTEGER,
                    modified_at TEXT,
                    content_preview TEXT,
                    embedding BLOB
                )
            """)

    def close(self):
        self.conn.close()

    async def upsert_file(self, metadata: dict, embedding: np.ndarray):
        emb_bytes = embedding.tobytes()
        with self.conn:
            self.conn.execute("""
                INSERT OR REPLACE INTO files (path, filename, extension, size_bytes, modified_at, content_preview, embedding)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                metadata["path"],
                metadata["filename"],
                metadata["extension"],
                metadata["size_bytes"],
                metadata["modified_at"],
                metadata["content_preview"],
                emb_bytes
            ))

    async def delete_file(self, path: str):
        with self.conn:
            self.conn.execute("DELETE FROM files WHERE path = ?", (str(path),))

    async def get_all_embeddings(self) -> list[tuple]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT path, filename, extension, size_bytes, modified_at, content_preview, embedding FROM files")
        rows = cursor.fetchall()
        
        all_embeddings = []
        for row in rows:
            path, filename, extension, size_bytes, modified_at, content_preview, emb_bytes = row
            metadata = {
                "path": path,
                "filename": filename,
                "extension": extension,
                "size_bytes": size_bytes,
                "modified_at": modified_at,
                "content_preview": content_preview
            }
            all_embeddings.append((path, emb_bytes, metadata))
        return all_embeddings
