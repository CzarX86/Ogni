from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException
from firebase_admin import auth as firebase_auth

from app.models.schemas import Appointment, Patient, Psychologist
from app.services.auth import get_current_user, get_roles_for_user
from app.services.firebase import firebase_service

router = APIRouter(prefix="/patient", tags=["patient"])


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _require_patient(user: Dict[str, Any]) -> Dict[str, Any]:
    roles = get_roles_for_user(user, owner=False)
    if "patient" not in roles:
        raise HTTPException(status_code=403, detail="Acesso restrito ao app do paciente.")
    return user


def _patient_context(user: Dict[str, Any]) -> Dict[str, str]:
    _require_patient(user)
    patient_id = str(user.get("patient_id") or "").strip()
    psychologist_id = str(user.get("psychologist_id") or "").strip()
    if not patient_id or not psychologist_id:
        raise HTTPException(status_code=403, detail="Conta de paciente não vinculada.")
    return {"patient_id": patient_id, "psychologist_id": psychologist_id, "uid": str(user.get("uid") or "")}


@router.get("/me")
async def get_patient_me(user: Dict[str, Any] = Depends(get_current_user)):
    ctx = _patient_context(user)
    patient = firebase_service.get("patients", ctx["patient_id"], Patient)
    if not patient or patient.psychologist_id != ctx["psychologist_id"]:
        raise HTTPException(status_code=404, detail="Paciente não encontrado.")

    # Per-user onboarding state
    onboarding = (
        firebase_service.db.collection("patient_users").document(ctx["uid"]).get().to_dict()
        if ctx["uid"]
        else {}
    ) or {}
    onboarding_status = onboarding.get("onboarding_status") or "pending"
    return {
        "patient": patient.model_dump(),
        "onboarding_status": onboarding_status,
        "onboarding_completed_at": onboarding.get("onboarding_completed_at"),
        "onboarding_deferred_at": onboarding.get("onboarding_deferred_at"),
    }


@router.get("/appointments")
async def list_patient_appointments(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    user: Dict[str, Any] = Depends(get_current_user),
):
    ctx = _patient_context(user)
    filters = [
        ("patient_id", "==", ctx["patient_id"]),
        ("psychologist_id", "==", ctx["psychologist_id"]),
    ]
    appointments = firebase_service.list("appointments", Appointment, filters=filters)

    def _date_only(value: Optional[str]) -> Optional[datetime]:
        if not value:
            return None
        try:
            return datetime.fromisoformat(value).replace(tzinfo=timezone.utc)
        except Exception:
            return None

    start_dt = _date_only(start_date)
    end_dt = _date_only(end_date)
    if end_dt:
        end_dt = end_dt + timedelta(days=1)

    out = []
    for appt in appointments:
        start_time = appt.start_time if appt.start_time.tzinfo else appt.start_time.replace(tzinfo=timezone.utc)
        if start_dt and start_time < start_dt:
            continue
        if end_dt and start_time >= end_dt:
            continue
        out.append(appt.model_dump())

    out.sort(key=lambda item: item.get("start_time") or "", reverse=False)
    return out


@router.get("/contracts")
async def get_patient_contracts(user: Dict[str, Any] = Depends(get_current_user)):
    ctx = _patient_context(user)
    psychologist = firebase_service.get("psychologists", ctx["psychologist_id"], Psychologist)
    if not psychologist:
        raise HTTPException(status_code=404, detail="Profissional não encontrado.")
    base_contract = []
    try:
        base_contract = list(getattr(psychologist.settings, "base_contract", []) or [])
    except Exception:
        base_contract = []
    return {"base_contract": base_contract}


@router.post("/onboarding/complete")
async def complete_patient_onboarding(user: Dict[str, Any] = Depends(get_current_user)):
    ctx = _patient_context(user)
    now = _utc_now()
    firebase_service.db.collection("patient_users").document(ctx["uid"]).set(
        {
            "uid": ctx["uid"],
            "patient_id": ctx["patient_id"],
            "psychologist_id": ctx["psychologist_id"],
            "onboarding_status": "completed",
            "onboarding_completed_at": now,
            "updated_at": now,
        },
        merge=True,
    )
    return {"ok": True, "onboarding_status": "completed"}


