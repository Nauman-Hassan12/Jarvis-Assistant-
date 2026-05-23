"""
Microphone
==========
PyAudio wrapper. Provides two recording modes:
    record_fixed(duration_sec)    — records exactly N seconds (used for speaker verification).
    record_until_silence()        — records until silence is detected or timeout (used for commands).

All recording is synchronous (PyAudio is blocking). Always call from run_in_executor.
"""

import pyaudio
import numpy as np
import asyncio
import structlog

logger = structlog.get_logger(__name__)

SAMPLE_RATE = 16000
CHANNELS = 1
FORMAT = pyaudio.paFloat32
CHUNK_SIZE = 1024


class Microphone:
    """
    PyAudio microphone wrapper for JARVIS voice input.

    Config keys used (from voice section of settings.yaml):
        microphone_index      : int or null (null = system default)
        sample_rate           : int (must be 16000)
        silence_threshold     : float (RMS below this = silence)
        silence_duration_sec  : float (stop after this much silence)
        max_recording_sec     : float (hard timeout)
    """

    def __init__(self, config: dict) -> None:
        self._config = config
        self._audio = pyaudio.PyAudio()
        self._mic_index = config.get("microphone_index")  # None = default
        self._silence_threshold = config.get("silence_threshold", 0.01)
        self._silence_duration_sec = config.get("silence_duration_sec", 1.5)
        self._max_recording_sec = config.get("max_recording_sec", 10)
        logger.info("microphone_ready",
                    mic_index=self._mic_index,
                    silence_threshold=self._silence_threshold)

    def _open_stream(self) -> pyaudio.Stream:
        kwargs = dict(
            format=FORMAT,
            channels=CHANNELS,
            rate=SAMPLE_RATE,
            input=True,
            frames_per_buffer=CHUNK_SIZE,
        )
        if self._mic_index is not None:
            kwargs["input_device_index"] = self._mic_index
        return self._audio.open(**kwargs)

    def record_fixed(self, duration_sec: float) -> bytes:
        """
        Record exactly duration_sec seconds of audio.
        Returns raw PCM bytes (float32, 16kHz, mono).
        This is a BLOCKING call — use in run_in_executor.
        """
        stream = self._open_stream()
        num_chunks = int(duration_sec * SAMPLE_RATE / CHUNK_SIZE)
        frames = []
        for _ in range(num_chunks):
            data = stream.read(CHUNK_SIZE, exception_on_overflow=False)
            frames.append(data)
        stream.stop_stream()
        stream.close()
        logger.debug("recorded_fixed", duration_sec=duration_sec, bytes=len(b"".join(frames)))
        return b"".join(frames)

    async def record_until_silence(self) -> bytes:
        """
        Record audio until silence is detected or max timeout reached.
        Async-safe: runs blocking code in executor.
        Returns raw PCM bytes.
        """
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._blocking_record_until_silence)

    def _blocking_record_until_silence(self) -> bytes:
        """Internal blocking recording with silence detection."""
        stream = self._open_stream()
        frames = []
        silent_chunks = 0
        max_silent = int(self._silence_duration_sec * SAMPLE_RATE / CHUNK_SIZE)
        max_total = int(self._max_recording_sec * SAMPLE_RATE / CHUNK_SIZE)

        for i in range(max_total):
            data = stream.read(CHUNK_SIZE, exception_on_overflow=False)
            frames.append(data)
            audio_array = np.frombuffer(data, dtype=np.float32)
            rms = float(np.sqrt(np.mean(audio_array ** 2)))

            if rms < self._silence_threshold:
                silent_chunks += 1
                if silent_chunks >= max_silent:
                    logger.debug("silence_detected", chunk=i)
                    break
            else:
                silent_chunks = 0  # Reset on any speech

        stream.stop_stream()
        stream.close()
        result = b"".join(frames)
        logger.debug("recorded_until_silence", bytes=len(result),
                     chunks=len(frames))
        return result

    def terminate(self) -> None:
        """Release PyAudio resources. Call on shutdown."""
        self._audio.terminate()
