"""Agent Hooks Module

Observability hooks for agent execution monitoring and logging.
"""
import logging
import time
from typing import Any, Optional
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


def before_tool_call_hook(agent: Any, tool: Any) -> bool:
    """
    Hook called before a tool is executed.
    
    Logs tool execution start and tracks timing.
    """
    tool_name = getattr(tool, 'name', str(tool))
    timestamp = datetime.now(timezone.utc).isoformat()
    
    logger.info(
        f"TOOL_CALL_START | "
        f"agent={agent.name if hasattr(agent, 'name') else 'unknown'} | "
        f"tool={tool_name} | "
        f"timestamp={timestamp}"
    )
    
    # Store start time in agent state for timing
    if hasattr(agent, 'state'):
        agent.state[f'_tool_start_time_{tool_name}'] = time.time()
    
    return True


def after_tool_call_hook(agent: Any, tool: Any, result: Any) -> Any:
    """
    Hook called after a tool is executed.
    
    Logs tool execution result and duration.
    """
    tool_name = getattr(tool, 'name', str(tool))
    timestamp = datetime.now(timezone.utc).isoformat()
    
    # Calculate duration
    duration_ms = None
    if hasattr(agent, 'state'):
        start_time = agent.state.get(f'_tool_start_time_{tool_name}')
        if start_time:
            duration_ms = (time.time() - start_time) * 1000
    
    # Determine success
    success = result is not None and not (isinstance(result, dict) and result.get('error'))
    
    # Log result
    result_preview = str(result)[:200] if result else 'None'
    
    logger.info(
        f"TOOL_CALL_END | "
        f"agent={agent.name if hasattr(agent, 'name') else 'unknown'} | "
        f"tool={tool_name} | "
        f"success={success} | "
        f"duration_ms={duration_ms:.2f if duration_ms else 'N/A'} | "
        f"timestamp={timestamp} | "
        f"result_preview={result_preview}"
    )
    
    return result


def before_agent_run_hook(agent: Any, message: str) -> bool:
    """
    Hook called before agent runs.
    
    Logs agent execution start.
    """
    timestamp = datetime.now(timezone.utc).isoformat()
    message_preview = message[:100] if message else 'Empty'
    
    logger.info(
        f"AGENT_RUN_START | "
        f"agent={agent.name if hasattr(agent, 'name') else 'unknown'} | "
        f"message_preview={message_preview} | "
        f"timestamp={timestamp}"
    )
    
    return True


def after_agent_run_hook(agent: Any, response: Any) -> Any:
    """
    Hook called after agent runs.
    
    Logs agent execution completion.
    """
    timestamp = datetime.now(timezone.utc).isoformat()
    
    response_content = ''
    if hasattr(response, 'content'):
        response_content = response.content[:200] if response.content else 'Empty'
    else:
        response_content = str(response)[:200]
    
    logger.info(
        f"AGENT_RUN_END | "
        f"agent={agent.name if hasattr(agent, 'name') else 'unknown'} | "
        f"timestamp={timestamp} | "
        f"response_preview={response_content}"
    )
    
    return response


def on_tool_error_hook(agent: Any, tool: Any, error: Exception) -> None:
    """
    Hook called when a tool raises an error.
    
    Logs the error for monitoring and debugging.
    """
    tool_name = getattr(tool, 'name', str(tool))
    timestamp = datetime.now(timezone.utc).isoformat()
    
    logger.error(
        f"TOOL_ERROR | "
        f"agent={agent.name if hasattr(agent, 'name') else 'unknown'} | "
        f"tool={tool_name} | "
        f"error_type={type(error).__name__} | "
        f"error={str(error)[:500]} | "
        f"timestamp={timestamp}"
    )


def on_agent_error_hook(agent: Any, error: Exception) -> None:
    """
    Hook called when agent execution fails.
    
    Logs the error for monitoring and debugging.
    """
    timestamp = datetime.now(timezone.utc).isoformat()
    
    logger.error(
        f"AGENT_ERROR | "
        f"agent={agent.name if hasattr(agent, 'name') else 'unknown'} | "
        f"error_type={type(error).__name__} | "
        f"error={str(error)[:500]} | "
        f"timestamp={timestamp}"
    )


def get_agent_hooks() -> dict:
    """
    Get all agent hooks for configuration.
    
    Returns:
        Dictionary of hook functions for agent configuration
    """
    return {
        'before_tool_call': before_tool_call_hook,
        'after_tool_call': after_tool_call_hook,
        'before_run': before_agent_run_hook,
        'after_run': after_agent_run_hook,
        'on_tool_error': on_tool_error_hook,
        'on_error': on_agent_error_hook,
    }
