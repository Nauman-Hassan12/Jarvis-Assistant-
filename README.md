# 🎙️ JARVIS Desktop Assistant

[![Python Version](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Framework: PyQt6](https://img.shields.io/badge/UI-PyQt6-darkgreen.svg)](https://riverbankcomputing.com/software/pyqt/)
[![Speech Recognition: Faster-Whisper](https://img.shields.io/badge/STT-Faster--Whisper-orange.svg)](https://github.com/SYSTRAN/faster-whisper)
[![Voice Authentication: Resemblyzer](https://img.shields.io/badge/Auth-Resemblyzer-red.svg)](https://github.com/resemble-ai/Resemblyzer)

JARVIS is a **local, voice-activated AI desktop assistant** that runs entirely on your personal machine. It listens for a wake word, verifies that the voice belongs to the authorized user using biometric speaker identification, understands spoken commands, and executes deterministic actions on the computer. It is a local operational layer between the user and the operating system, prioritizing privacy and speed.

---

## 📑 Table of Contents

- [Project Overview](#-project-overview)
- [Key Features](#-key-features)
- [Architecture & Interaction Loop](#-architecture--interaction-loop)
- [Tech Stack](#-tech-stack)
- [Folder Structure](#-folder-structure)
- [Installation Instructions](#-installation-instructions)
- [Setup & Configuration](#-setup--configuration)
- [How to Run](#-how-to-run)
- [Example Usage](#-example-usage)
- [Troubleshooting](#-troubleshooting)
- [Future Improvements](#-future-improvements)
- [Contribution Guide](#-contribution-guide)
- [License](#-license)

---

## 🔍 Project Overview

### Why it exists
Most commercial voice assistants (Siri, Alexa, Google Assistant) are cloud-dependent, chat-oriented, and pose privacy concerns regarding personal desktop access. JARVIS is built with a **local-first philosophy**:
* **Privacy:** Voice biometrics, speech-to-text, and semantic indexing are executed locally.
* **Integrations:** Direct OS commands, desktop manipulation, and WhatsApp browser automation are controlled directly from a single event-driven Python runtime.
* **Deterministic Reliability:** Deterministic commands (e.g., "Open VSCode") are matched pattern-first to skip LLM latency entirely, falling back to LLM intent parsing only for complex natural language commands.

---

## ✨ Key Features

* **Voice Biometric Authentication:** Uses **Resemblyzer** to generate voice embeddings and verify user identity via cosine similarity before executing any command.
* **Offline Speech-to-Text:** Powered by **Faster-Whisper** for rapid, local transcription.
* **System Control:** Mute, increase/decrease volume, lock the workstation, or perform a shutdown/restart (with user confirmation).
* **Application Launching:** Subprocess-based application execution (e.g., VSCode, Spotify, Chrome).
* **Browser Automation:** Automated web searches and URL opening; automated message transmission via WhatsApp Web using **Playwright**.
* **Semantic File Search:** Indexes selected folders (Desktop, Documents, etc.) using **Sentence Transformers** to locate files semantically by matching query meanings.
* **Document Generation:** Converts verbal requests into formatted `.docx` files (daily plans, study lists, or summaries) using **python-docx**.
* **Workflows Engine:** Sequential automation triggers (e.g., "Start coding routine" launches editor, starts background music, opens documentation).
* **Interactive GUI & Tray:** Clean status tray icon and transparent command overlay showing transcript progress and execution status.

---

## 🏗️ Architecture & Interaction Loop

JARVIS is built as a **modular monolith** using a pub/sub **async event bus**. No two modules import each other directly; they communicate by emitting and subscribing to events.

### System Diagram

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Mic as Microphone Listener
    participant WW as WakeWord Detector (OpenWakeWord)
    participant Auth as Speaker Verifier (Resemblyzer)
    participant STT as Transcriber (Faster-Whisper)
    participant Bus as Event Bus
    participant Orch as Orchestrator
    participant Router as Intent Router (LLM/Pattern)
    participant Exec as Tool Executor
    participant Tool as Tool Classes
    participant TTS as Speaker (pyttsx3)

    User->>Mic: "Jarvis, open VSCode"
    Mic->>WW: Stream audio chunks (80ms)
    WW->>Bus: Emit WAKEWORD_DETECTED
    Bus->>Orch: Trigger on_wakeword()
    Orch->>Mic: Record 2.5s Verification Audio
    Orch->>Auth: Verify voice embedding
    Auth->>Bus: Emit SPEAKER_VERIFIED (True, similarity)
    Bus->>Orch: Trigger on_speaker_verified()
    Orch->>Mic: Record until silence
    Mic->>STT: Transcribe command audio
    STT->>Bus: Emit COMMAND_RECEIVED ("open vscode")
    Bus->>Orch: Trigger on_command_received()
    Orch->>Router: Parse transcript
    Router->>Bus: Emit INTENT_RESOLVED (tool: open_vscode)
    Bus->>Exec: Trigger tool execution
    Exec->>Tool: Execute (subprocess launch)
    Tool->>Bus: Emit TOOL_EXECUTION_COMPLETED
    Bus->>Orch: Trigger on_tool_completed()
    Orch->>TTS: Speak "Done. VSCode is open."
    TTS->>Bus: Emit RESPONSE_GENERATED
    Bus->>Orch: Reset state to IDLE
```

---

## 🛠️ Tech Stack

* **Core Runtime:** Python 3.12+ (Asyncio event-loop driven)
* **GUI / Overlays:** PyQt6 (transparent overlays, widget bindings)
* **Speech Recognition:** Faster-Whisper (CTranslate2 port)
* **Wake Word:** OpenWakeWord (Hey Jarvis pre-trained model)
* **Speaker ID:** Resemblyzer (256-dim voice d-vector comparisons)
* **Automation:** Playwright (Chromium session preservation) & PyAutoGUI (system controls)
* **Semantic Embeddings:** Sentence Transformers (`all-MiniLM-L6-v2`)
* **File Watcher:** Watchdog (notifies indexer of local filesystem additions/updates)
* **Database:** SQLite (local metadata storage, index database, commands cache)
* **Text-To-Speech:** pyttsx3 (offline SAPI5 / NSSpeechSynthesizer)
* **LLM Engine:** OpenAI API (`gpt-4o-mini` / `gpt-4o`) or Local **Ollama** (`llama3.2`)
* **Logging:** structlog (Machine-readable JSON logs)

---

## 📂 Folder Structure

```
jarvis/
├── main.py                  # App entry point, async event-loop configuration
├── .env.example             # Template for local environment configuration
├── requirements.txt         # Pinned python project dependencies
├── LICENSE                  # MIT License
├── README.md                # Project documentation
│
├── ai/                      # OpenAI/Ollama client connectors, intent parsers
│   ├── llm_client/          # Clients implementing standard completion interface
│   ├── prompts/             # Core LLM prompt definitions (.txt templates)
│   └── intent_parser/       # Natural language intent extraction
│
├── app/                     # UI components layer (zero business logic)
│   ├── gui/                 # Main settings panel
│   ├── overlays/            # Floating command overlay status bar
│   └── tray/                # System tray icon & settings bindings
│
├── auth/                    # Biometric speaker ID & wake word listeners
│   ├── wakeword/            # OpenWakeWord background thread detector
│   └── speaker/             # Voice biometric enroller & verification encoder
│       └── embeddings/      # Biometric profile destination (.gitkeep placeholder)
│
├── core/                    # System orchestrator, bus, router, and executor
│   ├── runtime/             # Orchestrator coordinating all event callbacks
│   ├── event_bus/           # Pub/sub async communication broker
│   ├── state/               # Enforces transition rules for the 7 system states
│   ├── planner/             # Breaks down compound tasks into tool chains
│   ├── executor/            # Checks permissions and runs tool executions
│   └── router/              # Fast pattern-matching and LLM fallback routing
│
├── interfaces/              # Physical layers (mic, keyboard, speaker hardware)
│   ├── voice/               # PyAudio recording and Whisper configurations
│   ├── tts/                 # Native OS text-to-speech speaker
│   └── input/               # Push-to-Talk pynput listeners
│
├── knowledge/               # Semantic search database, embeds, and index trackers
│   ├── indexer/             # Folder filesystem watcher updating vector stores
│   ├── embeddings/          # Sentence Transformers embedding engine
│   ├── search_engine/       # Vector ranking similarity calculator
│   └── metadata_store/      # SQLite CRUD tables manager
│
├── memory/                  # Session-scoped interaction history
│
├── tasks/                   # Task planners, workflows engine, and document makers
│   ├── planner/             # Agendas structuring
│   ├── scheduler/           # APScheduler background tasks manager
│   ├── workflows/           # Sequence run automation definitions (.yaml configs)
│   └── document_generator/  # python-docx template writer
│
├── tools/                   # Allowlisted capabilities classes (executors only)
│   ├── base_tool.py         # Standardized BaseTool contract & results format
│   ├── tool_registry.py     # Registry builder for class lookups
│   └── system/browser/...   # Specialized module tool scripts
│
├── configs/                 # Folder holding user settings configurations
│   ├── settings.yaml        # Main application settings config file
│   ├── schema.sql           # SQLite initial schema configurations
│   └── tool_allowlist.yaml  # Permissions limits for tool execution
│
├── docs/                    # Architectural documents and phases details
│   ├── PRD_TRD.md           # Engineering specifications
│   └── PHASES.md            # Execution milestones roadmap
│
├── logs/                    # Folder containing JSON rotation execution logs
│   └── .gitkeep             # Tracking placeholder
│
└── tests/                   # Test suite folder structure
    ├── unit/                # Component unit tests
    ├── integration/         # Orchestration flow tests
    └── fixtures/            # Mock LLM data and audio files
```

---

## 📥 Installation Instructions

### Prerequisites
1. **Python:** Ensure you have **Python 3.12.3** installed.
2. **PortAudio:** PyAudio requires PortAudio installed on your system:
   * **macOS:** `brew install portaudio`
   * **Linux:** `sudo apt-get install portaudio19-dev`
   * **Windows:** PortAudio is bundled inside the PyAudio wheel (no manual install needed).

### Installation Steps

1. **Clone the Repository:**
   ```bash
   git clone https://github.com/yourusername/jarvis.git
   cd jarvis
   ```

2. **Set Up Virtual Environment:**
   ```bash
   python -m venv venv
   # Activate on Windows:
   venv\Scripts\activate
   # Activate on macOS/Linux:
   source venv/bin/activate
   ```

3. **Install Dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Install Playwright Browsers:**
   ```bash
   playwright install chromium
   ```

---

## ⚙️ Setup & Configuration

1. **Initialize Environment Configuration:**
   Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
   Open `.env` and enter your OpenAI API key (required if using the OpenAI LLM provider):
   ```env
   OPENAI_API_KEY=sk-proj-YOURKEYHERE...
   ```

2. **Configure App Settings:**
   Open `config/settings.yaml` to modify:
   * **LLM Provider:** Set `llm.provider` to `"openai"` or `"ollama"`.
   * **Voice Settings:** Change silence timeouts, volume thresholds, or rates.
   * **Directories to Index:** Adjust `knowledge.indexed_folders` to scan folders on startup.
   * **PIN Code:** Set a fallback PIN (`speaker_verification.pin`) for security override.

---

## 🚀 How to Run

Before launching JARVIS, you must enroll your voice biometric profile.

### Step 1: Enroll Your Voice
Run the CLI enroller wizard:
```bash
python -m auth.speaker.enroller
```
You will be prompted to speak three verification phrases (e.g., reading a simple text on screen) for 3 seconds each. This compiles your personal embedding model (`auth/speaker/embeddings/authorized_user.npy`).

### Step 2: Launch JARVIS
Run the main entry script:
```bash
python main.py
```

### Optional Execution Arguments
* **Bypass Voice Biometrics (Development Only):**
  ```bash
  python main.py --bypass-auth
  ```
* **Disable Wake Word (Push-to-Talk Console Only):**
  ```bash
  python main.py --no-wake-word
  ```
  *In this mode, press `<Ctrl>+<Space>` to speak, or type commands directly into the terminal.*

---

## 💬 Example Usage

Once running, activate JARVIS by saying **"Hey Jarvis"** (or using your PTT shortcut).

| Spoken Command | Executed Action |
| --- | --- |
| *"Open VSCode"* | Launches Visual Studio Code immediately (deterministic pattern). |
| *"Search for Python async programming"* | Opens Chromium, navigates to Google, and performs the search. |
| *"Send Ali a WhatsApp saying I'm running ten minutes late"* | Automated navigation inside WhatsApp Web to deliver the message. |
| *"Mute system volume"* | Decreases OS speaker levels to zero. |
| *"Find that lecture presentation on database indexes"* | Scans metadata embeddings to locate and open the most relevant PDF/PPTX file. |
| *"Plan my day: 2 hours coding, lunch at 1, gym at 5"* | Renders a professional, timestamped `.docx` document to your Desktop. |
| *"Start my coding setup"* | Executes workflow routine (starts editor, opens browser guides, plays lo-fi). |

---

## 🖼️ Screenshots Section

*Visual presentation of the JARVIS layout:*

| System Tray Status | Command Overlay Active | Interactive Terminal |
| :---: | :---: | :---: |
| ![Tray Blue Dot](https://via.placeholder.com/150x150?text=System+Tray+Icon) | ![Pulsing Mic Overlay](https://via.placeholder.com/320x120?text=Command+Overlay) | ![Console Mode](https://via.placeholder.com/350x150?text=Interactive+Console) |
| *Icon showing blue (IDLE)* | *Showing pulsing overlay status* | *Console inputs when wake-word disabled* |

---

## 🔧 Troubleshooting

### 1. PyAudio Installation Failures
* **Error:** `pyaudio` compilation fails because of missing `portaudio.h`.
* **Fix:** Make sure you installed the PortAudio development headers.
  * Ubuntu: `sudo apt install portaudio19-dev`
  * macOS: `brew install portaudio` and then run `pip install pyaudio`.

### 2. Pyttsx3 Speaking Blocks GUI Thread
* **Symptom:** Overlay window freezes while speaking.
* **Explanation:** `pyttsx3` is synchronous. Ensure the `Speaker` class runs its `speak` calls inside `asyncio.to_thread` or utilizing `loop.run_in_executor`.

### 3. SQLite Database Locked Error
* **Error:** `sqlite3.OperationalError: database is locked`.
* **Fix:** Multiple database connections can lock files. JARVIS manages a single connection database in `store.py` with `check_same_thread=False` to handle simultaneous background thread indexes. Avoid writing manual connections outside the store layer.

### 4. WhatsApp Web Playwright Auth Timeout
* **Error:** Playwright fails to load QR code session.
* **Fix:** Run the browser in non-headless mode initially so you can manually scan the QR code. JARVIS preserves browser settings inside the user data directory, so authentication remains saved.

---

## 🔮 Future Improvements

- **Local Speech-to-Text Upgrade:** Integration of local Whisper finetunes for custom voice control terminology.
- **Dynamic Plugin Modules:** Drop-in custom plugins directory `/plugins/` allowing dynamically loaded third-party tools.
- **Companion Mobile App:** Mobile React Native client connected via local WebSockets (`ws_server.py`) to trigger tasks.
- **Calendar & Mail Toolsets:** CalDAV/ICS schedule readers and local SMTP mailing tools.

---

## 🤝 Contribution Guide

We welcome contributions to make JARVIS more capable!

1. Fork this repository.
2. Create a feature branch: `git checkout -b feature/cool-new-tool`
3. Write your new Tool class extending `BaseTool` (place in the correct subfolder under `tools/`).
4. Ensure your tool catches all internal exceptions and returns a structured `ToolResult`.
5. Register your tool inside `tools/tool_registry.py` and allowlist it in `configs/tool_allowlist.yaml`.
6. Run unit tests: `pytest tests/ -v`
7. Submit a pull request detailing your improvements.

---

## 📄 License

Distributed under the MIT License. See [LICENSE](LICENSE) for more details.
