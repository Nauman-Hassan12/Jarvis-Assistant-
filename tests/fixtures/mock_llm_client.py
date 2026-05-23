# tests/fixtures/mock_llm_client.py

from ai.llm_client.base_client import BaseLLMClient
import json

class MockLLMClient(BaseLLMClient):
    """
    Returns pre-set responses. Used in all tests that would otherwise call OpenAI.
    Set .next_response before calling .complete_json().
    """

    def __init__(self):
        self.next_response: dict = {}
        self.calls: list[str] = []  # Stores prompts for assertion

    async def complete(self, prompt: str, system: str | None = None) -> str:
        self.calls.append(prompt)
        return json.dumps(self.next_response)

    async def complete_json(self, prompt: str, system: str | None = None) -> str:
        return await self.complete(prompt, system)