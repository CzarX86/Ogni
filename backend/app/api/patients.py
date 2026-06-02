import logging
from fastapi import APIRouter, HTTPException, Depends, Query
from app.services.supabase import get_supabase_client

logger = logging.getLogger("psicosecretary")
from app.services.auth import get_psychologist_id
from app.services.clinical_ai import get_clinical_ai_service
from app.services.evolution_ai import get_evolution_ai_service
from app.services.model_router import resolve_model_for_task
from app.services.avatar_resolver import build_patient_avatar_fields
from app.services.ai_execution import AIExecutionDeadlineError, AIExecutionAttemptsExhaustedError
from app.services.embedding_service import generate_embedding, flatten_note_body
from typing import List, Dict, Optional, Any
from datetime import datetime, timezone
import hashlib
import difflib
import json

router = APIRouter(prefix="/patients", tags=["patients"])

from app.models.schemas import (
    Patient,
    PatientCreate,
    PatientUpdate,
    EvolutionNote,
    EvolutionNoteCreate,
    ClinicalNote,
    ClinicalNoteCreate,
    ClinicalNoteUpdate,
    PatientFollowUp,
    PatientFollowUpCreate,
    PatientFollowUpUpdate,
)

# NOTE: The "patient_follow_ups" table may be defined outside the standard migration chain
# (migrations 00001-00009 in supabase/migrations/). Verify the table exists in the target
# database before referencing it at runtime.
PATIENT_FOLLOWUPS_TABLE = "patient_follow_ups"

ALLOWED_SORT_COLUMNS = {"name", "created_at", "updated_at", "phone", "email", "active", "birth_date", "cpf"}


def _get_owned_patient(patient_id: str, psychologist_id: str) -> Patient:
    supabase = get_supabase_client()
    result = supabase.table("patients").select("*").eq("id", patient_id).eq("psychologist_id", psychologist_id).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Patient not found or access denied")
    return Patient(**result.data[0])



def _hash_text(text: str) -> str:
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()


def _compute_text_diff_stats(original_text: str, final_text: str) -> Dict:
    original = original_text or ""
    final = final_text or ""
    matcher = difflib.SequenceMatcher(a=original, b=final)

    inserted_chars = 0
    deleted_chars = 0
    replaced_chars = 0
    operations = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        if tag == "insert":
            inserted_chars += (j2 - j1)
        elif tag == "delete":
            deleted_chars += (i2 - i1)
        elif tag == "replace":
            replaced_chars += max(i2 - i1, j2 - j1)

        operations.append({
            "tag": tag,
            "original_start": i1,
            "original_end": i2,
            "final_start": j1,
            "final_end": j2,
        })

    return {
        "similarity_ratio": round(matcher.ratio(), 4),
        "inserted_chars": inserted_chars,
        "deleted_chars": deleted_chars,
        "replaced_chars": replaced_chars,
        "changed": original != final,
        "operations_preview": operations[:30],
    }


def _evolution_note_from_clinical(note_data: Dict) -> EvolutionNote:
    """Map a clinical_notes table row to an EvolutionNote model."""
    body_text = flatten_note_body(note_data.get("body", {}))
    return EvolutionNote(
        patient_id=note_data["patient_id"],
        psychologist_id=note_data["psychologist_id"],
        content=body_text,
        date=note_data.get("created_at", datetime.now(timezone.utc).isoformat()),
        source="ai_assisted" if note_data.get("type") == "ai" else "manual",
    )


