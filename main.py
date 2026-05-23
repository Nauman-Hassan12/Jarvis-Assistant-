"""
JARVIS Desktop Assistant — Entry Point
=======================================
Starts the asyncio event loop, loads all config, instantiates every singleton,
starts background threads, runs the PyQt6 app, and handles clean shutdown.

Run with:
    python main.py
    python main.py --bypass-auth      (skip speaker verification — dev only)
    python main.py --no-wake-word     (push-to-talk only mode)
"""

import asyncio
import signal
import sys
import argparse
import logging
import os
from pathlib import Path
from datetime import datetime

import structlog
import yaml
from dotenv import load_dotenv
from PyQt6.QtWidgets import QApplication

# ── Load environment variables from .env ─────────────────────────────────────
load_dotenv()


def load_config(path: str = "config/settings.yaml") -> dict:
    """Load and return the full settings dictionary from settings.yaml."""
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def setup_logging(config: dict) -> None:
    """Configure structlog for JSON file output and human-readable console output."""
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    log_filename = log_dir / f"jarvis_{datetime.now().strftime('%Y-%m-%d')}.log"

    file_level = getattr(logging, config["logging"]["file_log_level"].upper(), logging.DEBUG)
    console_level = getattr(logging, config["logging"]["console_log_level"].upper(), logging.WARNING)

    structlog.configure(
        processors=[
            structlog.stdlib.add_log_level,
            structlog.stdlib.add_logger_name,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
    )

    file_handler = logging.FileHandler(log_filename, encoding="utf-8")
    file_handler.setLevel(file_level)

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(console_level)
    console_handler.setFormatter(logging.Formatter("[%(levelname)s] %(message)s"))

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)


def apply_schema(db_path: str, schema_path: str) -> None:
    """Apply the SQLite schema on startup (CREATE TABLE IF NOT EXISTS — safe to re-run)."""
    import sqlite3
    conn = sqlite3.connect(db_path, check_same_thread=False)
    with open(schema_path, "r") as f:
        conn.executescript(f.read())
    conn.commit()
    conn.close()


def check_enrollment(embedding_path: str) -> bool:
    """Return True if the authorized user embedding exists."""
    return Path(embedding_path).exists()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="JARVIS Desktop Assistant")
    parser.add_argument("--bypass-auth", action="store_true",
                        help="Skip speaker verification (development only)")
    parser.add_argument("--no-wake-word", action="store_true",
                        help="Disable wake word detection (push-to-talk only)")
    parser.add_argument("--config", default="config/settings.yaml",
                        help="Path to settings YAML file")
    return parser.parse_args()


