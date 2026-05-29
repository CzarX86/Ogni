from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException

from app.services.auth import get_current_user, get_roles_for_user
from app.services.supabase import get_supabase_client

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
    supabase = get_supabase_client()
    patient_result = supabase.table("patients").select("*").eq("id", ctx["patient_id"]).execute()
    if not patient_result.data or patient_result.data[0].get("psychologist_id") != ctx["psychologist_id"]:
        raise HTTPException(status_code=404, detail="Paciente não encontrado.")

    # Per-user onboarding state
    onboarding = {}
    if ctx["uid"]:
        pu_result = supabase.table("patient_users").select("*").eq("uid", ctx["uid"]).execute()
        if pu_result.data:
            onboarding = pu_result.data[0]
    onboarding_status = onboarding.get("onboarding_status") or "pending"
    return {
        "patient": patient_result.data[0],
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
    supabase = get_supabase_client()
    query = supabase.table("appointments").select("*").eq("patient_id", ctx["patient_id"]).eq("psychologist_id", ctx["psychologist_id"])
    result = query.execute()
    appointments = result.data or []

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
        start_time_str = appt.get("start_time")
        if not start_time_str:
            continue
        try:
            start_time = datetime.fromisoformat(start_time_str.replace("Z", "+00:00"))
        except Exception:
            continue
        if start_dt and start_time < start_dt:
            continue
        if end_dt and start_time >= end_dt:
            continue
        out.append(appt)

    out.sort(key=lambda item: item.get("start_time") or "", reverse=False)
    return out


@router.get("/contracts")
async def get_patient_contracts(user: Dict[str, Any] = Depends(get_current_user)):
    ctx = _patient_context(user)
    supabase = get_supabase_client()
    psy_result = supabase.table("psychologists").select("settings").eq("id", ctx["psychologist_id"]).execute()
    if not psy_result.data:
        raise HTTPException(status_code=404, detail="Profissional não encontrado.")
    settings = psy_result.data[0].get("settings") or {}
    base_contract = settings.get("base_contract", [])
    if not isinstance(base_contract, list):
        base_contract = []
    return {"base_contract": base_contract}


@router.post("/onboarding/complete")
async def complete_patient_onboarding(user: Dict[str, Any] = Depends(get_current_user)):
    ctx = _patient_context(user)
    now = _utc_now()
    supabase = get_supabase_client()
    supabase.table("patient_users").upsert({
        "uid": ctx["uid"],
        "patient_id": ctx["patient_id"],
        "psychologist_id": ctx["psychologist_id"],
        "onboarding_status": "completed",
        "onboarding_completed_at": now.isoformat(),
        "updated_at": now.isoformat(),
    }, on_conflict="id").execute()
    return {"ok": True, "onboarding_status": "completed"}


@router.post("/onboarding/defer")
async def defer_patient_onboarding(user: Dict[str, Any] = Depends(get_current_user)):
    ctx = _patient_context(user)
    now = _utc_now()
    supabase = get_supabase_client()
    supabase.table("patient_users").upsert({
        "uid": ctx["uid"],
        "patient_id": ctx["patient_id"],
        "psychologist_id": ctx["psychologist_id"],
        "onboarding_status": "deferred",
        "onboarding_deferred_at": now.isoformat(),
        "updated_at": now.isoformat(),
    }, on_conflict="id").execute()
    return {"ok": True, "onboarding_status": "deferred"}


@router.post("/auth/link")
async def link_patient_account(payload: Dict[str, Any], user: Dict[str, Any] = Depends(get_current_user)):
    link_ticket = str(payload.get("link_ticket") or "").strip()
    if not link_ticket:
        raise HTTPException(status_code=400, detail="Link inválido.")

    supabase = get_supabase_client()
    ticket_result = supabase.table("invitations").select("*").eq("token", link_ticket).execute()
    if not ticket_result.data:
        raise HTTPException(status_code=404, detail="Link inválido ou expirado.")
    ticket = ticket_result.data[0]
    if ticket.get("used") is True:
        raise HTTPException(status_code=400, detail="Este link já foi utilizado.")

    expires_at = ticket.get("expires_at")
    if isinstance(expires_at, str):
        try:
            expiry = datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
            if expiry < _utc_now():
                raise HTTPException(status_code=400, detail="Este link expirou.")
        except Exception:
            pass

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
    supabase.table("patient_users").upsert({
        "uid": uid,
        "patient_id": patient_id,
        "psychologist_id": psychologist_id,
        "onboarding_status": onboarding_status,
        "onboarding_completed_at": datetime.fromtimestamp(onboarding_completed_at / 1000, tz=timezone.utc).isoformat()
        if isinstance(onboarding_completed_at, (int, float))
        else None,
        "onboarding_deferred_at": datetime.fromtimestamp(onboarding_deferred_at / 1000, tz=timezone.utc).isoformat()
        if isinstance(onboarding_deferred_at, (int, float))
        else None,
        "last_login_at": now.isoformat(),
    }, on_conflict="id").execute()

    # Set app metadata via Supabase Auth admin API
    try:
        existing_roles = user.get("roles") or user.get("role") or []
        if isinstance(existing_roles, str):
            existing_roles = [existing_roles]
        if "patient" not in existing_roles:
            existing_roles = list(existing_roles) + ["patient"]
        supabase.auth.admin.update_user_by_id(uid, {
            "app_metadata": {
                "roles": existing_roles,
                "patient_id": patient_id,
                "psychologist_id": psychologist_id,
            }
        })
    except Exception:
        raise HTTPException(status_code=503, detail="Não foi possível concluir o vínculo agora. Tente novamente.")

    supabase.table("invitations").update({
        "used": True,
        "used_at": now.isoformat(),
        "status": "accepted",
    }).eq("token", link_ticket).execute()
    return {"ok": True}