@router.post("", response_model=str)
async def create_patient(patient_in: PatientCreate, psychologist_id: str = Depends(get_psychologist_id)):
    """
    Creates a new patient with optional default_appointment and billing init.
    Uses atomic RPC (create_patient_with_schedule) for transactional safety.
    """
    if patient_in.cpf:
        clean_cpf = "".join(c for c in patient_in.cpf if c.isdigit())
        if clean_cpf:
            supabase = get_supabase_client()
            existing_patients = supabase.table("patients")\
                .select("id, name, cpf")\
                .eq("psychologist_id", psychologist_id)\
                .eq("active", True)\
                .execute()

            for p in existing_patients.data or []:
                p_cpf = p.get("cpf")
                if p_cpf:
                    clean_p_cpf = "".join(c for c in p_cpf if c.isdigit())
                    if clean_p_cpf == clean_cpf:
                        raise HTTPException(
                            status_code=409,
                            detail=f"CPF já cadastrado para o paciente {p['name']}."
                        )

    payload = patient_in.model_dump()
    avatar_fields = await build_patient_avatar_fields(payload, psychologist_id)
    for key in list(payload.keys()):
        if key.startswith("avatar_"):
            payload.pop(key, None)
    payload.pop("avatar_url", None)
    payload.pop("avatar_source", None)

    patient = Patient(
        **payload,
        **avatar_fields,
        psychologist_id=psychologist_id
    )
    db_payload = patient.model_dump(mode="json")

    # Build RPC params: pass patient JSONB + psychologist_id
    # Remove id if empty (let RPC generate UUID)
    rpc_payload = {k: v for k, v in db_payload.items() if v is not None or k in ("active",)}
    rpc_payload.setdefault("active", True)

    supabase = get_supabase_client()
    try:
        result = supabase.rpc(
            "create_patient_with_schedule",
            {"p_patient": rpc_payload, "p_psychologist_id": psychologist_id}
        ).execute()
    except Exception as e:
        err_msg = str(e)
        if "SCHEDULE_CONFLICT" in err_msg:
            # supabase-py wraps Postgres errors in APIError with dict-like message
            # Format: "APIError: {'message': 'SCHEDULE_CONFLICT: [...]', ...}"
            conflicts = []
            try:
                # Try to find JSON array after SCHEDULE_CONFLICT: marker
                marker = "SCHEDULE_CONFLICT:"
                idx = err_msg.find(marker)
                if idx != -1:
                    after = err_msg[idx + len(marker):]
                    # Find the JSON array start
                    arr_start = after.find("[")
                    if arr_start != -1:
                        # Find matching closing bracket
                        depth = 0
                        arr_end = arr_start
                        for i in range(arr_start, len(after)):
                            if after[i] == "[":
                                depth += 1
                            elif after[i] == "]":
                                depth -= 1
                                if depth == 0:
                                    arr_end = i + 1
                                    break
                        conflicts_str = after[arr_start:arr_end]
                        conflicts = json.loads(conflicts_str)
            except (json.JSONDecodeError, ValueError):
                conflicts = []
            raise HTTPException(
                status_code=409,
                detail={
                    "message": "Conflito de horário na agenda",
                    "conflicts": conflicts,
                }
            )
        logger.exception("RPC create_patient_with_schedule failed")
        raise HTTPException(status_code=500, detail="Failed to create patient")

    if not result.data:
        raise HTTPException(status_code=500, detail="Failed to create patient")

    # supabase-py returns RPC result as a list; extract first element
    data = result.data[0] if isinstance(result.data, list) else result.data
    return data["patient_id"]


@router.get("", response_model=List[Patient])
async def list_patients(
    psychologist_id: str = Depends(get_psychologist_id),
    search: Optional[str] = Query(None),
    active: Optional[bool] = Query(True),
    sort_by: str = Query("name"),
    sort_order: str = Query("asc"),
    limit: int = Query(50, le=200),
    offset: int = Query(0, ge=0),
):
    """
    Lists patients for the authenticated psychologist with optional search/filter/pagination.
    """
    supabase = get_supabase_client()
    query = supabase.table("patients").select("*").eq("psychologist_id", psychologist_id)

    if active is not None:
        query = query.eq("active", active)

    if search:
        search_term = f"%{search}%"
        query = query.or_(
            f"name.ilike.{search_term},phone.ilike.{search_term},email.ilike.{search_term},cpf.ilike.{search_term}"
        )

    order_direction = "desc" if sort_order.lower() == "desc" else "asc"
    if sort_by not in ALLOWED_SORT_COLUMNS:
        sort_by = "name"
    query = query.order(sort_by, desc=(order_direction == "desc"))
    query = query.range(offset, offset + limit - 1)

    result = query.execute()
    return [Patient(**item) for item in result.data]


@router.get("/{patient_id}", response_model=Patient)
async def get_patient(patient_id: str, psychologist_id: str = Depends(get_psychologist_id)):
    """
    Gets details for a specific patient.
    """
    return _get_owned_patient(patient_id, psychologist_id)


