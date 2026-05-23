# interfaces/tts/speaker.py

import asyncio
try:
    import pyttsx3
except ImportError:
    pyttsx3 = None
import structlog

logger = structlog.get_logger(__name__)

class Speaker:
    """
    pyttsx3 Text-to-Speech. Always run in executor — pyttsx3 is synchronous.
    Keep spoken text under 15 words. Users do not want long audio responses.
    """

    def __init__(self, rate: int = 175, volume: float = 0.9, voice_id: str | None = None):
        if pyttsx3 is None:
            logger.warning("pyttsx3 not installed; TTS disabled")
            self._engine = None
            return
        self._engine = pyttsx3.init()
        self._engine.setProperty("rate", rate)
        self._engine.setProperty("volume", volume)
        if voice_id:
            self._engine.setProperty("voice", voice_id)

    async def speak(self, text: str) -> None:
        """
        Speaks text aloud. Non-blocking — runs in thread executor.
        Truncates to 100 characters to prevent runaway TTS.
        """
        if len(text) > 100:
            text = text[:97] + "..."
        logger.info("tts_speaking", text=text)
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, self._blocking_speak, text)

    def _blocking_speak(self, text: str) -> None:
        self._engine.say(text)
        self._engine.runAndWait()