"""
Ollama LLM Client — Phase 5
============================
Local LLM client using Ollama (http://localhost:11434).
Same interface as OpenAIClient. Switch via config: llm.provider: "ollama".
Run: ollama pull mistral  (or llama3.1)
"""

import asyncio
import json
import aiohttp
import structlog
from ai.llm_client.base_client import BaseLLMClient, LLMError

logger = structlog.get_logger(__name__)


class OllamaClient(BaseLLMClient):
    """
    Ollama local LLM client. Connects to the Ollama HTTP API.
    No API key needed. Fully offline.

    Args:
        model    : Local model name e.g. "mistral", "llama3.1"
        base_url : Ollama server URL (default: http://localhost:11434)
        timeout  : Request timeout in seconds.
    """

    def __init__(self, model: str = "mistral",
                 base_url: str = "http://localhost:11434",
                 timeout: float = 30.0) -> None:
        self._model = model
        self._base_url = base_url.rstrip("/")
        self._timeout = aiohttp.ClientTimeout(total=timeout)
        logger.info("ollama_client_ready", model=model, base_url=base_url)

    async def complete(self, prompt: str,
                       system: str | None = None,
                       json_mode: bool = False,
                       **kwargs) -> str:
        """Send prompt to Ollama and return text response."""
        payload = {
            "model": self._model,
            "prompt": prompt,
            "stream": False,
        }
        if system:
            payload["system"] = system
        if json_mode:
            payload["format"] = "json"

        try:
            async with aiohttp.ClientSession(timeout=self._timeout) as session:
                async with session.post(
                    f"{self._base_url}/api/generate",
                    json=payload
                ) as resp:
                    resp.raise_for_status()
                    data = await resp.json()
                    return data.get("response", "")
        except Exception as exc:
            logger.error("ollama_request_failed", error=str(exc))
            raise LLMError(f"Ollama request failed: {exc}") from exc

    async def complete_json(self, prompt: str,
                            system: str | None = None,
                            **kwargs) -> str:
        """
        Send prompt requesting JSON output.
        Ollama has native JSON mode via format="json".
        """
        response = await self.complete(prompt, system=system, json_mode=True)
        cleaned = self.clean_json_response(response)

        # Validate it's actually JSON before returning
        try:
            json.loads(cleaned)
        except json.JSONDecodeError as exc:
            logger.error("ollama_json_parse_failed", error=str(exc), response=response[:200])
            raise LLMError(f"Ollama returned invalid JSON: {exc}") from exc

        return cleaned