@router.put("/{patient_id}")
async def update_patient(patient_id: str, updates: PatientUpdate, psychologist_id: str = Depends(get_psychologist_id)):
    """
    Updates patient details.
    """
    # Verify ownership
    existing = _get_owned_patient(patient_id, psychologist_id)

    if updates.cpf:
        clean_cpf = "".join(c for c in updates.cpf if c.isdigit())
        if clean_cpf:
            supabase = get_supabase_client()
            existing_patients = supabase.table("patients")\
                .select("id, name, cpf")\
                .eq("psychologist_id", psychologist_id)\
                .eq("active", True)\
                .execute()
            
            for p in existing_patients.data or []:
                if p["id"] == patient_id:
                    continue
                p_cpf = p.get("cpf")
                if p_cpf:
                    clean_p_cpf = "".join(c for c in p_cpf if c.isdigit())
                    if clean_p_cpf == clean_cpf:
                        raise HTTPException(
                            status_code=409,
                            detail=f"CPF já cadastrado para o paciente {p['name']}."
                        )

    update_data = updates.model_dump(exclude_unset=True, exclude_none=True)
    avatar_fields = await build_patient_avatar_fields(
        update_data,
        psychologist_id=psychologist_id,
        existing=existing.model_dump(),
    )
    update_data = {**update_data, **avatar_fields}

    supabase = get_supabase_client()
    result = supabase.table("patients").update(update_data).eq("id", patient_id).eq("psychologist_id", psychologist_id).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Patient not found")
        
    # Sync schedule via atomic RPC
    new_default = updates.default_appointment if updates.default_appointment is not None else existing.default_appointment
    new_discharge = updates.discharge_date if updates.discharge_date is not None else existing.discharge_date

    if new_default != existing.default_appointment or new_discharge != existing.discharge_date:
        try:
            supabase.rpc(
                "sync_patient_schedule",
                {
                    "p_patient_id": patient_id,
                    "p_old_default_appointment": existing.default_appointment,
                    "p_new_default_appointment": new_default,
                    "p_discharge_date": new_discharge,
                    "p_psychologist_id": psychologist_id,
                }
            ).execute()
        except Exception as e:
            err_msg = str(e)
            if "SCHEDULE_CONFLICT" in err_msg:
                conflicts = []
                try:
                    marker = "SCHEDULE_CONFLICT:"
                    idx = err_msg.find(marker)
                    if idx != -1:
                        after = err_msg[idx + len(marker):]
                        arr_start = after.find("[")
                        if arr_start != -1:
                            depth = 0
                            arr_end = arr_start
                            for i in range(arr_start, len(after)):
                                if after[i] == "[":
                                    depth += 1
                                elif after[i] == "]":
                                    depth -= 1
                                    if depth == 0:
                                        arr_end = i + 1
                                        break
                            conflicts_str = after[arr_start:arr_end]
                            conflicts = json.loads(conflicts_str)
                except (json.JSONDecodeError, ValueError):
                    conflicts = []
                raise HTTPException(
                    status_code=409,
                    detail={
                        "message": "Conflito de horário na agenda",
                        "conflicts": conflicts,
                    }
                )
            logger.exception("RPC sync_patient_schedule failed")
            raise HTTPException(status_code=500, detail="Failed to sync patient schedule")

    return {"message": "Patient updated successfully"}


@router.post("/{patient_id}/avatar/refresh", response_model=Patient)
async def refresh_patient_avatar(patient_id: str, psychologist_id: str = Depends(get_psychologist_id)):
    """
    Reprocesses avatar sources for a patient and updates the resolved avatar URL.
    """
    existing = _get_owned_patient(patient_id, psychologist_id)

    avatar_fields = await build_patient_avatar_fields(
        payload={},
        psychologist_id=psychologist_id,
        existing=existing.model_dump(),
        force_refresh_whatsapp=True,
    )
    supabase = get_supabase_client()
    supabase.table("patients").update(avatar_fields).eq("id", patient_id).eq("psychologist_id", psychologist_id).execute()
    refreshed = supabase.table("patients").select("*").eq("id", patient_id).eq("psychologist_id", psychologist_id).execute()
    if not refreshed.data:
        raise HTTPException(status_code=500, detail="Failed to refresh patient avatar")
    return Patient(**refreshed.data[0])


