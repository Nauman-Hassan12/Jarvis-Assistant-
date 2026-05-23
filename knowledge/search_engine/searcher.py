# knowledge/search_engine/searcher.py

import numpy as np
from dataclasses import dataclass
import structlog

logger = structlog.get_logger(__name__)

@dataclass
class SearchResult:
    path: str
    filename: str
    score: float       # Cosine similarity [0.0, 1.0]
    extension: str
    size_bytes: int
    modified_at: str

MIN_RELEVANCE_SCORE = 0.30  # Ignore results below this threshold

class Searcher:
    def __init__(self, store, embedder, config=None):
        self._store = store
        self._embedder = embedder
        self._config = config

    async def search(self, query: str, top_k: int = 5) -> list[SearchResult]:
        """
        Finds the most semantically similar files to the query.

        Args:
            query: Natural language description of the file.
            top_k: Maximum number of results to return.

        Returns:
            List of SearchResult sorted by similarity score descending.
            Empty list if no results above threshold.
        """
        query_embedding = self._embedder.embed(query)  # (384,) normalized
        all_embeddings = await self._store.get_all_embeddings()
        # all_embeddings: list of (file_id, embedding_bytes, metadata_dict)

        if not all_embeddings:
            return []

        scores = []
        for file_id, emb_bytes, metadata in all_embeddings:
            file_embedding = np.frombuffer(emb_bytes, dtype=np.float32)
            score = float(np.dot(query_embedding, file_embedding))
            if score >= MIN_RELEVANCE_SCORE:
                scores.append((score, metadata))

        scores.sort(key=lambda x: x[0], reverse=True)

        results = [
            SearchResult(
                path=m["path"], filename=m["filename"],
                score=s, extension=m["extension"],
                size_bytes=m["size_bytes"], modified_at=m["modified_at"]
            )
            for s, m in scores[:top_k]
        ]

        logger.info("semantic_search_complete",
                    query=query,
                    result_count=len(results),
                    top_score=results[0].score if results else 0)
        return results