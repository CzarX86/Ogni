from app.services.whatsapp_service import whatsapp_service
import asyncio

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
            result = await whatsapp_service.send_message(self.instance_name, number, message)
            if "error" in result:
                return f"Failed to send message: {result['error']}"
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
