import subprocess
from tools.base_tool import BaseTool, ToolResult

class OpenVSCodeTool(BaseTool):
    name = "open_vscode"
    description = "Opens Visual Studio Code, optionally at a specific folder."
    requires_confirmation = False

    input_schema = {
        "required": [],
        "optional": ["folder_path"],
        "properties": {
            "folder_path": { "type": "string", "description": "Path to open in VSCode." }
        }
    }

    async def execute(self, inputs: dict) -> ToolResult:
        folder = inputs.get("folder_path", "")
        try:
            cmd = ["code"]
            if folder:
                cmd.append(folder)
            subprocess.Popen(cmd, shell=True)
            return ToolResult(success=True, result="VSCode launched.", error=None, execution_time_ms=0)
        except Exception as e:
            return ToolResult(success=False, result=None, error=str(e), execution_time_ms=0)
