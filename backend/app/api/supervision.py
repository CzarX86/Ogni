import os
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from app.models.schemas import (
    Appointment,
    AppointmentStatus,
    Psychologist,
    SupervisionCaseBrief,
    SupervisionMessage,
    SupervisionMessageCreate,
    SupervisionProfile,
    SupervisionProfileUpsert,
    SupervisionRequest,
    SupervisionRequestCreate,
    SupervisionRequestStatus,
    SupervisionSession,
    SupervisionSessionStatus,
)
from app.services.auth import get_psychologist_id
from app.services.auth import is_owner
from app.services.calendar_links import build_google_calendar_link
from app.services.supabase import get_supabase_client
from app.services.supervision_privacy_guard import inspect_case_payload
from app.services.supervision_profile_prefill import generate_supervision_profile_prefill
from app.services.whatsapp_dispatcher import whatsapp_dispatcher

router = APIRouter(prefix="/supervision", tags=["supervision"])

SUPERVISION_PROFILES_COLLECTION = "supervision_profiles"
SUPERVISION_REQUESTS_COLLECTION = "supervision_requests"
SUPERVISION_SESSIONS_COLLECTION = "supervision_sessions"
SUPERVISION_EVENTS_COLLECTION = "supervision_events"
CLINIC_NOTIFICATIONS_COLLECTION = "clinic_notifications"


def _utc_now_naive() -> datetime:
    return datetime.utcnow()


def _to_naive_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value
    return value.astimezone(timezone.utc).replace(tzinfo=None)


def _to_iso(value: Any) -> Optional[str]:
    if isinstance(value, datetime):
        normalized = value if value.tzinfo else value.replace(tzinfo=timezone.utc)
        return normalized.isoformat()
    if isinstance(value, str):
        text = value.strip()
        return text if text else None
    return None


def _normalize_string_list(values: Any, *, max_items: int = 30, max_len: int = 200) -> List[str]:
    if values is None:
        return []
    items = values if isinstance(values, list) else [values]
    out: List[str] = []
    for item in items:
        if not isinstance(item, str):
            continue
        cleaned = item.strip()
        if cleaned and cleaned not in out:
            out.append(cleaned[:max_len])
        if len(out) >= max_items:
            break
    return out


def _profile_completion_score(payload: Dict[str, Any]) -> int:
    checks = [
        bool(str(payload.get("display_name") or "").strip()),
        len(payload.get("specialties") or []) > 0,
        len(payload.get("approaches") or []) > 0,
        len(payload.get("education") or []) > 0,
        len(payload.get("experiences") or []) > 0,
        bool(str(payload.get("bio_short") or "").strip()),
        bool(payload.get("visibility_consent")),
    ]
    return int(round((sum(1 for item in checks if item) / len(checks)) * 100))


def _get_psychologist_or_404(psychologist_id: str) -> Psychologist:
    supabase = get_supabase_client()
    result = supabase.table("psychologists").select("*").eq("id", psychologist_id).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Psicólogo não encontrado.")
    return Psychologist(**result.data[0])


def _get_profile_or_none(psychologist_id: str) -> Optional[Dict[str, Any]]:
    supabase = get_supabase_client()
    result = supabase.table(SUPERVISION_PROFILES_COLLECTION).select("*").eq("psychologist_id", psychologist_id).execute()
    if not result.data:
        return None
    return result.data[0]


def _get_request_or_404(request_id: str) -> Dict[str, Any]:
    supabase = get_supabase_client()
    result = supabase.table(SUPERVISION_REQUESTS_COLLECTION).select("*").eq("id", request_id).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Solicitação de supervisão não encontrada.")
    data = result.data[0]
    # PG column is psychologist_id; internal code reads requester_id
    if "requester_id" not in data and "psychologist_id" in data:
        data["requester_id"] = data["psychologist_id"]
    return data


def _get_session_or_404(session_id: str) -> Dict[str, Any]:
    supabase = get_supabase_client()
    result = supabase.table(SUPERVISION_SESSIONS_COLLECTION).select("*").eq("id", session_id).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Sessão de supervisão não encontrada.")
    return result.data[0]


def _assert_request_participant(request_data: Dict[str, Any], user_id: str) -> None:
    requester_id = str(request_data.get("requester_id") or "")
    supervisor_id = str(request_data.get("supervisor_id") or "")
    if user_id not in {requester_id, supervisor_id}:
        raise HTTPException(status_code=403, detail="Sem permissão para acessar esta solicitação.")


def _format_supervision_case_payload(case_brief: SupervisionCaseBrief) -> Dict[str, Any]:
    return case_brief.model_dump()


def _safe_session_duration_minutes(duration_minutes: Any) -> int:
    try:
        duration = int(duration_minutes)
    except Exception:
        return 50
    if duration < 30:
        return 30
    if duration > 120:
        return 120
    return duration


