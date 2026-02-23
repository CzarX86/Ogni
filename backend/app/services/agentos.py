import os
from typing import Optional
from fastapi import FastAPI

try:
    from agno.os import AgentOS
except Exception:  # pragma: no cover - optional dependency
    AgentOS = None  # type: ignore


class AgentOSConfig:
    base_url: Optional[str]
    api_url: Optional[str]
    enable: bool

    def __init__(self) -> None:
        self.base_url = os.getenv("AGENTOS_BASE_URL", "").strip() or None
        self.api_url = os.getenv("AGENTOS_API_URL", "").strip() or None
        self.enable = bool(self.base_url or self.api_url)


def attach_agentos(app: FastAPI) -> None:
    config = AgentOSConfig()
    if not config.enable:
        return
    if AgentOS is None:
        # library not installed, but env was set
        app.logger if hasattr(app, "logger") else None
        return

    agent_os = AgentOS(base_app=app)
    app.mount("/agentos", agent_os.get_app())
