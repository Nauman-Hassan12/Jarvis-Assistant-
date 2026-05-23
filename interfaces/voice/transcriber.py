# interfaces/voice/transcriber.py

import asyncio
import numpy as np
try:
    from faster_whisper import WhisperModel
except ImportError:
    WhisperModel = None
import structlog

logger = structlog.get_logger(__name__)

class Transcriber:
    """
    Faster-Whisper STT. Model loaded once at startup.
    transcribe() is async-safe (runs in executor).
    """

    def __init__(self, model_size: str = "base", language: str = "en"):
        self._language = language
        if WhisperModel is None:
            logger.warning("faster_whisper not installed; STT disabled")
            self._model = None
            return
        logger.info("loading_whisper_model", model_size=model_size)
        self._model = WhisperModel(model_size, device="cpu", compute_type="int8")
        logger.info("whisper_model_loaded")

    async def transcribe(self, audio_bytes: bytes) -> tuple[str, float]:
        """
        Transcribes audio bytes to text.

        Args:
            audio_bytes: Raw PCM bytes, float32, 16kHz, mono.

        Returns:
            Tuple of (transcript: str, confidence: float).
            Returns ("", 0.0) if transcription fails or result is empty.
        """
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._blocking_transcribe, audio_bytes)

    def _blocking_transcribe(self, audio_bytes: bytes) -> tuple[str, float]:
        try:
            audio_array = np.frombuffer(audio_bytes, dtype=np.float32)
            segments, info = self._model.transcribe(
                audio_array,
                language=self._language,
                beam_size=5,
                vad_filter=True,          # Skip silent segments
                vad_parameters={"min_silence_duration_ms": 500}
            )
            text_parts = [seg.text.strip() for seg in segments]
            transcript = " ".join(text_parts).strip()
            avg_confidence = info.language_probability if transcript else 0.0
            logger.info("transcription_complete", transcript=transcript,
                        confidence=avg_confidence)
            return transcript, avg_confidence
        except Exception as e:
            logger.error("transcription_failed", error=str(e))
            return "", 0.0