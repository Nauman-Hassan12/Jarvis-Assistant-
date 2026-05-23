# core/router/intent_router.py

import json
import structlog
from tools.base_tool import ToolCall
from ai.llm_client.base_client import BaseLLMClient
from tools.tool_registry import ToolRegistry

logger = structlog.get_logger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# DETERMINISTIC PATTERN TABLE
# Add new patterns here as new tools are added.
# Key: lowercase, stripped, punctuation-removed transcript.
# Value: ToolCall with all known parameters pre-filled.
# ─────────────────────────────────────────────────────────────────────────────
DETERMINISTIC_PATTERNS: dict[str, ToolCall] = {
    # App launching
    "open vscode":                  ToolCall("open_vscode", {}),
    "open vs code":                 ToolCall("open_vscode", {}),
    "launch vscode":                ToolCall("open_vscode", {}),
    "start vscode":                 ToolCall("open_vscode", {}),

    # System controls
    "lock screen":                  ToolCall("lock_screen", {}),
    "lock the screen":              ToolCall("lock_screen", {}),
    "lock my screen":               ToolCall("lock_screen", {}),
    "mute":                         ToolCall("volume_control", {"action": "mute"}),
    "unmute":                       ToolCall("volume_control", {"action": "unmute"}),
    "volume up":                    ToolCall("volume_control", {"action": "up", "amount": 10}),
    "volume down":                  ToolCall("volume_control", {"action": "down", "amount": 10}),
    "shut down":                    ToolCall("shutdown", {"action": "shutdown"}, requires_confirmation=True),
    "restart":                      ToolCall("shutdown", {"action": "restart"}, requires_confirmation=True),

    # Music
    "play music":                   ToolCall("control_music", {"action": "play"}),
    "pause music":                  ToolCall("control_music", {"action": "pause"}),
    "stop music":                   ToolCall("control_music", {"action": "pause"}),
    "skip":                         ToolCall("control_music", {"action": "skip"}),
    "skip song":                    ToolCall("control_music", {"action": "skip"}),
    "next song":                    ToolCall("control_music", {"action": "skip"}),

    # Browser
    "open browser":                 ToolCall("open_url", {"url": "about:blank"}),
    "open youtube":                 ToolCall("open_url", {"url": "https://youtube.com"}),
    "open github":                  ToolCall("open_url", {"url": "https://github.com"}),
}

class IntentRouter:
    def __init__(self, intent_parser):
        self._parser = intent_parser

    async def route(self, transcript: str) -> ToolCall | None:
        """
        Routes a transcript to a ToolCall.
        Returns None if intent cannot be determined.
        """
        # Stage 1: Deterministic
        normalized = transcript.lower().strip().rstrip(".!?").replace(",", "")
        if normalized in DETERMINISTIC_PATTERNS:
            tool_call = DETERMINISTIC_PATTERNS[normalized]
            logger.info("intent_deterministic", transcript=transcript,
                        tool=tool_call.tool_name)
            return tool_call

        # Stage 2: LLM Fallback
        logger.info("intent_llm_fallback", transcript=transcript)
        return await self._parser.parse(transcript)