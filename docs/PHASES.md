# Development Phases Roadmap

This document outlines the step-by-step phased development roadmap for the **JARVIS Desktop Assistant**. The implementation is designed to be modular and incremental, with each phase laying the foundation for subsequent features.

---

## Phase 1: Core Assistant Foundation
**Goal:** Establish the core event-driven loop and ensure the wake-to-execution pipeline works end-to-end.

### Build Order & Milestones
1. **Scaffolding:** Folders, virtual environment, `requirements.txt`, environment variables.
2. **EventBus (`core/event_bus/bus.py`):** Pub/sub async communication channel.
3. **StateMachine (`core/state/state_machine.py`):** 7 core states with transition constraints.
4. **Microphone (`interfaces/voice/microphone.py`):** Recording utility.
5. **WakeWordDetector (`auth/wakeword/detector.py`):** OpenWakeWord background listener.
6. **SpeakerVerifier (`auth/speaker/verifier.py`):** Resemblyzer voice biometrics.
7. **Transcriber (`interfaces/voice/transcriber.py`):** Faster-Whisper offline engine.
8. **Speaker (`interfaces/tts/speaker.py`):** pyttsx3 offline text-to-speech engine.
9. **BaseTool & ToolResult (`tools/base_tool.py`):** Tool interfaces.
10. **OpenVSCodeTool (`tools/vscode/open_vscode.py`):** First system integration tool.
11. **ToolRegistry (`tools/tool_registry.py`):** Central directory of active capabilities.
12. **ToolExecutor (`core/executor/tool_executor.py`):** Executes allowlisted tools.
13. **IntentRouter v1 (`core/router/intent_router.py`):** Handles deterministic pattern matching.
14. **Orchestrator (`core/runtime/orchestrator.py`):** Drives state changes via event subscribers.
15. **TrayIcon & Overlay (`app/tray/`, `app/overlays/`):** PyQt6 GUI display for states.
16. **Logging:** Daily log rotation with structlog.

**Success Criteria:** Firing "Jarvis" → speaker verified → saying "open vscode" → editor opens → voice confirmation spoken.

---

## Phase 2: Productivity & Automation Layer
**Goal:** Extend assistant capabilities with browser automation, music playback control, desktop macros, and LLM fallback routing.

### Key Components
* **LLM Client (`ai/llm_client/openai_client.py`):** Integrates OpenAI `gpt-4o-mini` and `gpt-4o`.
* **IntentRouter v2:** Embeds LLM-driven intent parsing when deterministic matching misses.
* **Playwright Tools:**
  * `send_whatsapp_message`: Automated WhatsApp Web.
  * `web_search`: Google search and scraper.
  * `open_url`: Navigating URLs.
* **PyAutoGUI Tools:**
  * `volume_control`: Adjusting Windows master audio.
  * `lock_screen`: Lock workstation.
  * `shutdown`: Safe restart/shutdown (requires confirmation).
* **Workflow Runner (`tasks/workflows/workflow_runner.py`):** Runs sequential YAML setups (e.g. `coding_setup.yaml`).

---

## Phase 3: Semantic Intelligence Layer
**Goal:** Implement local file indexing, vector storage, and semantic similarity searching.

### Key Components
* **Embedder (`knowledge/embeddings/embedder.py`):** Local `all-MiniLM-L6-v2` encoder running on CPU.
* **Metadata Store (`knowledge/metadata_store/store.py`):** SQLite tables managing file system index and embeddings.
* **File Indexer (`knowledge/indexer/file_indexer.py`):** Background directory watchdog using the `watchdog` library.
* **Search Engine (`knowledge/search_engine/searcher.py`):** Ranks documents by cosine similarity.
* **Search Files Tool (`tools/files/search_files.py`):** Semantic voice search tool.
* **Session Memory (`memory/session_memory.py`):** Last 5 interactions stored to provide follow-up LLM context.

---

## Phase 4: Generative Productivity Engine
**Goal:** Automate document creation (Word plans/notes/reports) and structured task decomposition.

### Key Components
* **LLM Prompt Library (`ai/prompts/`):** Version-controlled system prompts for specific documents (e.g. daily plans, study plans, summaries).
* **DailyPlanner (`tasks/planner/daily_planner.py`):** Generates structured plans from spoken agendas.
* **DocumentGenerator (`tasks/document_generator/generator.py`):** Renders plan structures to `.docx` files.
* **TaskPlanner (`core/planner/task_planner.py`):** Breaks down complex commands into a series of executable tool calls.

---

## Phase 5: Advanced Extensions
**Goal:** Offline LLMs, background task scheduling, local APIs, and distribution packaging.

### Key Components
* **Ollama Client (`ai/llm_client/ollama_client.py`):** Support for offline local models (e.g. Llama 3.2).
* **TaskScheduler (`tasks/scheduler/task_scheduler.py`):** Background scheduled jobs with APScheduler.
* **WebSocket Server (`interfaces/websocket/ws_server.py`):** Exposes system states and command receipt for companion apps/browser extensions.
* **Plugin System:** Dynamic loading of modules from `/plugins/` folder.
* **Packaging:** PyInstaller compilation into a single Windows executable.
