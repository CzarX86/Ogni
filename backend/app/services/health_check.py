import httpx
import logging
from typing import Dict, Any
from datetime import datetime, timezone
from app.services.supabase import get_supabase_client
from app.services.alert_service import send_ops_alert
import os
import uuid

logger = logging.getLogger("psicosecretary")

class HealthCheckService:
    def __init__(self, evolution_api_url: str, api_key: str):
        self.evolution_api_url = (evolution_api_url or "").rstrip("/")
        self.api_key = (api_key or "").strip()
        self.active_probe_enabled = os.getenv("EVOLUTION_HEALTH_ACTIVE_PROBE", "0") == "1"

    def is_enabled(self) -> bool:
        return bool(self.evolution_api_url and self.api_key)

    async def check_evolution_api(self) -> Dict[str, Any]:
        """
        Verifica se a Evolution API está UP e funcional.

        Por padrão executa somente um health check passivo.
        O probe ativo (cria/deleta instância temporária) só roda quando
        EVOLUTION_HEALTH_ACTIVE_PROBE=1.
        """
        if not self.evolution_api_url:
            return {"status": "disabled", "error": "EVOLUTION_API_URL não configurada."}
        if not self.api_key:
            return {"status": "disabled", "error": "EVOLUTION_API_KEY não configurada."}

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(f"{self.evolution_api_url}/")
                if response.status_code != 200:
                    return {"status": "down", "error": f"Health check failed (HTTP {response.status_code})"}

                base_result = {
                    "status": "up",
                    "details": {
                        "health_status_code": response.status_code,
                        "version": response.json().get("version", "unknown"),
                        "probe_mode": "active" if self.active_probe_enabled else "passive"
                    }
                }

                if not self.active_probe_enabled:
                    return base_result

                headers = {"apikey": self.api_key, "Content-Type": "application/json"}
                test_instance = f"health_check_{uuid.uuid4().hex[:10]}"
                created_instance = False

                create_payload = {
                    "instanceName": test_instance,
                    "integration": "WHATSAPP-BAILEYS"
                }
                try:
                    create_response = await client.post(
                        f"{self.evolution_api_url}/instance/create",
                        json=create_payload,
                        headers=headers
                    )

                    if create_response.status_code in [200, 201]:
                        created_instance = True
                    elif create_response.status_code == 409:
                        # Instância já existe: seguimos para checagem de status.
                        created_instance = True
                    else:
                        return {"status": "error", "error": f"Instance creation failed: {create_response.text}"}

                    status_response = await client.get(
                        f"{self.evolution_api_url}/instance/connectionState/{test_instance}",
                        headers=headers
                    )

                    if status_response.status_code != 200:
                        return {"status": "error", "error": f"Status check failed: {status_response.text}"}

                    status_data = status_response.json()
                    instance_state = status_data.get("instance", {}).get("state", "unknown")

                    if instance_state in ["open", "connecting", "close"]:
                        return {
                            "status": "up",
                            "details": {
                                **base_result.get("details", {}),
                                "instance_state": instance_state,
                                "active_probe": status_data
                            }
                        }
                    return {
                        "status": "warning",
                        "details": status_data,
                        "error": f"Instance state: {instance_state}"
                    }
                finally:
                    if created_instance:
                        try:
                            await client.delete(
                                f"{self.evolution_api_url}/instance/delete/{test_instance}",
                                headers=headers
                            )
                        except Exception:
                            # Cleanup best-effort.
                            pass

        except Exception as e:
            logger.error(f"Health check error: {str(e)}")
            return {"status": "error", "error": str(e)}

    def humanize_error(self, error: str) -> str:
        """Humaniza mensagens de erro para exibição."""
        error_map = {
            "Connection failed": "Falha na conexão com o servidor WhatsApp",
            "Instance creation failed": "Não foi possível criar instância de teste",
            "Status check failed": "Erro ao verificar status da instância",
            "Health check failed": "Servidor da API não responde",
            "timeout": "Tempo limite excedido na conexão",
            "network": "Problema de rede detectado"
        }
        
        for key, human_msg in error_map.items():
            if key.lower() in error.lower():
                return human_msg
        
        return f"Erro desconhecido: {error}"

    async def perform_daily_check(self):
        """Executa o health check diário e salva no Supabase."""
        result = await self.check_evolution_api()

        # Humanizar erro se houver
        if "error" in result:
            result["human_error"] = self.humanize_error(result["error"])

        # Salvar no Supabase
        supabase = get_supabase_client()
        supabase.table("system_health").upsert({
            "health_key": "evolution_api",
            "status": result.get("status", "unknown"),
            "details": result.get("details"),
            "error": result.get("error"),
            "human_error": result.get("human_error"),
            "last_check": datetime.now(timezone.utc).isoformat(),
        }, on_conflict="health_key").execute()

        if result.get("status") in {"down", "error", "warning"}:
            await send_ops_alert(
                "evolution_health_issue",
                {
                    "status": result.get("status"),
                    "error": result.get("human_error") or result.get("error"),
                    "details": result.get("details"),
                },
            )
        
        logger.info(f"Daily health check completed: {result['status']}")

# Instância global
health_check_service = None

def get_health_check_service():
    global health_check_service
    if health_check_service is None:
        evolution_api_url = os.getenv("EVOLUTION_API_URL")
        api_key = os.getenv("EVOLUTION_API_KEY")
        health_check_service = HealthCheckService(evolution_api_url, api_key)
    return health_check_service
