from app.services.firebase import firebase_service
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
        Updates the ai_status document in Firestore.
        """
        status_data = {
            "is_busy": is_busy,
            "active_agent": agent_name if is_busy else None,
            "last_updated": datetime.utcnow()
        }
        # We use a specific doc per tenant for real-time listening
        firebase_service.db.collection("ai_status").document(self.tenant_id).set(status_data, merge=True)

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
