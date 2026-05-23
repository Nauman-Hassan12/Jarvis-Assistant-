from tools.base_tool import BaseTool, ToolResult

class SearchFilesTool(BaseTool):
    name = "search_files"
    description = "Searches for files semantically."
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
        query = inputs.get("query")
        # In a full implementation, this calls knowledge.searcher
        return ToolResult(success=True, result=f"Searched for files matching '{query}'.", error=None, execution_time_ms=0)
