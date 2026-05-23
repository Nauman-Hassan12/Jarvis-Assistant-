import pyautogui
from tools.base_tool import BaseTool, ToolResult

class VolumeControlTool(BaseTool):
    name = "volume_control"
    description = "Controls system volume (mute, unmute, up, down)."
    requires_confirmation = False

    input_schema = {
        "required": ["action"],
        "optional": ["amount"],
        "properties": {
            "action": {
                "type": "string",
                "enum": ["mute", "unmute", "up", "down"]
            },
            "amount": {
                "type": "integer",
                "description": "Amount to increase or decrease (default 10)."
            }
        }
    }

    async def execute(self, inputs: dict) -> ToolResult:
        action = inputs.get("action")
        amount = inputs.get("amount", 10)
        
        try:
            if action == "mute" or action == "unmute":
                pyautogui.press("volumemute")
                return ToolResult(success=True, result=f"Volume {action}d.", error=None, execution_time_ms=0)
            elif action == "up":
                for _ in range(amount // 2):
                    pyautogui.press("volumeup")
                return ToolResult(success=True, result=f"Volume increased by {amount}.", error=None, execution_time_ms=0)
            elif action == "down":
                for _ in range(amount // 2):
                    pyautogui.press("volumedown")
                return ToolResult(success=True, result=f"Volume decreased by {amount}.", error=None, execution_time_ms=0)
            return ToolResult(success=False, result=None, error="Unknown action", execution_time_ms=0)
        except Exception as e:
            return ToolResult(success=False, result=None, error=str(e), execution_time_ms=0)