@router.post("/onboarding/defer")
async def defer_patient_onboarding(user: Dict[str, Any] = Depends(get_current_user)):
    ctx = _patient_context(user)
    now = _utc_now()
    firebase_service.db.collection("patient_users").document(ctx["uid"]).set(
        {
            "uid": ctx["uid"],
            "patient_id": ctx["patient_id"],
            "psychologist_id": ctx["psychologist_id"],
            "onboarding_status": "deferred",
            "onboarding_deferred_at": now,
            "updated_at": now,
        },
        merge=True,
    )
    return {"ok": True, "onboarding_status": "deferred"}


@router.post("/auth/link")
async def link_patient_account(payload: Dict[str, Any], user: Dict[str, Any] = Depends(get_current_user)):
    link_ticket = str(payload.get("link_ticket") or "").strip()
    if not link_ticket:
        raise HTTPException(status_code=400, detail="Link inválido.")

    ticket_ref = firebase_service.db.collection("patient_link_tickets").document(link_ticket)
    ticket_snap = ticket_ref.get()
    if not ticket_snap.exists:
        raise HTTPException(status_code=404, detail="Link inválido ou expirado.")
    ticket = ticket_snap.to_dict() or {}
    if ticket.get("used") is True:
        raise HTTPException(status_code=400, detail="Este link já foi utilizado.")

    expires_at = ticket.get("expires_at")
    if isinstance(expires_at, datetime):
        expiry = expires_at if expires_at.tzinfo else expires_at.replace(tzinfo=timezone.utc)
        if expiry < _utc_now():
            raise HTTPException(status_code=400, detail="Este link expirou.")

    verified_phone = str(ticket.get("verified_phone") or "").strip()
    verified_email = str(ticket.get("verified_email") or "").strip().lower()

    token_phone = str(user.get("phone_number") or "").strip()
    token_email = str(user.get("email") or "").strip().lower()
    match_phone = bool(verified_phone and token_phone and verified_phone == token_phone)
    match_email = bool(verified_email and token_email and verified_email == token_email)
    if not (match_phone or match_email):
        raise HTTPException(status_code=403, detail="Conta autenticada não confere com o cadastro confirmado.")

    uid = str(user.get("uid") or "").strip()
    if not uid:
        raise HTTPException(status_code=401, detail="Usuário inválido.")

    patient_id = str(ticket.get("patient_id") or "").strip()
    psychologist_id = str(ticket.get("psychologist_id") or "").strip()
    if not patient_id or not psychologist_id:
        raise HTTPException(status_code=400, detail="Link inválido.")

    onboarding_status = payload.get("onboarding_status")
    if onboarding_status not in {"pending", "completed", "deferred"}:
        onboarding_status = "pending"
    onboarding_completed_at = payload.get("onboarding_completed_at")
    onboarding_deferred_at = payload.get("onboarding_deferred_at")

    now = _utc_now()
    firebase_service.db.collection("patient_users").document(uid).set(
        {
            "uid": uid,
            "patient_id": patient_id,
            "psychologist_id": psychologist_id,
            "onboarding_status": onboarding_status,
            "onboarding_completed_at": datetime.fromtimestamp(onboarding_completed_at / 1000, tz=timezone.utc)
            if isinstance(onboarding_completed_at, (int, float))
            else None,
            "onboarding_deferred_at": datetime.fromtimestamp(onboarding_deferred_at / 1000, tz=timezone.utc)
            if isinstance(onboarding_deferred_at, (int, float))
            else None,
            "updated_at": now,
            "created_at": now,
            "last_login_at": now,
        },
        merge=True,
    )

    # Set custom claims to scope the frontend & API.
    try:
        existing_user = firebase_auth.get_user(uid)
        existing_claims = existing_user.custom_claims or {}
        existing_roles = existing_claims.get("roles")
        if isinstance(existing_roles, list):
            roles = [str(r).strip() for r in existing_roles if isinstance(r, str) and str(r).strip()]
        elif isinstance(existing_roles, str):
            roles = [existing_roles.strip()] if existing_roles.strip() else []
        else:
            roles = []
        if "patient" not in roles:
            roles.append("patient")
        firebase_auth.set_custom_user_claims(
            uid,
            {
                **existing_claims,
                "roles": roles,
                "patient_id": patient_id,
                "psychologist_id": psychologist_id,
            },
        )
    except Exception:
        # Best-effort: token refresh may lag on some environments.
        raise HTTPException(status_code=503, detail="Não foi possível concluir o vínculo agora. Tente novamente.")

    ticket_ref.set({"used": True, "used_at": now, "updated_at": now}, merge=True)
    return {"ok": True}
