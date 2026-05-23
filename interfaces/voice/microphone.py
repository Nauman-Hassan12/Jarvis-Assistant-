# interfaces/voice/microphone.py

import pyaudio
import numpy as np
import asyncio
import structlog

logger = structlog.get_logger(__name__)

SAMPLE_RATE = 16000
CHANNELS = 1
FORMAT = pyaudio.paFloat32
CHUNK_SIZE = 1024
SILENCE_THRESHOLD = 0.01   # RMS amplitude below this = silence
SILENCE_DURATION_SEC = 1.5  # Stop recording after this much silence
MAX_RECORD_SEC = 10         # Hard timeout

class Microphone:
    def __init__(self):
        self._audio = pyaudio.PyAudio()
        self._stream = None

    def open_stream(self) -> pyaudio.Stream:
        return self._audio.open(
            format=FORMAT, channels=CHANNELS,
            rate=SAMPLE_RATE, input=True,
            frames_per_buffer=CHUNK_SIZE
        )

    async def record_until_silence(self) -> bytes:
        """
        Records audio from the microphone until 1.5 seconds of silence
        or 10 seconds total. Returns raw PCM bytes.
        Runs the blocking PyAudio calls in a thread executor.
        """
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._blocking_record)

    def _blocking_record(self) -> bytes:
        stream = self.open_stream()
        frames = []
        silent_chunks = 0
        max_silent_chunks = int(SILENCE_DURATION_SEC * SAMPLE_RATE / CHUNK_SIZE)
        max_total_chunks = int(MAX_RECORD_SEC * SAMPLE_RATE / CHUNK_SIZE)

        for _ in range(max_total_chunks):
            data = stream.read(CHUNK_SIZE, exception_on_overflow=False)
            frames.append(data)
            audio_array = np.frombuffer(data, dtype=np.float32)
            rms = float(np.sqrt(np.mean(audio_array ** 2)))
            if rms < SILENCE_THRESHOLD:
                silent_chunks += 1
                if silent_chunks >= max_silent_chunks:
                    break
            else:
                silent_chunks = 0

        stream.stop_stream()
        stream.close()
        return b"".join(frames)

    def record_fixed(self, duration_sec: float) -> bytes:
        """Records exactly duration_sec seconds. Used for speaker verification."""
        stream = self.open_stream()
        num_chunks = int(duration_sec * SAMPLE_RATE / CHUNK_SIZE)
        frames = [stream.read(CHUNK_SIZE, exception_on_overflow=False)
                  for _ in range(num_chunks)]
        stream.stop_stream()
        stream.close()
        return b"".join(frames)