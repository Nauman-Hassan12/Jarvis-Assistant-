import webbrowser
import urllib.parse
from tools.base_tool import BaseTool, ToolResult

class WebSearchTool(BaseTool):
    name = "web_search"
    description = "Performs a web search for a given query using the default browser."
    requires_confirmation = False

    input_schema = {
        "required": ["query"],
        "optional": [],
        "properties": {
            "query": {
                "type": "string",
                "description": "The search query."
            }
        }
    }

    async def execute(self, inputs: dict) -> ToolResult:
        try:
            query = inputs.get("query")
            url = f"https://www.google.com/search?q={urllib.parse.quote(query)}"
            webbrowser.open(url)
            return ToolResult(success=True, result=f"Searched for '{query}'", error=None, execution_time_ms=0)
        except Exception as e:
            return ToolResult(success=False, result=None, error=str(e), execution_time_ms=0)