@router.delete("/{patient_id}")
async def delete_patient(
    patient_id: str,
    reason: Optional[str] = Query(None),
    psychologist_id: str = Depends(get_psychologist_id)
):
    """
    Deactivates (soft-deletes) a patient by setting active=False and logging the reason/timestamp.
    """
    _get_owned_patient(patient_id, psychologist_id)

    now_iso = datetime.now(timezone.utc).isoformat()
    update_data = {
        "active": False,
        "archived_at": now_iso,
        "archive_reason": reason
    }

    supabase = get_supabase_client()
    result = supabase.table("patients").update(update_data).eq("id", patient_id).eq("psychologist_id", psychologist_id).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Patient not found")
    return {"message": "Patient deactivated successfully"}


@router.post("/{patient_id}/reactivate")
async def reactivate_patient(patient_id: str, psychologist_id: str = Depends(get_psychologist_id)):
    """
    Reactivates a previously deactivated (archived) patient. Clears default appointment as requested.
    """
    _get_owned_patient(patient_id, psychologist_id)

    update_data = {
        "active": True,
        "archived_at": None,
        "archive_reason": None,
    }

    supabase = get_supabase_client()
    result = supabase.table("patients").update(update_data).eq("id", patient_id).eq("psychologist_id", psychologist_id).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Patient not found")
    return {"message": "Patient reactivated successfully"}


# ============================================================
# Clinical Notes CRUD (clinical_notes table with JSONB body + pgvector)
# ============================================================

@router.get("/{patient_id}/evolution-notes")
async def list_evolution_notes(
    patient_id: str,
    psychologist_id: str = Depends(get_psychologist_id),
):
    """
    Lists all clinical notes for a specific patient, ordered by created_at desc.
    """
    _get_owned_patient(patient_id, psychologist_id)
    supabase = get_supabase_client()
    result = supabase.table("clinical_notes").select("*")\
        .eq("patient_id", patient_id)\
        .eq("psychologist_id", psychologist_id)\
        .order("created_at", desc=True)\
        .execute()
    return result.data or []


@router.post("/{patient_id}/evolution-notes", response_model=str)
async def create_evolution_note(
    patient_id: str,
    note_in: ClinicalNoteCreate,
    psychologist_id: str = Depends(get_psychologist_id),
):
    """
    Creates a new clinical note. Generates embedding from flattened body.
    If appointment_id is provided, links note to appointment via clinical_note_id.
    """
    _get_owned_patient(patient_id, psychologist_id)
    supabase = get_supabase_client()

    flat_text = flatten_note_body(note_in.body)
    embedding = generate_embedding(flat_text) if flat_text.strip() else None

    record = {
        "psychologist_id": psychologist_id,
        "patient_id": patient_id,
        "type": note_in.type,
        "body": note_in.body,
        "embedding": embedding,
    }
    appointment_id = note_in.appointment_id
    if appointment_id:
        record["appointment_id"] = appointment_id

    result = supabase.table("clinical_notes").insert(record).execute()
    if not result.data:
        raise HTTPException(status_code=500, detail="Failed to create clinical note")

    note_id = result.data[0]["id"]

    # Link note back to appointment
    if appointment_id:
        try:
            supabase.table("appointments").update({
                "clinical_note_id": note_id,
            }).eq("id", appointment_id).eq("psychologist_id", psychologist_id).execute()
        except Exception:
            pass  # Non-critical: note exists, appointment link is best-effort

    return note_id


@router.get("/evolution-notes/search")
async def search_evolution_notes(
    q: str,
    psychologist_id: str = Depends(get_psychologist_id),
):
    """
    Semantic search across all clinical notes for the psychologist.
    Uses pgvector cosine similarity via match_clinical_notes RPC.
    Returns top 5 results with similarity scores.
    """
    if not q or not q.strip():
        return []

    supabase = get_supabase_client()
    query_embedding = generate_embedding(q.strip())

    rpc_result = supabase.rpc(
        "match_clinical_notes",
        {
            "query_embedding": query_embedding,
            "match_threshold": 0.5,
            "match_count": 5,
            "p_psychologist_id": psychologist_id,
        },
    ).execute()

    results = rpc_result.data or []
    if not results:
        return []

    # Enrich results with patient names
    patient_ids = list(set(r["patient_id"] for r in results))
    patients_result = supabase.table("patients").select("id, name")\
        .in_("id", patient_ids)\
        .execute()
    patient_names = {}
    for p in patients_result.data or []:
        patient_names[p["id"]] = p.get("name") or "Paciente"

    enriched = []
    for r in results:
        enriched.append({
            "id": r["id"],
            "patient_id": r["patient_id"],
            "patient_name": patient_names.get(r["patient_id"]),
            "body": r.get("body", {}),
            "type": r.get("type", "evolution"),
            "similarity": round(r["similarity"] * 100, 1),
            "created_at": r.get("created_at", ""),
        })

    return enriched


