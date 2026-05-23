# auth/wakeword/detector.py

import threading
import asyncio
import pyaudio
import numpy as np
try:
    import openwakeword
except ImportError:
    openwakeword = None
import structlog

logger = structlog.get_logger(__name__)

WAKE_WORD_MODEL = "hey_jarvis"
CHUNK_SIZE = 1280   # 80ms at 16kHz — required by OpenWakeWord
COOLDOWN_SEC = 2.0  # Prevent re-triggering from TTS output

class WakeWordDetector:
    """
    Runs OpenWakeWord in a background thread. Thread-safe event emission
    into the asyncio event loop.

    IMPORTANT: This runs in threading.Thread, not asyncio, because PyAudio
    requires a synchronous read loop.
    """

    def __init__(self, event_bus, loop: asyncio.AbstractEventLoop):
        self._bus = event_bus
        self._loop = loop
        self._active = True
        self._in_cooldown = False
        if openwakeword is None:
            logger.warning("openwakeword not installed; Wakeword disabled")
            self._model = None
            self._thread = None
            return
        self._model = openwakeword.Model(wakeword_models=[WAKE_WORD_MODEL])
        self._thread = threading.Thread(target=self._listen_loop, daemon=True)

    def start(self):
        if getattr(self, "_thread", None) is None: return
        self._thread.start()
        logger.info("wake_word_detector_started", model=WAKE_WORD_MODEL)

    def stop(self):
        self._active = False

    def set_cooldown(self, active: bool):
        """Called by orchestrator to suppress detection during TTS playback."""
        self._in_cooldown = active

    def _listen_loop(self):
        audio = pyaudio.PyAudio()
        stream = audio.open(
            format=pyaudio.paInt16, channels=1,
            rate=16000, input=True, frames_per_buffer=CHUNK_SIZE
        )
        logger.info("wake_word_listening")

        while self._active:
            chunk = stream.read(CHUNK_SIZE, exception_on_overflow=False)
            audio_array = np.frombuffer(chunk, dtype=np.int16)
            predictions = self._model.predict(audio_array)
            score = predictions.get(WAKE_WORD_MODEL, 0.0)

            if score > 0.5 and not self._in_cooldown:
                logger.info("wake_word_detected", score=score)
                self._in_cooldown = True
                self._loop.call_soon_threadsafe(
                    lambda: self._loop.create_task(
                        self._bus.emit("WAKEWORD_DETECTED", {"timestamp": asyncio.get_event_loop().time()})
                    )
                )
                # Reset cooldown after COOLDOWN_SEC
                threading.Timer(COOLDOWN_SEC, lambda: setattr(self, '_in_cooldown', False)).start()

        stream.close()
        audio.terminate()