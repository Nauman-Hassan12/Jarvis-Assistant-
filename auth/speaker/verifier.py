# auth/speaker/verifier.py

import numpy as np
try:
    from resemblyzer import VoiceEncoder, preprocess_wav
except ImportError:
    VoiceEncoder = preprocess_wav = None
import asyncio
import structlog

logger = structlog.get_logger(__name__)

EMBEDDING_PATH = "auth/speaker/embeddings/authorized_user.npy"

class SpeakerVerifier:
    def __init__(self, threshold: float = 0.75, embedding_path: str = None, bypass: bool = False):
        self._threshold = threshold
        self._bypass = bypass
        if VoiceEncoder is None:
            logger.warning("resemblyzer not installed; Speaker Verification disabled")
            self._encoder = None
            self._authorized_embedding = None
            return
        self._encoder = VoiceEncoder()
        self._authorized_embedding = np.load(EMBEDDING_PATH)
        logger.info("speaker_verifier_ready", threshold=threshold)

    async def verify(self, audio_bytes: bytes) -> tuple[bool, float]:
        """
        Verifies whether the audio matches the authorized speaker.

        Args:
            audio_bytes: Raw PCM bytes, float32, 16kHz, mono. Minimum 1.5 seconds.

        Returns:
            (is_verified: bool, similarity_score: float)
            similarity_score is cosine similarity in range [0.0, 1.0].
        """
        if self._bypass or self._encoder is None:
            logger.info("speaker_verification_bypassed", reason="Bypass flag active or Resemblyzer not installed")
            return True, 1.0
            
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._blocking_verify, audio_bytes)

    def _blocking_verify(self, audio_bytes: bytes) -> tuple[bool, float]:
        try:
            audio_array = np.frombuffer(audio_bytes, dtype=np.float32)
            wav = preprocess_wav(audio_array, source_sr=16000)
            live_embedding = self._encoder.embed_utterance(wav)

            # Cosine similarity
            dot = np.dot(live_embedding, self._authorized_embedding)
            norm = np.linalg.norm(live_embedding) * np.linalg.norm(self._authorized_embedding)
            similarity = float(dot / (norm + 1e-8))  # +1e-8 prevents divide-by-zero

            is_verified = similarity >= self._threshold
            logger.info("speaker_verification",
                        similarity=round(similarity, 3),
                        threshold=self._threshold,
                        verified=is_verified)
            return is_verified, similarity
        except Exception as e:
            logger.error("speaker_verification_failed", error=str(e))
            return False, 0.0