@router.get("/evolution-notes/all")
async def list_all_evolution_notes(psychologist_id: str = Depends(get_psychologist_id)):
    """
    Lists all clinical notes for all patients of the authenticated psychologist.
    Strips embedding from response.
    """
    supabase = get_supabase_client()
    result = supabase.table("clinical_notes").select("*")\
        .eq("psychologist_id", psychologist_id)\
        .order("created_at", desc=True)\
        .execute()

    notes = result.data or []

    # Enrich with patient names
    patient_ids = list(set(n["patient_id"] for n in notes))
    if patient_ids:
        patients_result = supabase.table("patients").select("id, name")\
            .in_("id", patient_ids)\
            .execute()
        patient_names = {p["id"]: p.get("name") for p in (patients_result.data or [])}
        for note in notes:
            note["patient_name"] = patient_names.get(note["patient_id"])

    # Strip embedding from response
    for note in notes:
        note.pop("embedding", None)

    return notes


@router.get("/evolution-notes/{note_id}")
async def get_evolution_note(
    note_id: str,
    psychologist_id: str = Depends(get_psychologist_id),
):
    """
    Gets a single clinical note by id.
    """
    supabase = get_supabase_client()
    result = supabase.table("clinical_notes").select("*")\
        .eq("id", note_id)\
        .eq("psychologist_id", psychologist_id)\
        .execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Clinical note not found")
    return result.data[0]


@router.put("/evolution-notes/{note_id}")
async def update_evolution_note(
    note_id: str,
    note_in: ClinicalNoteUpdate,
    psychologist_id: str = Depends(get_psychologist_id),
):
    """
    Updates a clinical note. Regenerates embedding if body changed.
    """
    supabase = get_supabase_client()

    existing = supabase.table("clinical_notes").select("*")\
        .eq("id", note_id)\
        .eq("psychologist_id", psychologist_id)\
        .execute()
    if not existing.data:
        raise HTTPException(status_code=404, detail="Clinical note not found")

    updates = {}
    if note_in.body is not None:
        updates["body"] = note_in.body
        flat_text = flatten_note_body(note_in.body)
        updates["embedding"] = generate_embedding(flat_text) if flat_text.strip() else None
    if note_in.type is not None:
        updates["type"] = note_in.type
    updates["updated_at"] = datetime.now(timezone.utc).isoformat()

    result = supabase.table("clinical_notes").update(updates)\
        .eq("id", note_id)\
        .eq("psychologist_id", psychologist_id)\
        .execute()
    if not result.data:
        raise HTTPException(status_code=500, detail="Failed to update clinical note")
    return result.data[0]


@router.delete("/evolution-notes/{note_id}")
async def delete_evolution_note(
    note_id: str,
    psychologist_id: str = Depends(get_psychologist_id),
):
    """
    Deletes a clinical note.
    """
    supabase = get_supabase_client()

    existing = supabase.table("clinical_notes").select("id")\
        .eq("id", note_id)\
        .eq("psychologist_id", psychologist_id)\
        .execute()
    if not existing.data:
        raise HTTPException(status_code=404, detail="Clinical note not found")

    supabase.table("clinical_notes").delete()\
        .eq("id", note_id)\
        .eq("psychologist_id", psychologist_id)\
        .execute()
    return {"message": "Clinical note deleted successfully"}


