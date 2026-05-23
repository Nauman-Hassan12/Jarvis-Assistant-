import asyncio
from tools.base_tool import BaseTool, ToolResult

class SendWhatsAppMessageTool(BaseTool):
    name = "send_whatsapp_message"
    description = "Sends a WhatsApp message."
    requires_confirmation = True

    input_schema = {
        "required": ["contact", "message"],
        "optional": [],
        "properties": {
            "contact": { "type": "string", "description": "Name of contact." },
            "message": { "type": "string", "description": "Message to send." }
        }
    }

    async def execute(self, inputs: dict) -> ToolResult:
        contact = inputs.get("contact")
        message = inputs.get("message")
        try:
            # Playwright automation would go here.
            # Using a stub for the sake of the environment.
            await asyncio.sleep(1)
            return ToolResult(success=True, result=f"Message sent to {contact}.", error=None, execution_time_ms=0)
        except Exception as e:
            return ToolResult(success=False, result=None, error=str(e), execution_time_ms=0)
