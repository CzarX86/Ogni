from app.services.whatsapp_service import whatsapp_service
from app.services.whatsapp_dispatcher import whatsapp_dispatcher
import hashlib

class WhatsAppTools:
    def __init__(self, tenant_id: str):
        self.tenant_id = tenant_id
        # We use the tenant_id as the instance name for isolation
        self.instance_name = f"tenant_{tenant_id}"

    async def send_whatsapp_message(self, number: str, message: str) -> str:
        """
        Sends a WhatsApp message to a specific number.
        The number should be in international format (e.g., 5511999999999).
        
        :param number: The phone number of the recipient.
        :param message: The message content to send.
        :return: A confirmation message or error.
        """
        try:
            result = await whatsapp_dispatcher.send_text_reliable(
                instance_name=self.instance_name,
                number=number,
                text=message,
                idempotency_key=f"agent:{self.tenant_id}:{number}:{hashlib.sha256(message.encode('utf-8')).hexdigest()[:24]}",
                context_type="agent_tool",
                context_id=self.tenant_id,
            )
            if not result.get("ok") and result.get("status") != "retry_scheduled":
                return f"Failed to send message: {result.get('result', {}).get('error', 'unknown error')}"
            if result.get("status") == "retry_scheduled":
                return "Message queued for retry (temporary provider failure)."
            return "Message sent successfully!"
        except Exception as e:
            return f"Error sending message: {str(e)}"

    async def check_whatsapp_connection(self) -> str:
        """
        Checks if the WhatsApp instance is connected.
        
        :return: Connection status description.
        """
        result = await whatsapp_service.get_instance_status(self.instance_name)
        if "error" in result:
             return f"Error checking connection: {result['error']}"
        
        state = result.get("instance", {}).get("state", "unknown")
        if state == "open":
            return "WhatsApp is connected and ready."
        return f"WhatsApp is not connected. Current state: {state}. Please connect via settings."