def _is_slot_unlocked(request_data: Dict[str, Any], start_time: datetime) -> bool:
    unlocked = request_data.get("unlocked_blocked_slots")
    if not isinstance(unlocked, list):
        return False

    target = _to_naive_utc(start_time)
    now = _utc_now_naive()

    for item in unlocked:
        if not isinstance(item, dict):
            continue
        slot_time_raw = item.get("slot_time")
        slot_time: Optional[datetime] = None
        if isinstance(slot_time_raw, datetime):
            slot_time = _to_naive_utc(slot_time_raw)
        elif isinstance(slot_time_raw, str):
            try:
                slot_time = _to_naive_utc(datetime.fromisoformat(slot_time_raw.replace("Z", "+00:00")))
            except Exception:
                slot_time = None
        if not slot_time or slot_time != target:
            continue

        expires_at_raw = item.get("expires_at")
        if isinstance(expires_at_raw, datetime):
            expires_at = _to_naive_utc(expires_at_raw)
            if expires_at < now:
                continue
        return True
    return False


def _slot_availability_status(supervisor: Psychologist, start_time: datetime) -> str:
    day_idx = start_time.weekday()
    hour = start_time.hour
    availability = getattr(supervisor.settings, "availability", {}) or {}
    day_map = availability.get(str(day_idx), {}) if isinstance(availability, dict) else {}
    raw = day_map.get(str(hour), "inactive") if isinstance(day_map, dict) else "inactive"
    return str(raw or "inactive").strip().lower()


def _check_slot_available_for_request(
    *,
    supervisor: Psychologist,
    request_data: Dict[str, Any],
    start_time: datetime,
) -> tuple[bool, str]:
    status = _slot_availability_status(supervisor, start_time)
    if status in {"free", "flexible"}:
        return True, status
    if status == "blocked" and _is_slot_unlocked(request_data, start_time):
        return True, "blocked_unlocked"
    if status == "blocked":
        return False, "blocked"
    return False, status or "inactive"


def _has_schedule_conflict(
    *,
    supervisor_id: str,
    start_time: datetime,
    end_time: datetime,
    ignore_session_id: Optional[str] = None,
) -> bool:
    supabase = get_supabase_client()
    result = supabase.table("appointments").select("*").eq("psychologist_id", supervisor_id).limit(400).execute()
    appointments = [Appointment(**item) for item in result.data] if result.data else []
    ignored_statuses = {AppointmentStatus.CANCELED, AppointmentStatus.NOSHOW}
    for appointment in appointments:
        status = str(appointment.status or "").strip().lower()
        if status in ignored_statuses:
            continue
        current_start = _to_naive_utc(appointment.start_time)
        current_end = _to_naive_utc(appointment.end_time)
        if start_time < current_end and end_time > current_start:
            return True

    session_result = supabase.table(SUPERVISION_SESSIONS_COLLECTION).select("*").eq("supervisor_id", supervisor_id).execute()
    for item in (session_result.data or []):
        if ignore_session_id and item.get("id") == ignore_session_id:
            continue
        if str(item.get("status") or "").lower() != SupervisionSessionStatus.SCHEDULED.value:
            continue
        s_start_raw = item.get("start_time")
        s_end_raw = item.get("end_time")
        if not isinstance(s_start_raw, datetime) or not isinstance(s_end_raw, datetime):
            continue
        s_start = _to_naive_utc(s_start_raw)
        s_end = _to_naive_utc(s_end_raw)
        if start_time < s_end and end_time > s_start:
            return True
    return False


