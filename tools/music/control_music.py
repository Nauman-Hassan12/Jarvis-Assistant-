import pyautogui
from tools.base_tool import BaseTool, ToolResult

class ControlMusicTool(BaseTool):
    name = "control_music"
    description = "Controls media playback (play, pause, skip, previous)."
    requires_confirmation = False

    input_schema = {
        "required": ["action"],
        "optional": [],
        "properties": {
            "action": {
                "type": "string",
                "enum": ["play", "pause", "skip", "previous"]
            }
        }
    }

    async def execute(self, inputs: dict) -> ToolResult:
        action = inputs.get("action")
        try:
            if action in ["play", "pause"]:
                pyautogui.press("playpause")
            elif action == "skip":
                pyautogui.press("nexttrack")
            elif action == "previous":
                pyautogui.press("prevtrack")
            return ToolResult(success=True, result=f"Music action '{action}' performed.", error=None, execution_time_ms=0)
        except Exception as e:
            return ToolResult(success=False, result=None, error=str(e), execution_time_ms=0)
