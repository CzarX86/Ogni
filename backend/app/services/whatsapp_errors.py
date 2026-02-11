from typing import Any, Dict, Optional, Tuple


def extract_provider_error_message(result: Dict[str, Any]) -> str:
    response_payload = result.get("response")
    if isinstance(response_payload, dict):
        candidate = (
            response_payload.get("message")
            or response_payload.get("error")
            or response_payload.get("detail")
        )
        if isinstance(candidate, list):
            candidate = "; ".join(str(item) for item in candidate if item)
        if candidate:
            return str(candidate).strip()
    if response_payload is not None:
        return str(response_payload).strip()
    return str(result.get("error") or "").strip()


def _normalized_status_code(result: Dict[str, Any]) -> Optional[int]:
    status_code = result.get("status_code")
    try:
        return int(status_code) if status_code is not None else None
    except (TypeError, ValueError):
        return None


def _append_technical_detail(message: str, provider_message: str, limit: int = 220) -> str:
    if not provider_message:
        return message
    return f"{message} Detalhe técnico: {provider_message[:limit]}"


def humanize_whatsapp_error(
    result: Dict[str, Any],
    operation: str = "generic",
    include_technical_detail: bool = True,
) -> Tuple[int, str]:
    provider_message = extract_provider_error_message(result)
    status_code = _normalized_status_code(result)
    normalized = provider_message.lower()

    is_instance_disconnected = (
        "not connected" in normalized
        or "instance not found" in normalized
        or "instance does not exist" in normalized
        or "connection state" in normalized
        or "closed" in normalized
        or "logout" in normalized
        or "qr" in normalized
    )
    is_invalid_number = (
        "invalid number" in normalized
        or "number does not exist" in normalized
        or "recipient" in normalized
        or "jid" in normalized
        or "not a whatsapp" in normalized
        or ("phone number" in normalized and status_code in {400, 404, 422})
        or ("number" in normalized and status_code in {400, 404, 422})
    )
    is_auth_error = status_code in {401, 403} or "unauthorized" in normalized or "forbidden" in normalized
    is_rate_limited = status_code == 429 or "rate limit" in normalized or "too many requests" in normalized

    if operation == "send_message" and is_invalid_number:
        base = (
            "Não foi possível enviar a mensagem para esse número. "
            "Confirme DDI + DDD + número e se ele possui WhatsApp ativo."
        )
        return 400, _append_technical_detail(base, provider_message) if include_technical_detail else base

    if is_instance_disconnected:
        base = (
            "A instância do WhatsApp está desconectada. "
            "Conecte novamente no painel e tente outra vez."
        )
        return 503, _append_technical_detail(base, provider_message) if include_technical_detail else base

    if is_auth_error:
        base = (
            "Falha de autenticação com o provedor de WhatsApp. "
            "Verifique EVOLUTION_API_KEY e permissões da instância."
        )
        return 502, _append_technical_detail(base, provider_message) if include_technical_detail else base

    if is_rate_limited:
        base = (
            "O provedor de WhatsApp limitou temporariamente as requisições. "
            "Aguarde um pouco e tente novamente."
        )
        return 429, _append_technical_detail(base, provider_message) if include_technical_detail else base

    operation_message = {
        "status": "Não foi possível consultar o status do WhatsApp.",
        "connect": "Não foi possível conectar a instância do WhatsApp.",
        "disconnect": "Não foi possível desconectar a instância do WhatsApp.",
        "send_message": "Não foi possível enviar a mensagem via WhatsApp.",
        "request_code": "Não foi possível enviar o código via WhatsApp.",
    }.get(operation, "Erro ao comunicar com o WhatsApp.")

    if include_technical_detail:
        return 502, _append_technical_detail(operation_message, provider_message)
    return 502, operation_message