def _build_notification_payload(
    *,
    tenant_id: str,
    title: str,
    message: str,
    ntype: str,
    metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    now = _utc_now_naive()
    return {
        "psychologist_id": tenant_id,
        "title": title,
        "body": message,
        "type": ntype,
        "data": metadata or {},
        "read": False,
        "created_at": now,
    }


def _create_notification(
    *,
    tenant_id: str,
    title: str,
    message: str,
    ntype: str,
    metadata: Optional[Dict[str, Any]] = None,
) -> None:
    payload = _build_notification_payload(
        tenant_id=tenant_id,
        title=title,
        message=message,
        ntype=ntype,
        metadata=metadata,
    )
    supabase = get_supabase_client()
    supabase.table(CLINIC_NOTIFICATIONS_COLLECTION).insert(payload).execute()


def _get_auth_whatsapp_instance_name() -> str:
    return str(os.getenv("AUTH_WHATSAPP_INSTANCE_NAME", "")).strip()


def _format_session_datetime_local(session: Dict[str, Any], timezone_name: Optional[str] = None) -> str:
    start = session.get("start_time")
    if not isinstance(start, datetime):
        return "Horário a confirmar"
    normalized = start if start.tzinfo else start.replace(tzinfo=timezone.utc)
    try:
        from zoneinfo import ZoneInfo

        tz = ZoneInfo((timezone_name or "America/Sao_Paulo").strip() or "America/Sao_Paulo")
        local = normalized.astimezone(tz)
    except Exception:
        local = normalized.astimezone(timezone.utc)

    return local.strftime("%d/%m/%Y %H:%M")


async def _dispatch_session_whatsapp(
    *,
    session: Dict[str, Any],
    request_data: Dict[str, Any],
    trigger: str,
) -> Dict[str, Any]:
    instance_name = _get_auth_whatsapp_instance_name()
    requester_id = str(session.get("requester_id") or request_data.get("requester_id") or "")
    supervisor_id = str(session.get("supervisor_id") or request_data.get("supervisor_id") or "")

    requester = _get_psychologist_or_404(requester_id)
    supervisor = _get_psychologist_or_404(supervisor_id)

    start_time = session.get("start_time")
    end_time = session.get("end_time")
    if not isinstance(start_time, datetime) or not isinstance(end_time, datetime):
        raise HTTPException(status_code=400, detail="Sessão sem horários válidos.")

    session_title = f"Supervisão Clínica - {supervisor.name or 'Supervisor(a)'}"
    calendar_details = (
        f"Solicitação: {request_data.get('id')}\n"
        f"Modalidade: {session.get('modality') or 'online'}\n"
        f"Link: {session.get('external_meeting_link') or 'a combinar'}"
    )
    calendar_link = build_google_calendar_link(
        title=session_title,
        start_time=start_time,
        end_time=end_time,
        details=calendar_details,
        location=(session.get("external_meeting_link") or "Sessão de supervisão").strip()[:280],
    )

    start_label_requester = _format_session_datetime_local(session, getattr(requester.settings, "timezone", None))
    start_label_supervisor = _format_session_datetime_local(session, getattr(supervisor.settings, "timezone", None))

    base_message = (
        f"Supervisão confirmada (#{request_data.get('id')}).\n"
        f"Data/Hora: {{slot_label}}\n"
        f"Link da sessão: {session.get('external_meeting_link') or 'a combinar'}\n"
        f"Adicionar ao calendário: {calendar_link}"
    )

    recipients = [
        {
            "id": requester.id,
            "phone": requester.phone,
            "slot_label": start_label_requester,
            "name": requester.name or "Psicólogo(a)",
            "role": "requester",
        },
        {
            "id": supervisor.id,
            "phone": supervisor.phone,
            "slot_label": start_label_supervisor,
            "name": supervisor.name or "Supervisor(a)",
            "role": "supervisor",
        },
    ]

    dispatches: List[Dict[str, Any]] = []
    for recipient in recipients:
        payload = {
            "tenant_id": recipient["id"],
            "request_id": request_data.get("id"),
            "session_id": session.get("id"),
            "trigger": trigger,
            "role": recipient["role"],
        }
        message_text = f"Olá, {recipient['name']}!\n\n" + base_message.replace("{slot_label}", recipient["slot_label"])

        if not instance_name or not recipient.get("phone"):
            _create_notification(
                tenant_id=recipient["id"],
                title="Sessão de supervisão confirmada",
                message=message_text,
                ntype="supervision_session_update",
                metadata={**payload, "whatsapp": {"status": "skipped"}},
            )
            dispatches.append({"recipient_id": recipient["id"], "status": "fallback_notification"})
            continue

        dispatch = await whatsapp_dispatcher.send_text_reliable(
            instance_name=instance_name,
            number=str(recipient["phone"]),
            text=message_text,
            idempotency_key=f"supervision:{session.get('id')}:{recipient['id']}:{trigger}",
            context_type="supervision_session",
            context_id=str(session.get("id") or ""),
            metadata=payload,
        )

        if not dispatch.get("ok") and dispatch.get("status") != "retry_scheduled":
            _create_notification(
                tenant_id=recipient["id"],
                title="Lembrete de supervisão",
                message=message_text,
                ntype="supervision_session_update",
                metadata={**payload, "whatsapp": {"status": "failed", "result": dispatch.get("result")}},
            )
            dispatches.append({"recipient_id": recipient["id"], "status": "fallback_notification", "dispatch": dispatch})
            continue

        dispatches.append(
            {
                "recipient_id": recipient["id"],
                "status": dispatch.get("status"),
                "dispatch_message_id": dispatch.get("message_id"),
            }
        )

    return {
        "ok": True,
        "session_id": session.get("id"),
        "request_id": request_data.get("id"),
        "trigger": trigger,
        "dispatches": dispatches,
        "calendar_link": calendar_link,
    }


def _serialize_supervision_request(data: Dict[str, Any]) -> Dict[str, Any]:
    serialized = {
        **data,
        "created_at": _to_iso(data.get("created_at")),
        "updated_at": _to_iso(data.get("updated_at")),
        "selected_slot": _to_iso(data.get("selected_slot")),
        "last_message_at": _to_iso(data.get("last_message_at")),
        "proposed_slots": [
            _to_iso(item) if isinstance(item, datetime) else str(item)
            for item in (data.get("proposed_slots") or [])
        ],
    }
    # PG column is psychologist_id; frontend/internal code may read requester_id
    if "requester_id" not in serialized and "psychologist_id" in serialized:
        serialized["requester_id"] = serialized["psychologist_id"]
    return serialized


@router.get("/profile/me")
async def get_my_supervision_profile(psychologist_id: str = Depends(get_psychologist_id)):
    supabase = get_supabase_client()
    result = supabase.table(SUPERVISION_PROFILES_COLLECTION).select("*").eq("psychologist_id", psychologist_id).execute()
    if result.data:
        return result.data[0]

    psychologist = _get_psychologist_or_404(psychologist_id)
    now = _utc_now_naive()
    return {
        "id": psychologist_id,
        "psychologist_id": psychologist_id,
        "display_name": psychologist.name or "",
        "crp": psychologist.crp,
        "specialties": psychologist.specialties or [],
        "approaches": [],
        "audiences": [],
        "languages": ["pt-BR"],
        "education": [],
        "experiences": [],
        "experience_years": None,
        "supervision_years": None,
        "modalities": ["online"],
        "timezone": getattr(psychologist.settings, "timezone", "America/Sao_Paulo") or "America/Sao_Paulo",
        "city": None,
        "bio_short": psychologist.bio or "",
        "response_sla_hours": 24,
        "visibility_consent": False,
        "visibility_consent_at": None,
        "is_active": False,
        "profile_completion_score": 0,
        "created_at": now,
        "updated_at": now,
        "exists": False,
    }


@router.post("/profile/me")
async def upsert_my_supervision_profile(
    payload: SupervisionProfileUpsert,
    psychologist_id: str = Depends(get_psychologist_id),
):
    psychologist = _get_psychologist_or_404(psychologist_id)
    now = _utc_now_naive()

    existing = _get_profile_or_none(psychologist_id) or {}
    visibility_consent_at = existing.get("visibility_consent_at")
    if payload.visibility_consent and not visibility_consent_at:
        visibility_consent_at = now

    if payload.is_active and not payload.visibility_consent:
        raise HTTPException(
            status_code=400,
            detail="Para ativar o perfil, confirme o consentimento de visibilidade.",
        )

    profile_doc = {
        "id": psychologist_id,
        "psychologist_id": psychologist_id,
        "display_name": payload.display_name.strip(),
        "crp": psychologist.crp,
        "specialties": _normalize_string_list(payload.specialties),
        "approaches": _normalize_string_list(payload.approaches),
        "audiences": _normalize_string_list(payload.audiences),
        "languages": _normalize_string_list(payload.languages, max_len=80),
        "education": _normalize_string_list(payload.education, max_items=40, max_len=280),
        "experiences": _normalize_string_list(payload.experiences, max_items=40, max_len=500),
        "experience_years": payload.experience_years,
        "supervision_years": payload.supervision_years,
        "modalities": _normalize_string_list(payload.modalities, max_items=10, max_len=50),
        "timezone": (payload.timezone or getattr(psychologist.settings, "timezone", "America/Sao_Paulo")).strip(),
        "city": (payload.city or "").strip() or None,
        "bio_short": payload.bio_short.strip(),
        "response_sla_hours": int(payload.response_sla_hours),
        "visibility_consent": bool(payload.visibility_consent),
        "visibility_consent_at": visibility_consent_at,
        "is_active": bool(payload.is_active),
        "profile_completion_score": 0,
        "metadata": {
            "source": "self_service",
            "setup_completed": bool(psychologist.setup_completed),
        },
        "created_at": existing.get("created_at") or now,
        "updated_at": now,
    }
    profile_doc["profile_completion_score"] = _profile_completion_score(profile_doc)

    # Validate through schema normalization before persisting.
    normalized = SupervisionProfile(**profile_doc).model_dump()
    supabase = get_supabase_client()
    supabase.table(SUPERVISION_PROFILES_COLLECTION).upsert(normalized).execute()

    _create_notification(
        tenant_id=psychologist_id,
        title="Perfil de supervisão atualizado",
        message="Seu perfil de supervisão foi salvo com sucesso.",
        ntype="supervision_profile_updated",
        metadata={"is_active": normalized.get("is_active")},
    )

    return normalized


@router.post("/profile/me/prefill")
async def prefill_my_supervision_profile(psychologist_id: str = Depends(get_psychologist_id)):
    psychologist = _get_psychologist_or_404(psychologist_id)
    prefill = await generate_supervision_profile_prefill(psychologist)
    return {
        "ok": True,
        "prefill": prefill,
    }


@router.get("/supervisors")
async def list_supervisors(
    search: str = Query(default="", max_length=160),
    specialty: Optional[str] = Query(default=None, max_length=100),
    approach: Optional[str] = Query(default=None, max_length=100),
    modality: Optional[str] = Query(default=None, max_length=40),
    timezone_name: Optional[str] = Query(default=None, max_length=80, alias="timezone"),
    min_experience: int = Query(default=0, ge=0, le=60),
    limit: int = Query(default=30, ge=1, le=100),
    cursor: Optional[str] = Query(default=None, max_length=120),
    psychologist_id: str = Depends(get_psychologist_id),
):
    _get_psychologist_or_404(psychologist_id)

    supabase = get_supabase_client()
    all_profiles = supabase.table(SUPERVISION_PROFILES_COLLECTION).select("*").eq("is_active", True).execute()
    docs = all_profiles.data or []
    rows: List[Dict[str, Any]] = []

    normalized_search = search.strip().lower()
    normalized_specialty = (specialty or "").strip().lower()
    normalized_approach = (approach or "").strip().lower()
    normalized_modality = (modality or "").strip().lower()
    normalized_timezone = (timezone_name or "").strip().lower()

    for item in docs:
        if not bool(item.get("visibility_consent")):
            continue
        if str(item.get("psychologist_id") or "") == psychologist_id:
            continue
        experience_years = item.get("experience_years")
        if isinstance(experience_years, int) and experience_years < min_experience:
            continue

        specialties = [str(value).lower() for value in (item.get("specialties") or [])]
        approaches = [str(value).lower() for value in (item.get("approaches") or [])]
        modalities = [str(value).lower() for value in (item.get("modalities") or [])]

        if normalized_specialty and all(normalized_specialty not in value for value in specialties):
            continue
        if normalized_approach and all(normalized_approach not in value for value in approaches):
            continue
        if normalized_modality and all(normalized_modality not in value for value in modalities):
            continue
        if normalized_timezone and normalized_timezone != str(item.get("timezone") or "").strip().lower():
            continue

        haystack = " ".join(
            [
                str(item.get("display_name") or ""),
                str(item.get("bio_short") or ""),
                " ".join(item.get("specialties") or []),
                " ".join(item.get("approaches") or []),
            ]
        ).lower()
        if normalized_search and normalized_search not in haystack:
            continue

        rows.append(item)

    rows.sort(
        key=lambda value: (
            _to_iso(value.get("updated_at")) or _to_iso(value.get("created_at")) or "",
            str(value.get("id") or ""),
        ),
        reverse=True,
    )

    if cursor:
        position = next((idx for idx, row in enumerate(rows) if str(row.get("id") or "") == cursor), None)
        if isinstance(position, int):
            rows = rows[position + 1 :]

    window = rows[:limit]
    next_cursor = window[-1].get("id") if len(rows) > limit and window else None

    return {
        "items": window,
        "limit": limit,
        "next_cursor": next_cursor,
    }


@router.post("/requests")
async def create_supervision_request(
    payload: SupervisionRequestCreate,
    psychologist_id: str = Depends(get_psychologist_id),
):
    _get_psychologist_or_404(psychologist_id)

    supervisor_id = payload.supervisor_id.strip()
    if supervisor_id == psychologist_id:
        raise HTTPException(status_code=400, detail="Você não pode solicitar supervisão para si mesmo.")

    supervisor_profile = _get_profile_or_none(supervisor_id)
    if not supervisor_profile:
        raise HTTPException(status_code=404, detail="Supervisor não encontrado.")
    if not bool(supervisor_profile.get("is_active")) or not bool(supervisor_profile.get("visibility_consent")):
        raise HTTPException(status_code=400, detail="Este supervisor não está disponível no catálogo.")

    case_payload = _format_supervision_case_payload(payload.case_brief_structured)
    pii_scan = inspect_case_payload(case_payload)
    if pii_scan.get("blocked"):
        raise HTTPException(
            status_code=400,
            detail="Encontramos dados sensíveis no texto. Remova identificadores pessoais antes de enviar.",
        )

    if not payload.consent_confirmed:
        raise HTTPException(status_code=400, detail="É necessário confirmar o termo de anonimização do caso.")

    now = _utc_now_naive()
    request_id = str(uuid.uuid4())
    proposed_slots = [_to_naive_utc(slot) for slot in payload.proposed_slots[:20]]

    request_doc = {
        "id": request_id,
        "requester_id": psychologist_id,
        "supervisor_id": supervisor_id,
        "status": SupervisionRequestStatus.PENDING.value,
        "requested_modality": payload.requested_modality.strip().lower()[:40],
        "urgency": payload.urgency.strip().lower()[:40],
        "tags": _normalize_string_list(payload.tags, max_len=120),
        "case_brief_structured": case_payload,
        "consent_confirmed": True,
        "pii_scan": pii_scan,
        "proposed_slots": proposed_slots,
        "unlocked_blocked_slots": [],
        "selected_slot": None,
        "session_id": None,
        "last_message_at": None,
        "created_at": now,
        "updated_at": now,
    }

    normalized_doc = SupervisionRequest(**request_doc).model_dump()
    # PG column is psychologist_id, not requester_id
    normalized_doc["psychologist_id"] = normalized_doc.pop("requester_id")
    supabase = get_supabase_client()
    supabase.table(SUPERVISION_REQUESTS_COLLECTION).insert(normalized_doc).execute()

    _create_notification(
        tenant_id=supervisor_id,
        title="Nova solicitação de supervisão",
        message="Você recebeu uma nova solicitação de supervisão.",
        ntype="supervision_request_received",
        metadata={"request_id": request_id, "urgency": normalized_doc.get("urgency")},
    )

    supabase.table(SUPERVISION_EVENTS_COLLECTION).insert(
        {
            "id": str(uuid.uuid4()),
            "event": "request_created",
            "event_type": "request_created",
            "request_id": request_id,
            "requester_id": psychologist_id,
            "supervisor_id": supervisor_id,
            "created_at": now,
        }
    ).execute()

    return _serialize_supervision_request(normalized_doc)


@router.get("/requests")
async def list_supervision_requests(
    role: str = Query(default="requester", pattern="^(requester|supervisor)$"),
    status: Optional[str] = Query(default=None, max_length=40),
    limit: int = Query(default=50, ge=1, le=200),
    psychologist_id: str = Depends(get_psychologist_id),
):
    _get_psychologist_or_404(psychologist_id)
    supabase = get_supabase_client()

    rows: List[Dict[str, Any]] = []
    wanted_status = (status or "").strip().lower()

    if role == "requester":
        result = supabase.table(SUPERVISION_REQUESTS_COLLECTION).select("*").eq("psychologist_id", psychologist_id).execute()
    else:
        result = supabase.table(SUPERVISION_REQUESTS_COLLECTION).select("*").eq("supervisor_id", psychologist_id).execute()

    for data in (result.data or []):
        current_status = str(data.get("status") or "").lower()
        if wanted_status and current_status != wanted_status:
            continue
        rows.append(_serialize_supervision_request(data))

    rows.sort(key=lambda item: item.get("updated_at") or item.get("created_at") or "", reverse=True)
    return rows[:limit]


@router.get("/requests/{request_id}")
async def get_supervision_request(
    request_id: str,
    psychologist_id: str = Depends(get_psychologist_id),
):
    data = _get_request_or_404(request_id)
    _assert_request_participant(data, psychologist_id)
    return _serialize_supervision_request(data)


@router.post("/requests/{request_id}/messages")
async def send_supervision_message(
    request_id: str,
    payload: SupervisionMessageCreate,
    psychologist_id: str = Depends(get_psychologist_id),
):
    request_data = _get_request_or_404(request_id)
    _assert_request_participant(request_data, psychologist_id)

    now = _utc_now_naive()
    message_id = str(uuid.uuid4())
    author_role = "requester" if psychologist_id == str(request_data.get("requester_id")) else "supervisor"

    message_doc = SupervisionMessage(
        id=message_id,
        request_id=request_id,
        author_id=psychologist_id,
        author_role=author_role,
        message=payload.message.strip(),
        created_at=now,
    ).model_dump()

    supabase = get_supabase_client()
    supabase.table("supervision_messages").insert(message_doc).execute()

    supabase.table(SUPERVISION_REQUESTS_COLLECTION).update(
        {
            "updated_at": now,
            "last_message_at": now,
        }
    ).eq("id", request_id).execute()

    counterpart_id = (
        str(request_data.get("supervisor_id"))
        if psychologist_id == str(request_data.get("requester_id"))
        else str(request_data.get("requester_id"))
    )
    _create_notification(
        tenant_id=counterpart_id,
        title="Nova mensagem de supervisão",
        message="Você recebeu uma nova mensagem no chat da supervisão.",
        ntype="supervision_message_received",
        metadata={"request_id": request_id},
    )

    return message_doc


@router.get("/requests/{request_id}/messages")
async def list_supervision_messages(
    request_id: str,
    limit: int = Query(default=200, ge=1, le=500),
    psychologist_id: str = Depends(get_psychologist_id),
):
    request_data = _get_request_or_404(request_id)
    _assert_request_participant(request_data, psychologist_id)

    supabase = get_supabase_client()
    result = supabase.table("supervision_messages").select("*").eq("request_id", request_id).limit(limit).order("created_at").execute()

    rows: List[Dict[str, Any]] = []
    for item in (result.data or []):
        item["created_at"] = _to_iso(item.get("created_at"))
        rows.append(item)

    return rows


@router.post("/requests/{request_id}/propose-slot")
async def propose_supervision_slot(
    request_id: str,
    payload: Dict[str, Any],
    psychologist_id: str = Depends(get_psychologist_id),
):
    request_data = _get_request_or_404(request_id)
    _assert_request_participant(request_data, psychologist_id)

    raw = payload.get("slot_time")
    if not raw:
        raise HTTPException(status_code=400, detail="slot_time é obrigatório.")

    try:
        slot_time = _to_naive_utc(datetime.fromisoformat(str(raw).replace("Z", "+00:00")))
    except Exception:
        raise HTTPException(status_code=400, detail="slot_time inválido.")

    proposed_slots = request_data.get("proposed_slots") if isinstance(request_data.get("proposed_slots"), list) else []
    normalized_slots: List[datetime] = []
    for item in proposed_slots:
        if isinstance(item, datetime):
            normalized_slots.append(_to_naive_utc(item))

    if slot_time not in normalized_slots:
        normalized_slots.append(slot_time)

    now = _utc_now_naive()
    supabase = get_supabase_client()
    supabase.table(SUPERVISION_REQUESTS_COLLECTION).update(
        {
            "proposed_slots": [s.isoformat() for s in sorted(normalized_slots)],
            "updated_at": now,
        }
    ).eq("id", request_id).execute()

    counterpart_id = (
        str(request_data.get("supervisor_id"))
        if psychologist_id == str(request_data.get("requester_id"))
        else str(request_data.get("requester_id"))
    )
    _create_notification(
        tenant_id=counterpart_id,
        title="Novo horário proposto",
        message="Um novo horário de supervisão foi proposto.",
        ntype="supervision_slot_proposed",
        metadata={"request_id": request_id, "slot_time": slot_time.isoformat()},
    )

    return {"ok": True, "request_id": request_id, "proposed_slots": [item.isoformat() for item in sorted(normalized_slots)]}


@router.post("/requests/{request_id}/unlock-blocked-slot")
async def unlock_blocked_slot(
    request_id: str,
    payload: Dict[str, Any],
    psychologist_id: str = Depends(get_psychologist_id),
):
    request_data = _get_request_or_404(request_id)
    _assert_request_participant(request_data, psychologist_id)

    if psychologist_id != str(request_data.get("supervisor_id")):
        raise HTTPException(status_code=403, detail="Apenas o supervisor pode liberar horário bloqueado.")

    raw_slot = payload.get("slot_time")
    if not raw_slot:
        raise HTTPException(status_code=400, detail="slot_time é obrigatório.")

    try:
        slot_time = _to_naive_utc(datetime.fromisoformat(str(raw_slot).replace("Z", "+00:00")))
    except Exception:
        raise HTTPException(status_code=400, detail="slot_time inválido.")

    expires_hours = payload.get("expires_hours", 48)
    try:
        expires_hours = int(expires_hours)
    except Exception:
        expires_hours = 48
    if expires_hours < 1:
        expires_hours = 1
    if expires_hours > 240:
        expires_hours = 240

    unlock_item = {
        "id": str(uuid.uuid4()),
        "slot_time": slot_time,
        "reason": str(payload.get("reason") or "").strip()[:300] or None,
        "created_at": _utc_now_naive(),
        "expires_at": _utc_now_naive() + timedelta(hours=expires_hours),
        "supervisor_id": psychologist_id,
    }

    unlocks = request_data.get("unlocked_blocked_slots") if isinstance(request_data.get("unlocked_blocked_slots"), list) else []
    unlocks = [item for item in unlocks if isinstance(item, dict)]
    unlocks.append(unlock_item)

    now = _utc_now_naive()
    supabase = get_supabase_client()
    supabase.table(SUPERVISION_REQUESTS_COLLECTION).update(
        {
            "unlocked_blocked_slots": unlocks,
            "updated_at": now,
        }
    ).eq("id", request_id).execute()

    _create_notification(
        tenant_id=str(request_data.get("requester_id")),
        title="Horário bloqueado liberado",
        message="O supervisor liberou um horário bloqueado para negociação.",
        ntype="supervision_slot_unlocked",
        metadata={"request_id": request_id, "slot_time": slot_time.isoformat()},
    )

    return {"ok": True, "unlock": {**unlock_item, "slot_time": slot_time.isoformat(), "expires_at": unlock_item["expires_at"].isoformat()}}


@router.post("/requests/{request_id}/confirm-slot")
async def confirm_supervision_slot(
    request_id: str,
    payload: Dict[str, Any],
    psychologist_id: str = Depends(get_psychologist_id),
):
    request_data = _get_request_or_404(request_id)
    _assert_request_participant(request_data, psychologist_id)

    raw_slot = payload.get("slot_time")
    if not raw_slot:
        raise HTTPException(status_code=400, detail="slot_time é obrigatório.")

    try:
        slot_time = _to_naive_utc(datetime.fromisoformat(str(raw_slot).replace("Z", "+00:00")))
    except Exception:
        raise HTTPException(status_code=400, detail="slot_time inválido.")

    duration_minutes = _safe_session_duration_minutes(payload.get("duration_minutes", 50))
    end_time = slot_time + timedelta(minutes=duration_minutes)

    supervisor_id = str(request_data.get("supervisor_id") or "")
    supervisor = _get_psychologist_or_404(supervisor_id)

    available, slot_status = _check_slot_available_for_request(
        supervisor=supervisor,
        request_data=request_data,
        start_time=slot_time,
    )
    if not available:
        readable = {
            "blocked": "bloqueado",
            "inactive": "inativo",
            "free": "livre",
            "flexible": "flexível",
        }
        raise HTTPException(
            status_code=400,
            detail=f"Horário indisponível para supervisão. Status atual: {readable.get(slot_status, slot_status)}.",
        )

    if _has_schedule_conflict(supervisor_id=supervisor_id, start_time=slot_time, end_time=end_time):
        raise HTTPException(status_code=400, detail="Conflito de agenda para o supervisor neste horário.")

    modality = str(payload.get("modality") or request_data.get("requested_modality") or "online").strip().lower()[:40]
    external_meeting_link = str(payload.get("external_meeting_link") or "").strip() or None

    now = _utc_now_naive()
    existing_session_id = request_data.get("session_id")
    session_id = str(existing_session_id or uuid.uuid4())

    reminders = {
        "d1": {
            "due_at": slot_time - timedelta(hours=24),
            "status": "pending",
            "sent_at": None,
        },
        "h1": {
            "due_at": slot_time - timedelta(hours=1),
            "status": "pending",
            "sent_at": None,
        },
    }

    session_doc = SupervisionSession(
        id=session_id,
        request_id=request_id,
        requester_id=str(request_data.get("requester_id") or ""),
        supervisor_id=supervisor_id,
        start_time=slot_time,
        end_time=end_time,
        modality=modality,
        external_meeting_link=external_meeting_link,
        status=SupervisionSessionStatus.SCHEDULED,
        reminders=reminders,
        created_at=now,
        updated_at=now,
    ).model_dump()
    # PG requires psychologist_id (NOT NULL) for tenant isolation
    session_doc["psychologist_id"] = session_doc.get("requester_id", "")

    supabase = get_supabase_client()
    supabase.table(SUPERVISION_SESSIONS_COLLECTION).upsert(session_doc).execute()
    supabase.table(SUPERVISION_REQUESTS_COLLECTION).update(
        {
            "status": SupervisionRequestStatus.SCHEDULED.value,
            "selected_slot": slot_time.isoformat(),
            "session_id": session_id,
            "updated_at": now,
        }
    ).eq("id", request_id).execute()

    refreshed_request = _get_request_or_404(request_id)
    dispatch = await _dispatch_session_whatsapp(
        session=session_doc,
        request_data=refreshed_request,
        trigger="immediate",
    )

    _create_notification(
        tenant_id=str(refreshed_request.get("requester_id")),
        title="Sessão de supervisão confirmada",
        message="Sua sessão de supervisão foi agendada.",
        ntype="supervision_session_scheduled",
        metadata={"request_id": request_id, "session_id": session_id},
    )
    _create_notification(
        tenant_id=str(refreshed_request.get("supervisor_id")),
        title="Sessão de supervisão confirmada",
        message="Sua sessão de supervisão foi agendada.",
        ntype="supervision_session_scheduled",
        metadata={"request_id": request_id, "session_id": session_id},
    )

    return {
        "session": {
            **session_doc,
            "start_time": _to_iso(session_doc.get("start_time")),
            "end_time": _to_iso(session_doc.get("end_time")),
        },
        "dispatch": dispatch,
    }


@router.patch("/requests/{request_id}/status")
async def update_supervision_request_status(
    request_id: str,
    payload: Dict[str, Any],
    psychologist_id: str = Depends(get_psychologist_id),
):
    request_data = _get_request_or_404(request_id)
    _assert_request_participant(request_data, psychologist_id)

    next_status = str(payload.get("status") or "").strip().lower()
    allowed = {item.value for item in SupervisionRequestStatus}
    if next_status not in allowed:
        raise HTTPException(status_code=400, detail="Status inválido para solicitação.")

    now = _utc_now_naive()
    supabase = get_supabase_client()
    supabase.table(SUPERVISION_REQUESTS_COLLECTION).update(
        {
            "status": next_status,
            "updated_at": now,
        }
    ).eq("id", request_id).execute()

    session_id = request_data.get("session_id")
    if session_id and next_status in {
        SupervisionRequestStatus.CANCELED.value,
        SupervisionRequestStatus.COMPLETED.value,
    }:
        session_status = (
            SupervisionSessionStatus.CANCELED.value
            if next_status == SupervisionRequestStatus.CANCELED.value
            else SupervisionSessionStatus.COMPLETED.value
        )
        supabase.table(SUPERVISION_SESSIONS_COLLECTION).update(
            {
                "status": session_status,
                "updated_at": now,
            }
        ).eq("id", str(session_id)).execute()

    counterpart_id = (
        str(request_data.get("supervisor_id"))
        if psychologist_id == str(request_data.get("requester_id"))
        else str(request_data.get("requester_id"))
    )
    _create_notification(
        tenant_id=counterpart_id,
        title="Atualização na solicitação de supervisão",
        message=f"A solicitação #{request_id} foi atualizada para '{next_status}'.",
        ntype="supervision_request_status",
        metadata={"request_id": request_id, "status": next_status},
    )

    updated = _get_request_or_404(request_id)
    return _serialize_supervision_request(updated)


@router.post("/sessions/{session_id}/whatsapp-notify")
async def send_supervision_whatsapp_notification(
    session_id: str,
    payload: Dict[str, Any],
    psychologist_id: str = Depends(get_psychologist_id),
):
    session_data = _get_session_or_404(session_id)
    if psychologist_id not in {
        str(session_data.get("requester_id") or ""),
        str(session_data.get("supervisor_id") or ""),
    }:
        raise HTTPException(status_code=403, detail="Sem permissão para notificar esta sessão.")

    request_id = str(session_data.get("request_id") or "")
    request_data = _get_request_or_404(request_id)

    trigger = str(payload.get("trigger") or "manual").strip().lower()[:30]
    dispatch = await _dispatch_session_whatsapp(
        session=session_data,
        request_data=request_data,
        trigger=trigger,
    )
    return dispatch


async def process_due_supervision_reminders(limit: int = 120) -> Dict[str, Any]:
    now = _utc_now_naive()
    supabase = get_supabase_client()
    result = supabase.table(SUPERVISION_SESSIONS_COLLECTION).select("*").eq("status", SupervisionSessionStatus.SCHEDULED.value).limit(max(1, limit)).execute()
    docs = result.data or []

    processed = 0
    notified = 0
    skipped = 0

    for session in docs:
        reminders = session.get("reminders") if isinstance(session.get("reminders"), dict) else {}
        changed = False

        request_id = str(session.get("request_id") or "")
        if not request_id:
            continue
        try:
            request_data = _get_request_or_404(request_id)
        except HTTPException:
            continue

        for key in ("d1", "h1"):
            reminder = reminders.get(key) if isinstance(reminders.get(key), dict) else {}
            status = str(reminder.get("status") or "")
            due_at_raw = reminder.get("due_at")
            if status != "pending" or not isinstance(due_at_raw, datetime):
                skipped += 1
                continue
            due_at = _to_naive_utc(due_at_raw)
            if due_at > now:
                skipped += 1
                continue

            dispatch = await _dispatch_session_whatsapp(
                session=session,
                request_data=request_data,
                trigger=key,
            )
            reminder["status"] = "sent"
            reminder["sent_at"] = _utc_now_naive()
            reminder["dispatch"] = dispatch
            reminders[key] = reminder
            changed = True
            notified += 1

        if changed:
            processed += 1
            supabase.table(SUPERVISION_SESSIONS_COLLECTION).update(
                {
                    "reminders": reminders,
                    "updated_at": _utc_now_naive(),
                }
            ).eq("id", str(session.get("id") or "")).execute()

    return {
        "processed_sessions": processed,
        "notifications_sent": notified,
        "skipped": skipped,
        "checked_at": now.isoformat(),
    }


@router.post("/reminders/process-due")
async def process_due_supervision_reminders_now(
    limit: int = Query(default=120, ge=1, le=1000),
    owner: bool = Depends(is_owner),
):
    if not owner:
        raise HTTPException(status_code=403, detail="Apenas owner pode processar lembretes sob demanda.")
    return await process_due_supervision_reminders(limit=limit)
