import webbrowser
from tools.base_tool import BaseTool, ToolResult

class OpenURLTool(BaseTool):
    name = "open_url"
    description = "Opens a given URL in the default web browser."
    requires_confirmation = False

    input_schema = {
        "required": ["url"],
        "optional": [],
        "properties": {
            "url": {
                "type": "string",
                "description": "The URL to open."
            }
        }
    }

    async def execute(self, inputs: dict) -> ToolResult:
        try:
            url = inputs.get("url")
            webbrowser.open(url)
            return ToolResult(success=True, result=f"Opened {url}", error=None, execution_time_ms=0)
        except Exception as e:
            return ToolResult(success=False, result=None, error=str(e), execution_time_ms=0)
