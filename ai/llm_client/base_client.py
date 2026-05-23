"""
LLM Client — Abstract Base
===========================
Defines the interface all LLM clients must implement.
Switch between OpenAI and Ollama by swapping the implementation —
the rest of the system never changes.
"""

from abc import ABC, abstractmethod
import json
import structlog

logger = structlog.get_logger(__name__)


class LLMError(Exception):
    """Raised when an LLM API call fails after all retries."""
    pass


class BaseLLMClient(ABC):
    """
    Abstract LLM client. All implementations must satisfy this interface.

    Two main methods:
        complete(prompt)      → str   (raw text response)
        complete_json(prompt) → str   (guaranteed valid JSON string)
    """

    @abstractmethod
    async def complete(self, prompt: str,
                       system: str | None = None) -> str:
        """
        Send a prompt and return the raw text response.

        Args:
            prompt : The user message / prompt content.
            system : Optional system-level instruction.

        Returns:
            Raw response string from the model.

        Raises:
            LLMError: If the call fails after all retries.
        """
        ...

    @abstractmethod
    async def complete_json(self, prompt: str,
                            system: str | None = None) -> str:
        """
        Send a prompt and return a guaranteed JSON string.
        The implementation must use response_format=json_object or equivalent.
        Strips markdown fences if the model wraps output.

        Returns:
            Valid JSON string. Raises LLMError if JSON cannot be obtained.
        """
        ...

    @staticmethod
    def clean_json_response(raw: str) -> str:
        """Strip markdown code fences from LLM JSON responses."""
        raw = raw.strip()
        if raw.startswith("```"):
            lines = raw.split("\n")
            # Remove first and last line (the fences)
            inner = lines[1:-1] if lines[-1].strip() == "```" else lines[1:]
            raw = "\n".join(inner).strip()
        return raw

    @staticmethod
    def validate_json(raw: str) -> dict:
        """Parse and return a JSON dict. Raises ValueError on failure."""
        cleaned = BaseLLMClient.clean_json_response(raw)
        return json.loads(cleaned)
