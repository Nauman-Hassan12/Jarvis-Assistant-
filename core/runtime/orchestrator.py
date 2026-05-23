# core/runtime/orchestrator.py

import asyncio
import structlog
from core.event_bus.bus import EventBus
from core.state.state_machine import StateMachine, State
from core.router.intent_router import IntentRouter
from core.executor.tool_executor import ToolExecutor
from interfaces.voice.microphone import Microphone
from interfaces.voice.transcriber import Transcriber
from interfaces.tts.speaker import Speaker
from auth.speaker.verifier import SpeakerVerifier
from memory.session_memory import SessionMemory

logger = structlog.get_logger(__name__)

class Orchestrator:
    """
    Central coordinator. Subscribes to all events. Drives the interaction loop.
    All decisions about what happens after each event are made here.
    """

    def __init__(self, bus: EventBus, state_machine: StateMachine,
                 microphone: Microphone, verifier: SpeakerVerifier,
                 transcriber: Transcriber, router: IntentRouter,
                 executor: ToolExecutor, speaker: Speaker,
                 session_memory: SessionMemory, workflow_runner=None, config=None):
        self._bus = bus
        self._sm = state_machine
        self._mic = microphone
        self._verifier = verifier
        self._transcriber = transcriber
        self._router = router
        self._executor = executor
        self._speaker = speaker
        self._memory = session_memory
        self._workflow_runner = workflow_runner
        self._config = config

        # Register all event handlers
        bus.subscribe("WAKEWORD_DETECTED", self.on_wakeword)
        bus.subscribe("SPEAKER_VERIFIED", self.on_speaker_verified)
        bus.subscribe("VERIFICATION_FAILED", self.on_verification_failed)
        bus.subscribe("COMMAND_RECEIVED", self.on_command_received)
        bus.subscribe("INTENT_RESOLVED", self.on_intent_resolved)
        bus.subscribe("INTENT_UNKNOWN", self.on_intent_unknown)
        bus.subscribe("TOOL_EXECUTION_COMPLETED", self.on_tool_completed)
        bus.subscribe("TOOL_EXECUTION_FAILED", self.on_tool_failed)
        bus.subscribe("RESPONSE_GENERATED", self.on_response_generated)
        bus.subscribe("ERROR_OCCURRED", self.on_error)

    async def on_wakeword(self, payload: dict):
        """Wake word detected. Begin speaker verification."""
        try:
            await self._sm.transition(State.LISTENING)
            audio_bytes = self._mic.record_fixed(duration_sec=2.5)
            await self._sm.transition(State.VERIFYING)
            is_verified, similarity = await self._verifier.verify(audio_bytes)

            if is_verified:
                await self._bus.emit("SPEAKER_VERIFIED", {
                    "similarity": similarity, "timestamp": asyncio.get_event_loop().time()
                })
            else:
                await self._bus.emit("VERIFICATION_FAILED", {
                    "similarity": similarity, "reason": "Similarity below threshold"
                })
        except Exception as e:
            await self._handle_exception("on_wakeword", e)

    async def on_speaker_verified(self, payload: dict):
        """Speaker confirmed. Record and transcribe the command."""
        try:
            await self._bus.emit("LISTENING_STARTED", {"timestamp": asyncio.get_event_loop().time()})
            audio_bytes = await self._mic.record_until_silence()
            transcript, confidence = await self._transcriber.transcribe(audio_bytes)

            if not transcript or len(transcript.strip()) < 2:
                await self._bus.emit("ERROR_OCCURRED", {
                    "source": "transcriber", "message": "Empty transcript",
                    "recoverable": True, "traceback": None
                })
                return

            await self._bus.emit("COMMAND_RECEIVED", {
                "transcript": transcript, "confidence": confidence,
                "duration_ms": len(audio_bytes) // (16000 * 4) * 1000  # approx
            })
        except Exception as e:
            await self._handle_exception("on_speaker_verified", e)

    async def on_verification_failed(self, payload: dict):
        """Speaker not recognized. Return to IDLE and notify."""
        await self._speaker.speak("Sorry, I didn't recognize your voice.")
        await self._sm.transition(State.IDLE)

    async def on_command_received(self, payload: dict):
        """Transcript received. Route to intent."""
        try:
            transcript = payload["transcript"]
            await self._sm.transition(State.THINKING)

            # Check workflow triggers first
            if self._workflow_runner:
                workflow_name = self._workflow_runner.match_trigger(transcript)
                if workflow_name:
                    logger.info("workflow_triggered", workflow=workflow_name)
                    await self._sm.transition(State.EXECUTING)
                    success = await self._workflow_runner.run(workflow_name)
                    await self._sm.transition(State.RESPONDING)
                    
                    workflow = self._workflow_runner._workflows[workflow_name]
                    msg = workflow["success_message"] if success else workflow["failure_message"]
                    await self._speaker.speak(msg)
                    
                    await self._bus.emit("RESPONSE_GENERATED", {"text": msg, "duration_ms": 0})
                    return

            tool_call = await self._router.route(transcript)

            if tool_call is None:
                await self._bus.emit("INTENT_UNKNOWN", {
                    "transcript": transcript, "reason": "No matching tool found"
                })
            else:
                await self._bus.emit("INTENT_RESOLVED", {
                    "tool_name": tool_call.tool_name,
                    "parameters": tool_call.parameters,
                    "method": "deterministic" if tool_call.confidence == 1.0 else "llm",
                    "confidence": tool_call.confidence
                })
        except Exception as e:
            await self._handle_exception("on_command_received", e)

    async def on_intent_resolved(self, payload: dict):
        """Intent known. Execute the tool."""
        from tools.base_tool import ToolCall
        try:
            await self._sm.transition(State.EXECUTING)
            tool_call = ToolCall(
                tool_name=payload["tool_name"],
                parameters=payload["parameters"],
                confidence=payload.get("confidence", 1.0)
            )
            await self._executor.execute(tool_call)
        except Exception as e:
            await self._handle_exception("on_intent_resolved", e)

    async def on_intent_unknown(self, payload: dict):
        await self._speaker.speak("I'm not sure what you mean. Try again.")
        await self._sm.force_idle()

    async def on_tool_completed(self, payload: dict):
        """Tool finished. Speak result and reset."""
        try:
            await self._sm.transition(State.RESPONDING)
            result_text = payload.get("result", "Done.")
            if not payload.get("success"):
                result_text = f"Something went wrong. {payload.get('error', '')}"
            await self._speaker.speak(str(result_text)[:100])
            await self._bus.emit("RESPONSE_GENERATED", {"text": result_text, "duration_ms": 0})
        except Exception as e:
            await self._handle_exception("on_tool_completed", e)

    async def on_tool_failed(self, payload: dict):
        await self._speaker.speak("I ran into a problem. Check the logs.")
        await self._sm.force_idle()

    async def on_response_generated(self, payload: dict):
        """TTS finished. Return to idle."""
        await self._sm.transition(State.IDLE)

    async def on_error(self, payload: dict):
        """System error. Log, notify, reset."""
        logger.error("system_error", source=payload.get("source"),
                     message=payload.get("message"), recoverable=payload.get("recoverable"))
        if payload.get("recoverable", True):
            await self._sm.transition(State.ERROR)
            await self._speaker.speak("Something went wrong. Resetting.")
            await asyncio.sleep(2)
            await self._sm.force_idle()

    async def _handle_exception(self, context: str, exc: Exception):
        """Emergency handler for unexpected exceptions in orchestrator methods."""
        logger.critical("orchestrator_exception", context=context,
                        error=str(exc), exc_info=True)
        await self._sm.force_idle()
        try:
            await self._speaker.speak("I encountered an error. Please try again.")
        except Exception:
            pass  # TTS also failed — just reset silently