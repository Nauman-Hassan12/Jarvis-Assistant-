# tools/base_tool.py

from dataclasses import dataclass, field
from typing import Any
from abc import ABC, abstractmethod

@dataclass
class ToolResult:
    """
    Standard return type for all tool executions.
    Tools NEVER raise exceptions. All errors are captured here.
    """
    success: bool
    result: Any               # The meaningful output. String for most tools.
                              # File path for document tools. Dict for search tools.
    error: str | None         # Human-readable error if success=False. None if success=True.
    execution_time_ms: int    # How long tool.execute() took.

    def to_speech(self) -> str:
        """Converts result to a short TTS-appropriate string (under 15 words)."""
        if self.success:
            return str(self.result) if self.result else "Done."
        return f"Something went wrong. {self.error or 'Please try again.'}"

@dataclass
class ToolCall:
    """
    The structured output of intent routing.
    Passed from the router to the executor.
    """
    tool_name: str            # Must match BaseTool.name exactly.
    parameters: dict          # Inputs to pass to tool.execute().
    requires_confirmation: bool = False  # Dangerous tools set this True.
    confidence: float = 1.0   # 0.0–1.0. From LLM if LLM-routed, 1.0 if deterministic.

class BaseTool(ABC):
    """
    Abstract base class for all JARVIS tools.

    Rules for all subclasses:
    - name must be unique snake_case across all tools.
    - description must be a single sentence, clear enough for the LLM to understand
      when to use this tool vs other tools.
    - input_schema defines what execute() accepts.
    - execute() MUST catch all exceptions internally. NEVER raise from execute().
    - execute() MUST return a ToolResult. Always.
    """

    name: str                # e.g. "send_whatsapp_message"
    description: str         # e.g. "Sends a WhatsApp message to a named contact."
    requires_confirmation: bool = False   # True for dangerous/irreversible tools.

    input_schema: dict = field(default_factory=lambda: {
        "required": [],       # List of required parameter names.
        "optional": [],       # List of optional parameter names.
        "properties": {}      # JSON Schema property definitions.
        # Example property:
        # "contact_name": {
        #     "type": "string",
        #     "description": "Full name of the WhatsApp contact"
        # }
    })

    @abstractmethod
    async def execute(self, inputs: dict) -> ToolResult:
        """
        Execute the tool with the given inputs.

        Args:
            inputs: Dict of parameter names to values. Validated by executor
                    before this is called — required fields are guaranteed present.

        Returns:
            ToolResult with success=True and a meaningful result,
            OR ToolResult with success=False and a human-readable error.

        This method MUST NOT raise. Wrap everything in try/except.
        """
        ...

    def validate_inputs(self, inputs: dict) -> tuple[bool, str | None]:
        """
        Checks that all required inputs are present.
        Returns (True, None) if valid.
        Returns (False, "error message") if invalid.
        Called by executor before execute().
        """
        for required_key in self.input_schema.get("required", []):
            if required_key not in inputs:
                return False, f"Missing required input: '{required_key}'"
            if inputs[required_key] is None or inputs[required_key] == "":
                return False, f"Required input '{required_key}' is empty"
        return True, None