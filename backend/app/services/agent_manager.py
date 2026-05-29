from app.services.supabase import get_supabase_client
from datetime import datetime
from contextlib import contextmanager


class AgentManager:
    """
    Handles AI agent status and lifecycle, ensuring the frontend knows
    when the AI is active.
    """
    def __init__(self, tenant_id: str):
        self.tenant_id = tenant_id

    def set_status(self, is_busy: bool, agent_name: str = "general"):
        """
        Updates the ai_status document in PostgreSQL.
        """
        supabase = get_supabase_client()
        status_config = {
            "is_busy": is_busy,
            "active_agent": agent_name if is_busy else None,
        }

        existing = supabase.table("ai_status").select("*").eq("psychologist_id", self.tenant_id).execute()

        if existing.data:
            supabase.table("ai_status").update(
                {"config": status_config}
            ).eq("psychologist_id", self.tenant_id).execute()
        else:
            supabase.table("ai_status").insert({
                "psychologist_id": self.tenant_id,
                "config": status_config,
            }).execute()

    @contextmanager
    def track(self, agent_name: str):
        """
        Context manager to wrap agent calls.
        Usage:
            with agent_manager.track("VirtualSecretary"):
                # run agent logic
        """
        self.set_status(True, agent_name)
        try:
            yield
        finally:
            self.set_status(False, agent_name)


# Helper function to get a manager for a tenant
def get_agent_manager(tenant_id: str):
    return AgentManager(tenant_id)
