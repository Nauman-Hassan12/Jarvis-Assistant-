"""
Intent Parser
=============
Sends the user's transcript to the LLM with a structured prompt listing all
available tools, and parses the JSON response into a ToolCall.
Used as Stage 2 fallback by IntentRouter when deterministic matching fails.
"""

import json
from pathlib import Path
import structlog
from tools.base_tool import ToolCall
from ai.llm_client.base_client import BaseLLMClient, LLMError

logger = structlog.get_logger(__name__)

PROMPT_PATH = Path("ai/prompts/intent_parser.txt")
MIN_CONFIDENCE = 0.6   # Ignore LLM responses with confidence below this


class IntentParser:
    """
    LLM-powered intent parser.

    Args:
        llm_client : Any BaseLLMClient implementation.
        registry   : ToolRegistry — used to inject tool descriptions into prompt.
    """

    def __init__(self, llm_client: BaseLLMClient, registry) -> None:
        self._llm = llm_client
        self._registry = registry
        self._prompt_template = self._load_prompt()

    def _load_prompt(self) -> str:
        if not PROMPT_PATH.exists():
            raise FileNotFoundError(
                f"Intent parser prompt not found at '{PROMPT_PATH}'. "
                "Ensure ai/prompts/intent_parser.txt exists."
            )
        return PROMPT_PATH.read_text(encoding="utf-8")

    async def parse(self, transcript: str) -> ToolCall | None:
        """
        Parse a transcript into a ToolCall using the LLM.

        Args:
            transcript: The raw spoken command from STT.

        Returns:
            ToolCall if the LLM identifies a tool with sufficient confidence.
            None if intent is unknown or confidence is too low.
        """
        tool_descriptions = json.dumps(
            self._registry.all_descriptions(), indent=2
        )
        prompt = (
            self._prompt_template
            .replace("{{TOOL_DESCRIPTIONS}}", tool_descriptions)
            .replace("{{TRANSCRIPT}}", transcript)
        )

        try:
            raw_response = await self._llm.complete_json(prompt)
            parsed = json.loads(raw_response)

            tool_name = parsed.get("tool_name")
            parameters = parsed.get("parameters", {})
            confidence = float(parsed.get("confidence", 0.0))
            reasoning = parsed.get("reasoning", "")

            logger.debug("intent_parser_response",
                         tool_name=tool_name,
                         confidence=confidence,
                         reasoning=reasoning)

            if tool_name is None:
                return None

            if confidence < MIN_CONFIDENCE:
                logger.info("intent_confidence_too_low",
                            tool=tool_name,
                            confidence=confidence,
                            min=MIN_CONFIDENCE)
                return None

            if self._registry.get(tool_name) is None:
                logger.warning("intent_unknown_tool_name", tool=tool_name)
                return None

            return ToolCall(
                tool_name=tool_name,
                parameters=parameters,
                confidence=confidence,
            )

        except (json.JSONDecodeError, KeyError, ValueError) as exc:
            logger.error("intent_parser_json_error",
                         error=str(exc),
                         transcript=transcript)
            return None
        except LLMError as exc:
            logger.error("intent_parser_llm_error", error=str(exc))
            return None
