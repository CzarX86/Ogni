import httpx
import os
from typing import Optional, Dict, Any

class WhatsAppService:
    def __init__(self):
        self.base_url = os.getenv("EVOLUTION_API_URL", "http://localhost:8080")
        self.api_key = os.getenv("EVOLUTION_API_KEY", "my_secure_api_key_123")
        self.headers = {
            "apikey": self.api_key,
            "Content-Type": "application/json"
        }

    async def get_instance_status(self, instance_name: str) -> Dict[str, Any]:
        """Checks the connection status of a WhatsApp instance."""
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(
                    f"{self.base_url}/instance/connectionState/{instance_name}",
                    headers=self.headers
                )
                return response.json()
            except Exception as e:
                return {"error": str(e)}

    async def create_instance(self, instance_name: str) -> Dict[str, Any]:
        """Creates a new Evolution API instance."""
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    f"{self.base_url}/instance/create",
                    headers=self.headers,
                    json={
                        "instanceName": instance_name,
                        "token": instance_name, # Simple token for now
                        "qrcode": True
                    }
                )
                return response.json()
            except Exception as e:
                return {"error": str(e)}

    async def send_message(self, instance_name: str, number: str, message: str) -> Dict[str, Any]:
        """Sends a text message via WhatsApp."""
        # Ensure number is in international format without +
        clean_number = "".join(filter(str.isdigit, number))
        
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    f"{self.base_url}/message/sendText/{instance_name}",
                    headers=self.headers,
                    json={
                        "number": clean_number,
                        "options": {
                            "delay": 1200,
                            "presence": "composing"
                        },
                        "textMessage": {
                            "text": message
                        }
                    }
                )
                return response.json()
            except Exception as e:
                return {"error": str(e)}

    async def get_qr_code(self, instance_name: str) -> Dict[str, Any]:
        """Retrieves the QR code for connection."""
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(
                    f"{self.base_url}/instance/connect/{instance_name}",
                    headers=self.headers
                )
                return response.json()
            except Exception as e:
                return {"error": str(e)}

# Singleton instance
whatsapp_service = WhatsAppService()
