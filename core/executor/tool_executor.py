# core/executor/tool_executor.py

import time
import structlog
from tools.tool_registry import ToolRegistry
from tools.base_tool import ToolCall, ToolResult
from core.event_bus.bus import EventBus

logger = structlog.get_logger(__name__)

class ToolExecutor:
    def __init__(self, registry: ToolRegistry, event_bus: EventBus, allowlist: dict):
        self._registry = registry
        self._bus = event_bus
        self._allowlist = allowlist  # Loaded from config/tool_allowlist.yaml

    async def execute(self, tool_call: ToolCall) -> ToolResult:
        tool_name = tool_call.tool_name
        parameters = tool_call.parameters

        # Step 1: Check allowlist
        tool_config = self._allowlist.get("tools", {}).get(tool_name)
        if tool_config is None or not tool_config.get("enabled", False):
            await self._bus.emit("TOOL_EXECUTION_FAILED", {
                "tool_name": tool_name,
                "error": f"Tool '{tool_name}' is not in the allowlist or is disabled.",
                "execution_time_ms": 0
            })
            return ToolResult(success=False, result=None,
                              error=f"Tool '{tool_name}' is not allowed.",
                              execution_time_ms=0)

        # Step 2: Look up tool
        tool = self._registry.get(tool_name)
        if tool is None:
            await self._bus.emit("TOOL_EXECUTION_FAILED", {
                "tool_name": tool_name,
                "error": f"Tool '{tool_name}' not found in registry.",
                "execution_time_ms": 0
            })
            return ToolResult(success=False, result=None,
                              error=f"Unknown tool: {tool_name}",
                              execution_time_ms=0)

        # Step 3: Validate inputs
        valid, error_msg = tool.validate_inputs(parameters)
        if not valid:
            return ToolResult(success=False, result=None,
                              error=error_msg, execution_time_ms=0)

        # Step 4: Emit start event
        await self._bus.emit("TOOL_EXECUTION_STARTED", {
            "tool_name": tool_name, "parameters": parameters
        })

        # Step 5: Execute
        start = time.time()
        result = await tool.execute(parameters)
        result.execution_time_ms = int((time.time() - start) * 1000)

        # Step 6: Emit result event
        event = "TOOL_EXECUTION_COMPLETED" if result.success else "TOOL_EXECUTION_FAILED"
        await self._bus.emit(event, {
            "tool_name": tool_name,
            "result": result.result,
            "success": result.success,
            "error": result.error,
            "execution_time_ms": result.execution_time_ms
        })

        logger.info("tool_executed",
                    tool=tool_name,
                    success=result.success,
                    execution_time_ms=result.execution_time_ms)

        return result