import httpx
import os
from typing import Optional, Dict, Any
import asyncio
from dotenv import load_dotenv

load_dotenv()

class WhatsAppService:
    def __init__(self):
        self.base_url = os.getenv("EVOLUTION_API_URL", "http://localhost:8080").rstrip("/")
        self.api_key = os.getenv("EVOLUTION_API_KEY", "psico_admin_key_2026_x7y9")
        self.instance_integration = os.getenv("EVOLUTION_INSTANCE_INTEGRATION")
        self.instance_number = os.getenv("EVOLUTION_INSTANCE_NUMBER")
        self.headers = {
            "apikey": self.api_key,
            "Content-Type": "application/json"
        }
        self.timeout = float(os.getenv("EVOLUTION_API_TIMEOUT", "10"))
        self.max_retries = int(os.getenv("EVOLUTION_API_RETRIES", "3"))
        self.retry_backoff = float(os.getenv("EVOLUTION_API_RETRY_BACKOFF", "0.5"))

    @staticmethod
    def _is_invalid_integration_error(result: Dict[str, Any]) -> bool:
        message = str(result.get("error", "")).lower()
        if "invalid integration" in message:
            return True

        response = result.get("response")
        if isinstance(response, dict):
            raw_message = response.get("message") or response.get("error") or response.get("detail")
            if isinstance(raw_message, list):
                raw_message = " ".join(str(item) for item in raw_message)
            if raw_message and "invalid integration" in str(raw_message).lower():
                return True
        return False

    async def _request(self, method: str, path: str, **kwargs) -> Dict[str, Any]:
        url = f"{self.base_url}{path}"
        for attempt in range(1, self.max_retries + 1):
            try:
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    response = await client.request(method, url, headers=self.headers, **kwargs)
                    if response.status_code == 204:
                        return {"ok": True}
                    response.raise_for_status()
                    if "application/json" in response.headers.get("content-type", ""):
                        return response.json()
                    return {"raw": response.text}
            except httpx.HTTPStatusError as e:
                status_code = e.response.status_code
                try:
                    payload = e.response.json()
                except Exception:
                    payload = {"detail": e.response.text}
                message = payload.get("message") or payload.get("error") or payload.get("detail") or str(e)
                # Do not retry for 4xx client errors
                if status_code < 500:
                    return {"error": message, "status_code": status_code, "response": payload}
                if attempt >= self.max_retries:
                    return {"error": message, "status_code": status_code, "response": payload}
            except Exception as e:
                if attempt >= self.max_retries:
                    return {"error": str(e)}
                await asyncio.sleep(self.retry_backoff * attempt)

    async def get_instance_status(self, instance_name: str) -> Dict[str, Any]:
        """Checks the connection status of a WhatsApp instance."""
        return await self._request("GET", f"/instance/connectionState/{instance_name}")

    async def create_instance(self, instance_name: str) -> Dict[str, Any]:
        """Creates a new Evolution API instance."""
        core_payload: Dict[str, Any] = {
            "instanceName": instance_name,
            "token": instance_name,
            "qrcode": True
        }
        if self.instance_number:
            core_payload["number"] = self.instance_number

        # Evolution v2 requires integration field.
        # We prioritize the configured value, fallback to WHATSAPP-BAILEYS (safe for v2).
        integration_candidates = []
        if self.instance_integration:
            integration_candidates.append(self.instance_integration)
        
        # Add common v2 and v1 fallback candidates
        integration_candidates.extend(["WHATSAPP-BAILEYS", "BAILEYS", ""])

        seen = set()
        last_result: Dict[str, Any] = {"error": "Falha ao criar instância."}

        for integration in integration_candidates:
            if integration in seen:
                continue
            seen.add(integration)

            payload = dict(core_payload)
            if integration:
                payload["integration"] = integration

            result = await self._request(
                "POST",
                "/instance/create",
                json=payload
            )
            
            if "error" not in result:
                return result

            last_result = result
            # If the error is not about 'integration', it's a real problem (like 401, 403, 500)
            if not self._is_invalid_integration_error(result):
                return result

        return last_result

    async def send_message(self, instance_name: str, number: str, message: str) -> Dict[str, Any]:
        """Sends a text message via WhatsApp."""
        # Ensure number is in international format without +
        clean_number = "".join(filter(str.isdigit, number))

        # Modern Evolution v2 format (text field at root)
        # We include both text and textMessage for maximum compatibility across v1/v2
        payload = {
            "number": clean_number,
            "text": message,
            "textMessage": {
                "text": message
            },
            "options": {
                "delay": 1200,
                "presence": "composing"
            }
        }

        return await self._request(
            "POST",
            f"/message/sendText/{instance_name}",
            json=payload
        )

    @staticmethod
    def _extract_profile_picture_url(payload: Dict[str, Any]) -> Optional[str]:
        candidates = [
            payload.get("profilePictureUrl"),
            payload.get("profilePictureURL"),
            payload.get("pictureUrl"),
            payload.get("pictureURL"),
            payload.get("url"),
            payload.get("base64"),
        ]

        instance_data = payload.get("instance")
        if isinstance(instance_data, dict):
            candidates.extend([
                instance_data.get("profilePictureUrl"),
                instance_data.get("pictureUrl"),
                instance_data.get("url"),
            ])

        for value in candidates:
            if isinstance(value, str) and value.strip():
                return value.strip()
        return None

    async def fetch_profile_picture_url(self, instance_name: str, number: str) -> Dict[str, Any]:
        """
        Best-effort lookup for a contact's profile picture on Evolution API.
        The provider has endpoint variations across versions, so we try common patterns.
        """
        clean_number = "".join(filter(str.isdigit, number))
        if not clean_number:
            return {"error": "Número inválido para buscar avatar."}

        attempts: list[tuple[str, str, dict]] = [
            ("GET", f"/chat/fetchProfilePictureUrl/{instance_name}", {"params": {"number": clean_number}}),
            ("POST", f"/chat/fetchProfilePictureUrl/{instance_name}", {"json": {"number": clean_number}}),
            ("POST", f"/chat/fetchProfilePictureUrl/{instance_name}", {"json": {"number": f"{clean_number}@s.whatsapp.net"}}),
            ("GET", f"/chat/profilePictureUrl/{instance_name}/{clean_number}", {}),
        ]

        last_error: Optional[Dict[str, Any]] = None
        for method, path, kwargs in attempts:
            result = await self._request(method, path, **kwargs)
            if "error" in result:
                last_error = result
                continue

            picture_url = self._extract_profile_picture_url(result)
            if picture_url:
                return {"url": picture_url, "provider_payload": result}

            raw = result.get("raw")
            if isinstance(raw, str) and raw.startswith("http"):
                return {"url": raw, "provider_payload": result}

            last_error = {"error": "Resposta sem URL de avatar.", "response": result}

        if last_error:
            return last_error
        return {"error": "Não foi possível buscar avatar no WhatsApp."}

    async def get_qr_code(self, instance_name: str) -> Dict[str, Any]:
        """Retrieves the QR code for connection."""
        return await self._request("GET", f"/instance/connect/{instance_name}")

    async def logout_instance(self, instance_name: str) -> Dict[str, Any]:
        """Logs out from the WhatsApp instance."""
        return await self._request("DELETE", f"/instance/logout/{instance_name}")

# Singleton instance
whatsapp_service = WhatsAppService()
