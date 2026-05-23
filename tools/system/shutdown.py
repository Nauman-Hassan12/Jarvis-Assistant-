import os
from tools.base_tool import BaseTool, ToolResult

class ShutdownTool(BaseTool):
    name = "shutdown"
    description = "Shuts down or restarts the computer."
    requires_confirmation = True

    input_schema = {
        "required": ["action"],
        "optional": [],
        "properties": {
            "action": {
                "type": "string",
                "enum": ["shutdown", "restart"],
                "description": "Action to perform."
            }
        }
    }

    async def execute(self, inputs: dict) -> ToolResult:
        action = inputs.get("action")
        try:
            if action == "restart":
                os.system("shutdown /r /t 1")
                return ToolResult(success=True, result="Restarting computer...", error=None, execution_time_ms=0)
            else:
                os.system("shutdown /s /t 1")
                return ToolResult(success=True, result="Shutting down computer...", error=None, execution_time_ms=0)
        except Exception as e:
            return ToolResult(success=False, result=None, error=str(e), execution_time_ms=0)