async def main_async(args: argparse.Namespace, config: dict, qt_app: QApplication) -> None:
    """Main async runtime. All singletons are created and wired here."""
    logger = structlog.get_logger("main")
    logger.info("jarvis_starting", version="1.0.0", bypass_auth=args.bypass_auth)

    # ── Core infrastructure ───────────────────────────────────────────────────
    from core.event_bus.bus import EventBus
    from core.state.state_machine import StateMachine
    bus = EventBus()
    state_machine = StateMachine(bus)

    # ── Database ──────────────────────────────────────────────────────────────
    from knowledge.metadata_store.store import MetadataStore
    db_path = config["database"]["path"]
    apply_schema(db_path, config["database"]["schema_path"])
    store = MetadataStore(db_path)

    # ── Voice interfaces ──────────────────────────────────────────────────────
    from interfaces.voice.microphone import Microphone
    from interfaces.voice.transcriber import Transcriber
    from interfaces.tts.speaker import Speaker
    microphone = Microphone()
    transcriber = Transcriber(
        model_size=config["stt"]["model"],
        language=config["stt"]["language"]
    )
    speaker = Speaker(
        rate=config["tts"]["rate"],
        volume=config["tts"]["volume"],
        voice_id=config["tts"].get("voice_id")
    )

    # ── Auth ──────────────────────────────────────────────────────────────────
    from auth.speaker.verifier import SpeakerVerifier
    embedding_path = "auth/speaker/embeddings/authorized_user.npy"

    if not check_enrollment(embedding_path) and not args.bypass_auth:
        logger.warning("no_enrollment_found")
        print("\n⚠  No voice enrollment found.")
        print("   Run: python -m auth.speaker.enroller")
        print("   Or start with --bypass-auth for testing.\n")
        sys.exit(1)

    verifier = SpeakerVerifier(
        threshold=config["speaker_verification"]["threshold"],
        embedding_path=embedding_path,
        bypass=args.bypass_auth
    )

    # ── Knowledge / Semantic search ───────────────────────────────────────────
    from knowledge.embeddings.embedder import Embedder
    from knowledge.search_engine.searcher import Searcher
    from knowledge.indexer.file_indexer import FileIndexer
    embedder = Embedder(model_name=config["knowledge"]["embedding_model"])
    searcher = Searcher(store=store, embedder=embedder, config=config["knowledge"])

    loop = asyncio.get_event_loop()
    indexer = FileIndexer(
        store=store,
        embedder=embedder,
        folders=config["knowledge"]["indexed_folders"],
        loop=loop,
        config=config["knowledge"]
    )

    # ── AI / LLM ──────────────────────────────────────────────────────────────
    from ai.llm_client.openai_client import OpenAIClient
    from ai.llm_client.ollama_client import OllamaClient

    provider = config["llm"]["provider"]
    if provider == "openai":
        llm_client = OpenAIClient(
            model=config["llm"]["openai_model_intent"],
            planning_model=config["llm"]["openai_model_planning"],
            timeout=config["llm"]["request_timeout_sec"],
            max_retries=config["llm"]["max_retries"]
        )
    else:
        llm_client = OllamaClient(
            model=config["llm"]["ollama_model"],
            base_url=config["llm"]["ollama_base_url"],
            timeout=config["llm"]["request_timeout_sec"]
        )

    # ── Tools ─────────────────────────────────────────────────────────────────
    from tools.tool_registry import ToolRegistry
    import yaml as _yaml
    with open("config/tool_allowlist.yaml") as f:
        allowlist = _yaml.safe_load(f)

    registry = ToolRegistry(searcher=searcher, llm_client=llm_client)

    # ── Executor + Router ─────────────────────────────────────────────────────
    from core.executor.tool_executor import ToolExecutor
    from core.router.intent_router import IntentRouter
    from ai.intent_parser.parser import IntentParser

    executor = ToolExecutor(registry=registry, event_bus=bus, allowlist=allowlist)
    intent_parser = IntentParser(llm_client=llm_client, registry=registry)
    router = IntentRouter(intent_parser=intent_parser)

    # ── Memory ────────────────────────────────────────────────────────────────
    from memory.session_memory import SessionMemory
    session_memory = SessionMemory(max_entries=5)

    # ── Task runner ───────────────────────────────────────────────────────────
    from tasks.workflows.workflow_runner import WorkflowRunner
    workflow_runner = WorkflowRunner(executor=executor)

    # ── Orchestrator ──────────────────────────────────────────────────────────
    from core.runtime.orchestrator import Orchestrator
    orchestrator = Orchestrator(
        bus=bus,
        state_machine=state_machine,
        microphone=microphone,
        verifier=verifier,
        transcriber=transcriber,
        router=router,
        executor=executor,
        speaker=speaker,
        session_memory=session_memory,
        workflow_runner=workflow_runner,
        config=config
    )

    # ── GUI ───────────────────────────────────────────────────────────────────
    from app.overlays.command_overlay import CommandOverlay
    from app.tray.tray_icon import TrayIcon
    overlay = CommandOverlay(bus=bus, config=config["gui"])
    tray = TrayIcon(bus=bus, qt_app=qt_app)

    # Pump Qt events periodically to allow the GUI to render and handle events
    async def pump_qt_events():
        try:
            while True:
                qt_app.processEvents()
                await asyncio.sleep(0.02)  # Yield 20ms to prevent high CPU usage
        except asyncio.CancelledError:
            pass

    pumper_task = asyncio.create_task(pump_qt_events())

    # ── Wake word detector ────────────────────────────────────────────────────
    if not args.no_wake_word:
        from auth.wakeword.detector import WakeWordDetector
        detector = WakeWordDetector(
            event_bus=bus,
            loop=loop,
            model_name=config["jarvis"]["wake_word"],
            cooldown_sec=config["voice"]["wake_word_cooldown_sec"]
        )
        detector.start()
    else:
        detector = None
        logger.info("wake_word_disabled_push_to_talk_only")

    # ── Keyboard listener (push-to-talk) ──────────────────────────────────────
    if config["push_to_talk"]["enabled"]:
        from interfaces.input.keyboard_listener import KeyboardListener
        keyboard_listener = KeyboardListener(
            bus=bus,
            hotkey=config["push_to_talk"]["hotkey"],
            bypass_verification=config["push_to_talk"].get("bypass_verification", False)
        )
        keyboard_listener.start()
    else:
        keyboard_listener = None

    # ── File indexer ──────────────────────────────────────────────────────────
    if config["knowledge"].get("index_on_startup", True):
        indexer.start()

    # ── Startup greeting ──────────────────────────────────────────────────────
    if config["jarvis"].get("startup_greeting", True):
        await speaker.speak(config["jarvis"].get("startup_greeting_text", "JARVIS online. Ready."))

    logger.info("jarvis_ready", state="IDLE")

    _shutdown_called = False

    # ── Shutdown handler ──────────────────────────────────────────────────────
    def shutdown():
        nonlocal _shutdown_called
        if _shutdown_called:
            return
        _shutdown_called = True
        logger.info("jarvis_shutdown_initiated")
        pumper_task.cancel()
        if detector:
            detector.stop()
        if keyboard_listener:
            keyboard_listener.stop()
        indexer.stop()
        store.close()
        try:
            loop.stop()
        except RuntimeError:
            pass

    if sys.platform != "win32":
        try:
            loop.add_signal_handler(signal.SIGINT, shutdown)
            loop.add_signal_handler(signal.SIGTERM, shutdown)
        except NotImplementedError:
            pass

    # ── Keep the loop alive & run interactive console loop ────────────────────
    async def console_input_loop():
        await asyncio.sleep(1)  # Allow other services to print startup logs first
        print("\n" + "=" * 60)
        print("  JARVIS Interactive Console Mode")
        print("  Type any command (e.g., 'tell me a joke', 'search for indexer')")
        print("  Type 'exit' to quit.")
        print("=" * 60 + "\n")
        
        while True:
            try:
                user_input = await loop.run_in_executor(None, lambda: input("JARVIS > ").strip())
                if not user_input:
                    continue
                if user_input.lower() in ("exit", "quit"):
                    shutdown()
                    break
                
                logger.info("console_command_entered", text=user_input)
                await bus.emit("COMMAND_RECEIVED", {
                    "transcript": user_input,
                    "confidence": 1.0,
                    "duration_ms": 0
                })
                # Pause prompt briefly to allow the workflow / tool to transition state
                await asyncio.sleep(2)
            except Exception as e:
                logger.error("console_input_error", error=str(e))
                await asyncio.sleep(1)

    try:
        try:
            if args.no_wake_word:
                await console_input_loop()
            else:
                while True:
                    await asyncio.sleep(1)
        except (asyncio.CancelledError, KeyboardInterrupt):
            pass
    finally:
        shutdown()


def main() -> None:
    args = parse_args()
    config = load_config(args.config)
    setup_logging(config)

    qt_app = QApplication(sys.argv)
    qt_app.setApplicationName("JARVIS")
    qt_app.setQuitOnLastWindowClosed(False)

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    try:
        loop.run_until_complete(main_async(args, config, qt_app))
    except KeyboardInterrupt:
        pass
    finally:
        loop.close()


if __name__ == "__main__":
    main()
