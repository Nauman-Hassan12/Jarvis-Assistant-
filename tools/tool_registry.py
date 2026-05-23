# tools/tool_registry.py

from tools.base_tool import BaseTool
from tools.vscode.open_vscode import OpenVSCodeTool
from tools.whatsapp.send_message import SendWhatsAppMessageTool
from tools.browser.open_url import OpenURLTool
from tools.browser.web_search import WebSearchTool
from tools.music.control_music import ControlMusicTool
from tools.files.open_file import OpenFileTool
from tools.files.search_files import SearchFilesTool
from tools.files.move_file import MoveFileTool
from tools.system.volume_control import VolumeControlTool
from tools.system.lock_screen import LockScreenTool
from tools.system.shutdown import ShutdownTool
from tools.documents.generate_document import GenerateDocumentTool

class ToolRegistry:
    """
    Central registry of all available tools.
    Built once at startup. Read-only after initialization.
    """
    def __init__(self, searcher=None, llm_client=None):
        self._searcher = searcher
        self._llm_client = llm_client
        self._tools: dict[str, BaseTool] = {}
        self._register_all()

    def _register_all(self) -> None:
        all_tools: list[BaseTool] = [
            OpenVSCodeTool(),
            SendWhatsAppMessageTool(),
            OpenURLTool(),
            WebSearchTool(),
            ControlMusicTool(),
            OpenFileTool(),
            SearchFilesTool(),
            MoveFileTool(),
            VolumeControlTool(),
            LockScreenTool(),
            ShutdownTool(),
            GenerateDocumentTool(),
        ]
        for tool in all_tools:
            assert tool.name not in self._tools, f"Duplicate tool name: {tool.name}"
            self._tools[tool.name] = tool

    def get(self, name: str) -> BaseTool | None:
        return self._tools.get(name)

    def all_descriptions(self) -> list[dict]:
        """
        Returns tool metadata for injection into LLM prompts.
        Each entry: {name, description, required_inputs, optional_inputs}
        """
        return [
            {
                "name": t.name,
                "description": t.description,
                "required_inputs": t.input_schema.get("required", []),
                "optional_inputs": t.input_schema.get("optional", []),
                "properties": t.input_schema.get("properties", {})
            }
            for t in self._tools.values()
        ]