@router.post("/{patient_id}/ai/process-evolution")
async def process_evolution_note(patient_id: str, payload: Dict[str, str], psychologist_id: str = Depends(get_psychologist_id)):
    """
    Processes a draft evolution note using AI to expand it into a professional format.
    """
    supabase = get_supabase_client()
    _get_owned_patient(patient_id, psychologist_id)
    draft = payload.get("draft")
    if not draft:
        raise HTTPException(status_code=400, detail="Draft content is required")

    model_id = resolve_model_for_task(
        psychologist_id,
        task="evolution",
        prompt_id="evolution.instructions",
    )
    ai_service = get_evolution_ai_service(psychologist_id, user_id=psychologist_id, model_id=model_id)
    try:
        processed_content, usage_log, ai_meta = await ai_service.process_draft(draft)
    except AIExecutionDeadlineError:
        raise HTTPException(
            status_code=504,
            detail="Nao foi possivel processar a evolucao dentro do prazo configurado. Tente novamente.",
        )
    except AIExecutionAttemptsExhaustedError:
        raise HTTPException(
            status_code=502,
            detail="Nao foi possivel processar a evolucao apos o limite de tentativas. Tente novamente.",
        )

    # Store as draft for audit + human review
    raw_input_hash = hashlib.sha256(draft.encode("utf-8")).hexdigest()
    draft_record = {
        "tenant_id": psychologist_id,
        "patient_id": patient_id,
        "draft_input": draft,
        "raw_input_hash": raw_input_hash,
        "processed_content": processed_content,
        "model": ai_meta.get("model_id"),
        "llm_model_id": ai_meta.get("model_id"),
        "prompt_version": ai_meta.get("prompt_version"),
        "provider": ai_service.provider,
        "generated_content_hash": _hash_text(processed_content),
        "status": "draft",
        "requires_human_approval": True,
        "approved_by_human": False,
        "therapist_edits_diff": None,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    draft_result = supabase.table("ai_drafts").insert(draft_record).execute()
    draft_id = draft_result.data[0]["id"] if draft_result.data else None

    # Link usage log to draft for transparency
    if usage_log and draft_id:
        supabase.table("ai_usage_logs").update({
            "context_type": "ai_draft",
            "context_id": draft_id,
        }).eq("id", usage_log.id).execute()

    return {
        "processed_content": processed_content,
        "draft_id": draft_id,
        "status": "draft",
        "prompt_version": ai_meta.get("prompt_version"),
        "model": ai_meta.get("model_id"),
    }


@router.get("/{patient_id}/trackers", response_model=List[PatientFollowUp])
async def list_patient_trackers(patient_id: str, psychologist_id: str = Depends(get_psychologist_id)):
    """
    Lists all follow-up trackers for a specific patient.
    """
    supabase = get_supabase_client()
    _get_owned_patient(patient_id, psychologist_id)
    result = supabase.table(PATIENT_FOLLOWUPS_TABLE).select("*")\
        .eq("patient_id", patient_id)\
        .eq("psychologist_id", psychologist_id)\
        .order("created_at", desc=True)\
        .execute()
    return [PatientFollowUp(**item) for item in (result.data or [])]


@router.post("/{patient_id}/trackers", response_model=str)
async def create_patient_tracker(
    patient_id: str,
    tracker_in: PatientFollowUpCreate,
    psychologist_id: str = Depends(get_psychologist_id),
):
    """
    Creates a follow-up tracker for a patient.
    """
    supabase = get_supabase_client()
    _get_owned_patient(patient_id, psychologist_id)
    tracker = PatientFollowUp(
        psychologist_id=psychologist_id,
        patient_id=patient_id,
        **tracker_in.model_dump(exclude_none=True),
    )
    result = supabase.table(PATIENT_FOLLOWUPS_TABLE).insert(tracker.model_dump(mode="json")).execute()
    if not result.data:
        raise HTTPException(status_code=500, detail="Failed to create tracker")
    return result.data[0]["id"]


@router.patch("/{patient_id}/trackers/{tracker_id}", response_model=PatientFollowUp)
async def update_patient_tracker(
    patient_id: str,
    tracker_id: str,
    tracker_in: PatientFollowUpUpdate,
    psychologist_id: str = Depends(get_psychologist_id),
):
    """
    Updates fields of a follow-up tracker.
    """
    supabase = get_supabase_client()
    _get_owned_patient(patient_id, psychologist_id)

    existing_result = supabase.table(PATIENT_FOLLOWUPS_TABLE).select("*").eq("id", tracker_id).execute()
    if not existing_result.data:
        raise HTTPException(status_code=404, detail="Tracker not found")

    existing = PatientFollowUp(**existing_result.data[0])
    if existing.psychologist_id != psychologist_id or existing.patient_id != patient_id:
        raise HTTPException(status_code=404, detail="Tracker not found")

    updates = tracker_in.model_dump(exclude_unset=True, exclude_none=True)
    if not updates:
        return existing

    updates["updated_at"] = datetime.now(timezone.utc).isoformat()
    supabase.table(PATIENT_FOLLOWUPS_TABLE).update(updates).eq("id", tracker_id).execute()

    refreshed_result = supabase.table(PATIENT_FOLLOWUPS_TABLE).select("*").eq("id", tracker_id).execute()
    if not refreshed_result.data:
        raise HTTPException(status_code=500, detail="Failed to update tracker")
    return PatientFollowUp(**refreshed_result.data[0])


@router.delete("/{patient_id}/trackers/{tracker_id}", response_model=bool)
async def delete_patient_tracker(
    patient_id: str,
    tracker_id: str,
    psychologist_id: str = Depends(get_psychologist_id),
):
    """
    Deletes a follow-up tracker.
    """
    supabase = get_supabase_client()
    _get_owned_patient(patient_id, psychologist_id)

    existing_result = supabase.table(PATIENT_FOLLOWUPS_TABLE).select("*").eq("id", tracker_id).execute()
    if not existing_result.data:
        raise HTTPException(status_code=404, detail="Tracker not found")

    existing = PatientFollowUp(**existing_result.data[0])
    if existing.psychologist_id != psychologist_id or existing.patient_id != patient_id:
        raise HTTPException(status_code=404, detail="Tracker not found")

    supabase.table(PATIENT_FOLLOWUPS_TABLE).delete().eq("id", tracker_id).execute()
    return True


@router.post("/{patient_id}/ai/generate-trackers")
async def generate_trackers_with_ai(
    patient_id: str,
    payload: Dict[str, str],
    psychologist_id: str = Depends(get_psychologist_id),
):
    """
    Uses AI to suggest and create follow-up trackers from a text draft and recent evolution notes.
    """
    supabase = get_supabase_client()
    patient = _get_owned_patient(patient_id, psychologist_id)
    source_text = (payload.get("text") or "").strip()

    # Query clinical_notes (replaces old Firestore evolution_notes collection)
    notes_result = supabase.table("clinical_notes").select("*")\
        .eq("patient_id", patient_id)\
        .eq("psychologist_id", psychologist_id)\
        .execute()
    notes = [_evolution_note_from_clinical(item) for item in (notes_result.data or [])]
    notes.sort(key=lambda x: x.date, reverse=True)
    recent_notes = notes[:6]

    model_id = resolve_model_for_task(
        psychologist_id,
        task="followup",
        prompt_id="clinical.followup_template",
    )
    ai_service = get_clinical_ai_service(psychologist_id, user_id=psychologist_id, model_id=model_id)
    suggestions, usage_log = await ai_service.suggest_followups(
        patient=patient,
        source_text=source_text,
        notes=recent_notes,
    )

    created_ids = []
    for suggestion in suggestions:
        tracker = PatientFollowUp(
            psychologist_id=psychologist_id,
            patient_id=patient_id,
            title=suggestion.get("title") or "Acompanhamento terapêutico",
            description=suggestion.get("description"),
            target_value=suggestion.get("target_value"),
            current_value=suggestion.get("current_value"),
            unit=suggestion.get("unit"),
            frequency=suggestion.get("frequency") or "semanal",
            source="ai",
        )
        result = supabase.table(PATIENT_FOLLOWUPS_TABLE).insert(tracker.model_dump(mode="json")).execute()
        if result.data:
            created_ids.append(result.data[0]["id"])

    batch_ref = {
        "tenant_id": psychologist_id,
        "patient_id": patient_id,
        "source_text_hash": hashlib.sha256((source_text or "").encode("utf-8")).hexdigest(),
        "created_ids": created_ids,
        "created_count": len(created_ids),
        "suggestions": suggestions,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    batch_result = supabase.table("ai_followup_batches").insert(batch_ref).execute()
    batch_id = batch_result.data[0]["id"] if batch_result.data else None

    if usage_log and batch_id:
        supabase.table("ai_usage_logs").update({
            "context_type": "followup_suggestions",
            "context_id": batch_id,
        }).eq("id", usage_log.id).execute()

    return {
        "batch_id": batch_id,
        "created_count": len(created_ids),
        "created_ids": created_ids,
        "suggestions": suggestions,
    }
