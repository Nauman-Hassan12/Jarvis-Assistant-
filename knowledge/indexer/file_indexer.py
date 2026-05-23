# knowledge/indexer/file_indexer.py

import asyncio
import os
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import structlog

logger = structlog.get_logger(__name__)

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md", ".py", ".xlsx", ".pptx", ".csv"}
MIN_FILE_SIZE_BYTES = 100

class FileIndexer(FileSystemEventHandler):
    """
    Watches configured folders. On file create/modify: extracts metadata,
    generates embedding, stores in SQLite.
    Runs in a background thread (watchdog is synchronous).
    Uses asyncio.call_soon_threadsafe to interact with the async store.
    """

    def __init__(self, store, embedder, folders: list[str], loop: asyncio.AbstractEventLoop, config=None):
        self._store = store
        self._embedder = embedder
        self._folders = [Path(f).expanduser() for f in folders]
        self._loop = loop
        self._observer = Observer()

    def start(self):
        for folder in self._folders:
            folder.mkdir(parents=True, exist_ok=True)
            self._observer.schedule(self, str(folder), recursive=True)
        self._observer.start()
        # Index existing files on startup
        self._loop.call_soon_threadsafe(
            lambda: self._loop.create_task(self._index_existing())
        )
        logger.info("file_indexer_started", folders=[str(f) for f in self._folders])

    def stop(self):
        self._observer.stop()
        self._observer.join()

    async def _index_existing(self):
        for folder in self._folders:
            for path in folder.rglob("*"):
                parts = path.parts
                if any(p.startswith(".") or p in ("venv", "env", "__pycache__", "node_modules") for p in parts):
                    continue
                if path.is_file():
                    await self._index_file(path)

    def on_created(self, event):
        if not event.is_directory:
            self._loop.call_soon_threadsafe(
                lambda: self._loop.create_task(self._index_file(Path(event.src_path)))
            )

    def on_modified(self, event):
        if not event.is_directory:
            self._loop.call_soon_threadsafe(
                lambda: self._loop.create_task(self._index_file(Path(event.src_path)))
            )

    def on_deleted(self, event):
        if not event.is_directory:
            self._loop.call_soon_threadsafe(
                lambda: self._loop.create_task(self._store.delete_file(event.src_path))
            )

    async def _index_file(self, path: Path):
        parts = path.parts
        if any(p.startswith(".") or p in ("venv", "env", "__pycache__", "node_modules") for p in parts):
            return
        if path.suffix.lower() not in ALLOWED_EXTENSIONS:
            return
        if path.stat().st_size < MIN_FILE_SIZE_BYTES:
            return

        # Build text representation for embedding
        content_preview = self._extract_preview(path)
        embed_text = f"{path.stem} {path.suffix} {content_preview}"

        embedding = self._embedder.embed(embed_text)  # np.ndarray (384,)

        metadata = {
            "path": str(path),
            "filename": path.name,
            "extension": path.suffix.lower(),
            "size_bytes": path.stat().st_size,
            "modified_at": str(path.stat().st_mtime),
            "content_preview": content_preview[:500]
        }

        await self._store.upsert_file(metadata, embedding)
        logger.debug("file_indexed", filename=path.name)

    def _extract_preview(self, path: Path) -> str:
        """Extracts first 500 chars of readable text from a file."""
        try:
            if path.suffix.lower() in {".txt", ".md", ".py", ".csv"}:
                return path.read_text(encoding="utf-8", errors="ignore")[:500]
            return path.stem.replace("_", " ").replace("-", " ")
        except Exception:
            return path.stem