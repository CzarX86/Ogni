"""Error Handling Framework

Unified error handling for PsicoSecretary application.
"""
from typing import Optional, Dict, Any, List
from datetime import datetime, timezone


class PsicoSecretaryError(Exception):
    """
    Base exception for all PsicoSecretary errors.
    
    Attributes:
        message: Human-readable error message
        code: Machine-readable error code
        status_code: HTTP status code
        context: Additional error context
    """
    
    def __init__(
        self,
        message: str,
        code: str,
        status_code: int = 500,
        context: Optional[Dict[str, Any]] = None,
    ):
        self.message = message
        self.code = code
        self.status_code = status_code
        self.context = context or {}
        self.timestamp = datetime.now(timezone.utc)
        
        super().__init__(self.message)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert error to dictionary for API responses."""
        return {
            "error": {
                "code": self.code,
                "message": self.message,
                "status_code": self.status_code,
                "context": self.context,
                "timestamp": self.timestamp.isoformat(),
            }
        }
    
    def __str__(self) -> str:
        return f"[{self.code}] {self.message}"


# ============================================================================
# Agent Errors
# ============================================================================

class AgentExecutionError(PsicoSecretaryError):
    """Error during agent execution."""
    
    def __init__(self, agent_name: str, reason: str, **context):
        super().__init__(
            message=f"Agent '{agent_name}' failed: {reason}",
            code="agent_execution_failed",
            status_code=500,
            context={"agent_name": agent_name, "reason": reason, **context},
        )


class AgentTimeoutError(PsicoSecretaryError):
    """Agent execution timed out."""
    
    def __init__(self, agent_name: str, timeout_seconds: int):
        super().__init__(
            message=f"Agent '{agent_name}' timed out after {timeout_seconds}s",
            code="agent_timeout",
            status_code=504,
            context={"agent_name": agent_name, "timeout_seconds": timeout_seconds},
        )


class ToolExecutionError(PsicoSecretaryError):
    """Error during tool execution."""
    
    def __init__(self, tool_name: str, reason: str, **context):
        super().__init__(
            message=f"Tool '{tool_name}' failed: {reason}",
            code="tool_execution_failed",
            status_code=500,
            context={"tool_name": tool_name, "reason": reason, **context},
        )


class ToolNotFoundError(PsicoSecretaryError):
    """Requested tool not found."""
    
    def __init__(self, tool_name: str):
        super().__init__(
            message=f"Tool '{tool_name}' not found",
            code="tool_not_found",
            status_code=404,
            context={"tool_name": tool_name},
        )


# ============================================================================
# Data Errors
# ============================================================================

class DataValidationError(PsicoSecretaryError):
    """Data validation failed."""
    
    def __init__(self, field: str, reason: str, **context):
        super().__init__(
            message=f"Validation failed for '{field}': {reason}",
            code="data_validation_failed",
            status_code=400,
            context={"field": field, "reason": reason, **context},
        )


class DataNotFoundError(PsicoSecretaryError):
    """Requested data not found."""
    
    def __init__(self, resource_type: str, resource_id: str):
        super().__init__(
            message=f"{resource_type} '{resource_id}' not found",
            code="data_not_found",
            status_code=404,
            context={"resource_type": resource_type, "resource_id": resource_id},
        )


class DataConflictError(PsicoSecretaryError):
    """Data conflict (e.g., duplicate)."""
    
    def __init__(self, resource_type: str, reason: str):
        super().__init__(
            message=f"Conflict with {resource_type}: {reason}",
            code="data_conflict",
            status_code=409,
            context={"resource_type": resource_type, "reason": reason},
        )


# ============================================================================
# External Service Errors
# ============================================================================

class ExternalServiceError(PsicoSecretaryError):
    """External service error."""
    
    def __init__(self, service_name: str, reason: str, **context):
        super().__init__(
            message=f"External service '{service_name}' failed: {reason}",
            code="external_service_failed",
            status_code=502,
            context={"service_name": service_name, "reason": reason, **context},
        )


class ExternalServiceTimeoutError(PsicoSecretaryError):
    """External service timeout."""
    
    def __init__(self, service_name: str, timeout_seconds: int):
        super().__init__(
            message=f"External service '{service_name}' timed out after {timeout_seconds}s",
            code="external_service_timeout",
            status_code=504,
            context={"service_name": service_name, "timeout_seconds": timeout_seconds},
        )


class ExternalServiceUnavailableError(PsicoSecretaryError):
    """External service unavailable."""
    
    def __init__(self, service_name: str):
        super().__init__(
            message=f"External service '{service_name}' is unavailable",
            code="external_service_unavailable",
            status_code=503,
            context={"service_name": service_name},
        )


# ============================================================================
# Authentication & Authorization Errors
# ============================================================================

class AuthenticationError(PsicoSecretaryError):
    """Authentication failed."""
    
    def __init__(self, reason: str = "Authentication failed"):
        super().__init__(
            message=reason,
            code="authentication_failed",
            status_code=401,
            context={"reason": reason},
        )


class AuthorizationError(PsicoSecretaryError):
    """Authorization failed (insufficient permissions)."""
    
    def __init__(self, resource: str, action: str):
        super().__init__(
            message=f"Not authorized to {action} {resource}",
            code="authorization_failed",
            status_code=403,
            context={"resource": resource, "action": action},
        )


# ============================================================================
# AI/LLM Errors
# ============================================================================

class AIModelUnavailableError(PsicoSecretaryError):
    """AI model unavailable."""
    
    def __init__(self, model_id: str):
        super().__init__(
            message=f"AI model '{model_id}' is unavailable",
            code="ai_model_unavailable",
            status_code=503,
            context={"model_id": model_id},
        )


class AIModelTimeoutError(PsicoSecretaryError):
    """AI model timeout."""
    
    def __init__(self, model_id: str, timeout_seconds: int):
        super().__init__(
            message=f"AI model '{model_id}' timed out after {timeout_seconds}s",
            code="ai_model_timeout",
            status_code=504,
            context={"model_id": model_id, "timeout_seconds": timeout_seconds},
        )


class AIModelResponseError(PsicoSecretaryError):
    """AI model returned invalid response."""
    
    def __init__(self, model_id: str, reason: str):
        super().__init__(
            message=f"AI model '{model_id}' returned invalid response: {reason}",
            code="ai_model_response_error",
            status_code=500,
            context={"model_id": model_id, "reason": reason},
        )


# ============================================================================
# Error Handler Utilities
# ============================================================================

def handle_error(error: Exception) -> Dict[str, Any]:
    """
    Handle any error and return standardized error response.
    
    Args:
        error: Exception to handle
    
    Returns:
        Standardized error dictionary
    """
    if isinstance(error, PsicoSecretaryError):
        return error.to_dict()
    
    # Wrap unknown exceptions
    wrapped = PsicoSecretaryError(
        message=str(error),
        code="internal_error",
        status_code=500,
        context={"exception_type": type(error).__name__},
    )
    return wrapped.to_dict()


def is_client_error(error: Exception) -> bool:
    """Check if error is a client error (4xx)."""
    if isinstance(error, PsicoSecretaryError):
        return 400 <= error.status_code < 500
    return False


def is_server_error(error: Exception) -> bool:
    """Check if error is a server error (5xx)."""
    if isinstance(error, PsicoSecretaryError):
        return 500 <= error.status_code < 600
    return True


def is_retryable_error(error: Exception) -> bool:
    """Check if error is retryable."""
    if isinstance(error, PsicoSecretaryError):
        return error.code in {
            "agent_timeout",
            "external_service_timeout",
            "external_service_unavailable",
            "ai_model_timeout",
            "ai_model_unavailable",
        }
    return False


def get_error_summary(errors: List[Exception]) -> Dict[str, Any]:
    """
    Get summary of multiple errors.
    
    Args:
        errors: List of exceptions
    
    Returns:
        Error summary dictionary
    """
    if not errors:
        return {"count": 0}
    
    error_codes = {}
    for error in errors:
        if isinstance(error, PsicoSecretaryError):
            code = error.code
        else:
            code = type(error).__name__
        
        error_codes[code] = error_codes.get(code, 0) + 1
    
    return {
        "count": len(errors),
        "by_code": error_codes,
        "client_errors": sum(1 for e in errors if is_client_error(e)),
        "server_errors": sum(1 for e in errors if is_server_error(e)),
    }
