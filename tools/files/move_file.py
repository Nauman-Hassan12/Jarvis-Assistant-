import os
import shutil
from tools.base_tool import BaseTool, ToolResult

class MoveFileTool(BaseTool):
    name = "move_file"
    description = "Moves a file from a source to a destination."
    requires_confirmation = True

    input_schema = {
        "required": ["source", "destination"],
        "optional": [],
        "properties": {
            "source": { "type": "string", "description": "Absolute path to source file." },
            "destination": { "type": "string", "description": "Absolute path to destination folder." }
        }
    }

    async def execute(self, inputs: dict) -> ToolResult:
        src = inputs.get("source")
        dst = inputs.get("destination")
        try:
            shutil.move(src, dst)
            return ToolResult(success=True, result=f"Moved file to {dst}", error=None, execution_time_ms=0)
        except Exception as e:
            return ToolResult(success=False, result=None, error=str(e), execution_time_ms=0)
