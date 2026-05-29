from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import json
import os
from typing import Any, Dict, Optional

from app.services.supabase import get_supabase_client

MOCK_PAYMENTS_COLLECTION = "mock_payment_transactions"
MOCK_PAYMENT_MODE = "mock"
MOCK_PAYMENT_NOTICE = (
    "Sistema de pagamento em fase de teste. Nenhum dado financeiro real foi processado."
)
MOCK_PAYMENT_HASH_ALGO = "sha256"
MOCK_PAYMENT_SIGN_ALGO = "hmac-sha256"
MOCK_PAYMENT_KEY_VERSION = "v1"
DEFAULT_MOCK_SIGNING_KEY = "psicosecretary_mock_payments_local_only_change_me"


@dataclass(frozen=True)
class MockParty:
    entity_type: str
    entity_id: str
    display_name: str


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _normalize_currency(value: Optional[str]) -> str:
    raw = (value or "BRL").strip().upper()
    return raw or "BRL"


def _normalize_money(value: Any, fallback: float = 0.0) -> float:
    try:
        parsed = float(value)
    except Exception:
        return float(fallback)
    if parsed < 0:
        return 0.0
    return round(parsed, 2)


def _normalize_percent(value: Any, fallback: float = 0.0) -> float:
    try:
        parsed = float(value)
    except Exception:
        return float(fallback)
    if parsed < 0:
        return 0.0
    if parsed > 100:
        return 100.0
    return round(parsed, 4)


def _status_from_seed(seed: str, success_rate: float = 0.94) -> str:
    digest = hashlib.sha1(seed.encode("utf-8")).hexdigest()
    bucket = int(digest[:8], 16) % 1000
    threshold = int(max(0.0, min(success_rate, 1.0)) * 1000)
    return "succeeded" if bucket < threshold else "failed"


def _build_payment_id(flow_type: str, reference_key: str) -> str:
    normalized_flow = (flow_type or "generic").strip().lower() or "generic"
    normalized_reference = (reference_key or "default").strip().lower() or "default"
    digest = hashlib.sha1(f"{normalized_flow}:{normalized_reference}".encode("utf-8")).hexdigest()
    return f"pay_{digest[:18]}"


def _serialize_value(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, list):
        return [_serialize_value(item) for item in value]
    if isinstance(value, dict):
        return {key: _serialize_value(item) for key, item in value.items()}
    return value


