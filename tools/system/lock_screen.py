import ctypes
from tools.base_tool import BaseTool, ToolResult

class LockScreenTool(BaseTool):
    name = "lock_screen"
    description = "Locks the Windows system screen."
    requires_confirmation = False

    input_schema = {
        "required": [],
        "optional": [],
        "properties": {}
    }

    async def execute(self, inputs: dict) -> ToolResult:
        try:
            ctypes.windll.user32.LockWorkStation()
            return ToolResult(success=True, result="Screen locked successfully.", error=None, execution_time_ms=0)
        except Exception as e:
            return ToolResult(success=False, result=None, error=str(e), execution_time_ms=0)
