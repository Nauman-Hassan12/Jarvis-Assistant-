"""
OpenAI LLM Client
=================
OpenAI API implementation with retry logic, timeout handling,
and JSON-mode support. Uses gpt-4o-mini for intent parsing
and gpt-4o for planning/document generation.
"""

import asyncio
import os
import json
import structlog
from openai import AsyncOpenAI, APITimeoutError, RateLimitError, APIError
from ai.llm_client.base_client import BaseLLMClient, LLMError

logger = structlog.get_logger(__name__)


class OpenAIClient(BaseLLMClient):
    """
    AsyncOpenAI client with:
        - Configurable models for intent vs. planning tasks.
        - Automatic retry with exponential backoff.
        - JSON mode via response_format.
        - Timeout enforcement.
    """

    RETRY_DELAYS = [1.0, 2.0, 4.0]  # Seconds between retry attempts

    def __init__(self, model: str = "gpt-4o-mini",
                 planning_model: str = "gpt-4o",
                 timeout: float = 10.0,
                 max_retries: int = 3) -> None:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise EnvironmentError(
                "OPENAI_API_KEY environment variable not set. "
                "Add it to your .env file."
            )
        self._client = AsyncOpenAI(api_key=api_key, timeout=timeout)
        self._model = model
        self._planning_model = planning_model
        self._timeout = timeout
        self._max_retries = max_retries
        logger.info("openai_client_ready", model=model, planning_model=planning_model)

    async def complete(self, prompt: str,
                       system: str | None = None,
                       use_planning_model: bool = False) -> str:
        """Send a prompt and return raw text response."""
        model = self._planning_model if use_planning_model else self._model
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        return await self._call_with_retry(model, messages, json_mode=False)

    async def complete_json(self, prompt: str,
                            system: str | None = None,
                            use_planning_model: bool = False) -> str:
        """Send a prompt and return a guaranteed JSON string."""
        model = self._planning_model if use_planning_model else self._model
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        return await self._call_with_retry(model, messages, json_mode=True)

    async def _call_with_retry(self, model: str, messages: list,
                                json_mode: bool) -> str:
        """Make the API call with exponential backoff retry."""
        last_error = None
        for attempt in range(self._max_retries):
            try:
                kwargs = dict(model=model, messages=messages)
                if json_mode:
                    kwargs["response_format"] = {"type": "json_object"}

                response = await self._client.chat.completions.create(**kwargs)
                content = response.choices[0].message.content or ""

                logger.debug("llm_response_received",
                             model=model,
                             tokens=response.usage.total_tokens if response.usage else 0,
                             attempt=attempt + 1)
                return content

            except APITimeoutError as exc:
                last_error = exc
                logger.warning("llm_timeout", attempt=attempt + 1, model=model)
            except RateLimitError as exc:
                last_error = exc
                logger.warning("llm_rate_limited", attempt=attempt + 1)
            except APIError as exc:
                last_error = exc
                logger.error("llm_api_error", error=str(exc), attempt=attempt + 1)
            except Exception as exc:
                last_error = exc
                logger.error("llm_unexpected_error", error=str(exc), exc_info=True)

            if attempt < self._max_retries - 1:
                delay = self.RETRY_DELAYS[min(attempt, len(self.RETRY_DELAYS) - 1)]
                logger.info("llm_retry_delay", delay=delay, next_attempt=attempt + 2)
                await asyncio.sleep(delay)

        raise LLMError(f"LLM call failed after {self._max_retries} attempts: {last_error}")