def _canonical_json(value: Any) -> str:
    serialized = _serialize_value(value)
    return json.dumps(serialized, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


def _sha256_hex(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _get_signing_key() -> bytes:
    raw = str(os.getenv("MOCK_PAYMENT_SIGNING_KEY", "")).strip()
    env = str(os.getenv("ENV", "")).strip().lower()
    if not raw and env == "production":
        raise RuntimeError("MOCK_PAYMENT_SIGNING_KEY must be configured in production.")
    key = raw or DEFAULT_MOCK_SIGNING_KEY
    return key.encode("utf-8")


def _hmac_hex(message: str) -> str:
    return hmac.new(_get_signing_key(), message.encode("utf-8"), hashlib.sha256).hexdigest()


def _sort_key_created(item: Dict[str, Any]) -> datetime:
    value = item.get("created_at")
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except Exception:
            return datetime.min
    return datetime.min


def _latest_transactions_for_psychologist(psychologist_id: str, fetch_limit: int = 120) -> list[Dict[str, Any]]:
    supabase = get_supabase_client()
    safe_limit = max(1, min(fetch_limit, 500))
    try:
        result = supabase.table(MOCK_PAYMENTS_COLLECTION).select("*").eq("psychologist_id", psychologist_id).limit(safe_limit).execute()
        items = result.data if result.data else []
    except Exception:
        items = []
    items.sort(key=_sort_key_created, reverse=True)
    return items


def _get_latest_chain_hash(psychologist_id: str, *, exclude_transaction_id: Optional[str] = None) -> Optional[str]:
    for item in _latest_transactions_for_psychologist(psychologist_id):
        current_id = str(item.get("id") or "").strip()
        if exclude_transaction_id and current_id == exclude_transaction_id:
            continue
        security = item.get("security") if isinstance(item.get("security"), dict) else {}
        chain_hash = str(security.get("chain_hash") or "").strip()
        if chain_hash:
            return chain_hash
    return None


def _build_signed_snapshot(payload: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": payload.get("id"),
        "psychologist_id": payload.get("psychologist_id"),
        "flow_type": payload.get("flow_type"),
        "status": payload.get("status"),
        "mode": payload.get("mode"),
        "is_test": bool(payload.get("is_test")),
        "amount": payload.get("amount"),
        "currency": payload.get("currency"),
        "platform_fee_percent": payload.get("platform_fee_percent"),
        "platform_fee_amount": payload.get("platform_fee_amount"),
        "net_amount": payload.get("net_amount"),
        "description": payload.get("description"),
        "payer": payload.get("payer"),
        "payee": payload.get("payee"),
        "metadata": payload.get("metadata") or {},
        "created_at": payload.get("created_at"),
        "processed_at": payload.get("processed_at"),
        "settlement_eta": payload.get("settlement_eta"),
    }


def _build_security_receipt(payload: Dict[str, Any], *, previous_chain_hash: Optional[str]) -> Dict[str, Any]:
    snapshot = _build_signed_snapshot(payload)
    snapshot_canonical = _canonical_json(snapshot)
    snapshot_hash = _sha256_hex(snapshot_canonical)
    previous_hash = (previous_chain_hash or "").strip() or "GENESIS"
    chain_material = f"{previous_hash}:{snapshot_hash}:{payload.get('id')}:{_serialize_value(payload.get('created_at'))}"
    chain_hash = _sha256_hex(chain_material)
    signature = _hmac_hex(chain_hash)
    confirmed_at = _now_utc()

    return {
        "receipt_version": 1,
        "hash_algorithm": MOCK_PAYMENT_HASH_ALGO,
        "signature_algorithm": MOCK_PAYMENT_SIGN_ALGO,
        "key_version": MOCK_PAYMENT_KEY_VERSION,
        "snapshot_hash": snapshot_hash,
        "chain_prev_hash": previous_hash,
        "chain_hash": chain_hash,
        "signature": signature,
        "confirmed_at": confirmed_at,
        "confirmation_status": "confirmed",
        "snapshot": snapshot,
    }


def _build_confidentiality_metadata(payload: Dict[str, Any], security_receipt: Dict[str, Any]) -> Dict[str, Any]:
    """
    We do not receive/store raw card or bank credentials in mock mode.
    Data remains protected by Firestore encryption-at-rest, and integrity is
    enforced by cryptographic hashes/signatures inside this receipt.
    """
    return {
        "encrypted_at_rest_provider": "gcp_firestore",
        "transport_encryption": "tls",
        "contains_financial_credentials": False,
        "contains_card_data": False,
        "integrity_anchor": security_receipt.get("chain_hash"),
    }


def create_mock_payment_transaction(
    *,
    psychologist_id: str,
    flow_type: str,
    amount: float,
    currency: Optional[str],
    payer: MockParty,
    payee: MockParty,
    description: str,
    fee_percent: float = 0.0,
    metadata: Optional[Dict[str, Any]] = None,
    reference_key: Optional[str] = None,
    force_status: Optional[str] = None,
) -> Dict[str, Any]:
    normalized_flow = (flow_type or "generic").strip().lower() or "generic"
    normalized_reference = reference_key or f"{psychologist_id}:{normalized_flow}:{description}:{amount}"
    transaction_id = _build_payment_id(normalized_flow, normalized_reference)
    now = _now_utc()

    gross_amount = _normalize_money(amount, 0.0)
    normalized_fee_percent = _normalize_percent(fee_percent, 0.0)
    fee_amount = round(gross_amount * (normalized_fee_percent / 100.0), 2)
    net_amount = round(max(gross_amount - fee_amount, 0.0), 2)
    status = (
        (force_status or "").strip().lower()
        or _status_from_seed(f"{transaction_id}:{now.date().isoformat()}")
    )
    if status not in {"succeeded", "failed", "processing"}:
        status = "succeeded"

    payload: Dict[str, Any] = {
        "id": transaction_id,
        "psychologist_id": psychologist_id,
        "flow_type": normalized_flow,
        "status": status,
        "mode": MOCK_PAYMENT_MODE,
        "is_test": True,
        "notice": MOCK_PAYMENT_NOTICE,
        "amount": gross_amount,
        "currency": _normalize_currency(currency),
        "platform_fee_percent": normalized_fee_percent,
        "platform_fee_amount": fee_amount,
        "net_amount": net_amount,
        "description": (description or "Pagamento em teste").strip() or "Pagamento em teste",
        "payer": {
            "entity_type": payer.entity_type,
            "entity_id": payer.entity_id,
            "display_name": payer.display_name,
        },
        "payee": {
            "entity_type": payee.entity_type,
            "entity_id": payee.entity_id,
            "display_name": payee.display_name,
        },
        "metadata": metadata or {},
        "created_at": now,
        "updated_at": now,
        "processed_at": now if status in {"succeeded", "failed"} else None,
        "settlement_eta": now + timedelta(days=1),
    }

    previous_chain_hash = _get_latest_chain_hash(psychologist_id, exclude_transaction_id=transaction_id)
    security_receipt = _build_security_receipt(payload, previous_chain_hash=previous_chain_hash)
    payload["security"] = security_receipt
    payload["confidentiality"] = _build_confidentiality_metadata(payload, security_receipt)

    supabase = get_supabase_client()
    try:
        supabase.table(MOCK_PAYMENTS_COLLECTION).upsert(payload, on_conflict="id").execute()
    except Exception:
        try:
            supabase.table(MOCK_PAYMENTS_COLLECTION).insert(payload).execute()
        except Exception:
            pass
    return payload


def verify_mock_payment_transaction(transaction: Dict[str, Any]) -> Dict[str, Any]:
    security = transaction.get("security") if isinstance(transaction.get("security"), dict) else {}
    if not security:
        return {
            "ok": False,
            "reason": "missing_security_receipt",
            "payload_hash_ok": False,
            "chain_hash_ok": False,
            "signature_ok": False,
        }

    expected_snapshot = _build_signed_snapshot(transaction)
    recomputed_snapshot_hash = _sha256_hex(_canonical_json(expected_snapshot))
    stored_snapshot_hash = str(security.get("snapshot_hash") or "").strip()
    payload_hash_ok = recomputed_snapshot_hash == stored_snapshot_hash and stored_snapshot_hash != ""

    previous_hash = str(security.get("chain_prev_hash") or "").strip() or "GENESIS"
    chain_material = (
        f"{previous_hash}:{recomputed_snapshot_hash}:{transaction.get('id')}:{_serialize_value(transaction.get('created_at'))}"
    )
    recomputed_chain_hash = _sha256_hex(chain_material)
    stored_chain_hash = str(security.get("chain_hash") or "").strip()
    chain_hash_ok = recomputed_chain_hash == stored_chain_hash and stored_chain_hash != ""

    recomputed_signature = _hmac_hex(recomputed_chain_hash)
    stored_signature = str(security.get("signature") or "").strip()
    signature_ok = recomputed_signature == stored_signature and stored_signature != ""

    return {
        "ok": payload_hash_ok and chain_hash_ok and signature_ok,
        "payload_hash_ok": payload_hash_ok,
        "chain_hash_ok": chain_hash_ok,
        "signature_ok": signature_ok,
        "snapshot_hash": stored_snapshot_hash,
        "chain_hash": stored_chain_hash,
        "signature": stored_signature,
    }


def get_mock_payment_transaction(transaction_id: str) -> Optional[Dict[str, Any]]:
    supabase = get_supabase_client()
    try:
        result = supabase.table(MOCK_PAYMENTS_COLLECTION).select("*").eq("id", transaction_id).single().execute()
        if result.data:
            return result.data
    except Exception:
        pass
    return None


def list_mock_payment_transactions(
    *,
    psychologist_id: str,
    limit: int = 40,
    flow_type: Optional[str] = None,
    patient_id: Optional[str] = None,
) -> list[Dict[str, Any]]:
    safe_limit = max(1, min(int(limit or 40), 200))
    supabase = get_supabase_client()
    try:
        eq = supabase.table(MOCK_PAYMENTS_COLLECTION).select("*").eq("psychologist_id", psychologist_id)
        if flow_type and flow_type.strip():
            eq = eq.eq("flow_type", flow_type.strip().lower())
        if patient_id and patient_id.strip():
            eq = eq.eq("patient_id", patient_id.strip())
        result = eq.limit(safe_limit * 3).execute()
        items = result.data if result.data else []
    except Exception:
        items = []
    items.sort(key=_sort_key_created, reverse=True)
    return items[:safe_limit]
