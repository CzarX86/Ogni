import re
from typing import Any, Dict, Optional


_BASE64_RE = re.compile(r"^[A-Za-z0-9+/=\r\n]+$")


def _as_base64_image(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None

    candidate = value.strip()
    if not candidate:
        return None

    if candidate.startswith("data:image/"):
        return candidate

    compact = candidate.replace("\n", "").replace("\r", "")
    # Heuristic: raw image base64 payloads are usually long and only base64 chars.
    if len(compact) >= 100 and _BASE64_RE.fullmatch(compact):
        return f"data:image/png;base64,{compact}"
    return None


def _find_base64_image(payload: Any) -> Optional[str]:
    if isinstance(payload, dict):
        # Priority keys first.
        for key in ("base64", "qrBase64", "qrbase64", "qrcode", "qrCode"):
            if key in payload:
                parsed = _as_base64_image(payload.get(key))
                if parsed:
                    return parsed
                nested = _find_base64_image(payload.get(key))
                if nested:
                    return nested

        for value in payload.values():
            nested = _find_base64_image(value)
            if nested:
                return nested

    if isinstance(payload, list):
        for item in payload:
            nested = _find_base64_image(item)
            if nested:
                return nested

    return _as_base64_image(payload)


def _find_pairing_code(payload: Any) -> Optional[str]:
    if isinstance(payload, dict):
        for key in ("pairingCode", "pairing_code"):
            value = payload.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
        for value in payload.values():
            nested = _find_pairing_code(value)
            if nested:
                return nested
    if isinstance(payload, list):
        for item in payload:
            nested = _find_pairing_code(item)
            if nested:
                return nested
    return None


def normalize_qr_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Normalize several Evolution API response formats into:
    - base64 (data URI, when available)
    - pairingCode (when available)
    """
    response: Dict[str, Any] = {}

    base64 = _find_base64_image(payload)
    pairing_code = _find_pairing_code(payload)

    if base64:
        response["base64"] = base64
    if pairing_code:
        response["pairingCode"] = pairing_code
    if not response:
        response["raw"] = payload

    return response
