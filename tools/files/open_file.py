import os
from tools.base_tool import BaseTool, ToolResult

class OpenFileTool(BaseTool):
    name = "open_file"
    description = "Opens a file using the default OS application."
    requires_confirmation = False

    input_schema = {
        "required": ["path"],
        "optional": [],
        "properties": {
            "path": {
                "type": "string",
                "description": "Absolute path to the file."
            }
        }
    }

    async def execute(self, inputs: dict) -> ToolResult:
        path = inputs.get("path")
        try:
            if not os.path.exists(path):
                return ToolResult(success=False, result=None, error=f"File not found: {path}", execution_time_ms=0)
            os.startfile(path)
            return ToolResult(success=True, result=f"Opened file {os.path.basename(path)}", error=None, execution_time_ms=0)
        except Exception as e:
            return ToolResult(success=False, result=None, error=str(e), execution_time_ms=0)
