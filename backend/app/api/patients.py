from fastapi import APIRouter, HTTPException, Depends, Query
from app.services.firebase import firebase_service
from app.services.auth import get_psychologist_id
from app.services.supabase import get_supabase_client
from app.services.clinical_ai import get_clinical_ai_service
from app.services.evolution_ai import get_evolution_ai_service
from app.services.model_router import resolve_model_for_task
from app.services.avatar_resolver import build_patient_avatar_fields
from app.services.ai_execution import AIExecutionDeadlineError, AIExecutionAttemptsExhaustedError
from typing import List, Dict, Optional
from datetime import datetime, timezone
import hashlib
import difflib

router = APIRouter(prefix="/patients", tags=["patients"])

from app.models.schemas import (
    Patient,
    PatientCreate,
    EvolutionNote,
    EvolutionNoteCreate,
    PatientFollowUp,
    PatientFollowUpCreate,
    PatientFollowUpUpdate,
)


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

@router.post("", response_model=str)
@router.post("/", response_model=str)
async def create_patient(patient_in: PatientCreate, psychologist_id: str = Depends(get_psychologist_id)):
    """
    Creates a new patient. The psychologist_id is automatically taken from the auth token.
    """
    payload = patient_in.model_dump()
    avatar_fields = await build_patient_avatar_fields(payload, psychologist_id)
    patient = Patient(
        **payload,
        **avatar_fields,
        psychologist_id=psychologist_id
    )
    supabase = get_supabase_client()
    result = supabase.table("patients").insert(patient.model_dump()).execute()
    if not result.data:
        raise HTTPException(status_code=500, detail="Failed to create patient")
    return result.data[0]["id"]

@router.get("", response_model=List[Patient])
@router.get("/", response_model=List[Patient])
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
async def update_patient(patient_id: str, updates: dict, psychologist_id: str = Depends(get_psychologist_id)):
    """
    Updates patient details.
    """
    # Verify ownership
    existing = _get_owned_patient(patient_id, psychologist_id)

    avatar_fields = await build_patient_avatar_fields(
        updates,
        psychologist_id=psychologist_id,
        existing=existing.model_dump(),
    )
    updates = {**updates, **avatar_fields}

    supabase = get_supabase_client()
    result = supabase.table("patients").update(updates).eq("id", patient_id).eq("psychologist_id", psychologist_id).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Patient not found")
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
async def delete_patient(patient_id: str, psychologist_id: str = Depends(get_psychologist_id)):
    """
    Deactivates (soft-deletes) a patient by setting active=False.
    """
    _get_owned_patient(patient_id, psychologist_id)

    supabase = get_supabase_client()
    result = supabase.table("patients").update({"active": False}).eq("id", patient_id).eq("psychologist_id", psychologist_id).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Patient not found")
    return {"message": "Patient deactivated successfully"}


@router.post("/{patient_id}/reactivate")
async def reactivate_patient(patient_id: str, psychologist_id: str = Depends(get_psychologist_id)):
    """
    Reactivates a previously deactivated (archived) patient.
    """
    _get_owned_patient(patient_id, psychologist_id)

    supabase = get_supabase_client()
    result = supabase.table("patients").update({"active": True}).eq("id", patient_id).eq("psychologist_id", psychologist_id).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Patient not found")
    return {"message": "Patient reactivated successfully"}


# TODO Phase 4: Migrate evolution_notes, trackers, AI endpoints from firebase_service to supabase-py
@router.get("/{patient_id}/evolution-notes", response_model=List[EvolutionNote])
async def list_evolution_notes(patient_id: str, psychologist_id: str = Depends(get_psychologist_id)):
    """
    Lists all evolution notes for a specific patient.
    """
    _get_owned_patient(patient_id, psychologist_id)
    filters = [
        ("patient_id", "==", patient_id),
        ("psychologist_id", "==", psychologist_id)
    ]
    notes = firebase_service.list("evolution_notes", EvolutionNote, filters=filters)
    # Sort by date descending
    notes.sort(key=lambda x: x.date, reverse=True)
    return notes

@router.post("/{patient_id}/evolution-notes", response_model=str)
async def create_evolution_note(patient_id: str, note_in: EvolutionNoteCreate, psychologist_id: str = Depends(get_psychologist_id)):
    """
    Creates a new evolution note for a patient.
    """
    _get_owned_patient(patient_id, psychologist_id)
    now = datetime.now(timezone.utc)
    ai_draft = None
    therapist_edits_diff = None

    if note_in.ai_draft_id:
        draft_doc = firebase_service.db.collection("ai_drafts").document(note_in.ai_draft_id).get()
        if not draft_doc.exists:
            raise HTTPException(status_code=404, detail="AI draft not found.")

        ai_draft = draft_doc.to_dict() or {}
        if ai_draft.get("tenant_id") != psychologist_id or ai_draft.get("patient_id") != patient_id:
            raise HTTPException(status_code=403, detail="AI draft does not belong to this patient/tenant.")

        generated_content = str(ai_draft.get("processed_content") or "")
        therapist_edits_diff = _compute_text_diff_stats(generated_content, note_in.content)

    source = "ai_assisted" if note_in.ai_draft_id else (note_in.source or "manual")
    ai_prompt_version = note_in.ai_prompt_version or (ai_draft or {}).get("prompt_version")
    ai_model_id = note_in.ai_model_id or (ai_draft or {}).get("llm_model_id") or (ai_draft or {}).get("model")
    ai_generated_hash = note_in.ai_generated_content_hash or (ai_draft or {}).get("generated_content_hash")
    if note_in.ai_draft_id and not ai_generated_hash:
        ai_generated_hash = _hash_text(str((ai_draft or {}).get("processed_content") or ""))

    note = EvolutionNote(
        content=note_in.content,
        patient_id=patient_id,
        psychologist_id=psychologist_id,
        source=source,
        ai_draft_id=note_in.ai_draft_id,
        ai_prompt_version=ai_prompt_version,
        ai_model_id=ai_model_id,
        ai_generated_content_hash=ai_generated_hash,
        therapist_approved=True if note_in.ai_draft_id else None,
        therapist_approved_at=now if note_in.ai_draft_id else None,
        therapist_edits_diff=therapist_edits_diff if note_in.ai_draft_id else None,
    )
    note_id = firebase_service.create("evolution_notes", note, user_id=psychologist_id)

    if note_in.ai_draft_id:
        firebase_service.update(
            "ai_drafts",
            note_in.ai_draft_id,
            {
                "status": "approved",
                "approved_at": now,
                "approved_note_id": note_id,
                "approved_content_hash": _hash_text(note_in.content),
                "therapist_edits_diff": therapist_edits_diff,
                "updated_at": now,
            },
            user_id=psychologist_id,
        )

    return note_id

@router.post("/{patient_id}/ai/process-evolution")
async def process_evolution_note(patient_id: str, payload: Dict[str, str], psychologist_id: str = Depends(get_psychologist_id)):
    """
    Processes a draft evolution note using AI to expand it into a professional format.
    """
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
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc)
    }
    draft_id = firebase_service.create("ai_drafts", draft_record, user_id=psychologist_id)

    # Link usage log to draft for transparency
    if usage_log:
        firebase_service.update(
            "ai_usage_logs",
            usage_log.id,
            {"context_type": "ai_draft", "context_id": draft_id},
            user_id=psychologist_id
        )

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
    _get_owned_patient(patient_id, psychologist_id)
    filters = [
        ("patient_id", "==", patient_id),
        ("psychologist_id", "==", psychologist_id),
    ]
    trackers = firebase_service.list("patient_followups", PatientFollowUp, filters=filters)
    trackers.sort(key=lambda x: x.created_at, reverse=True)
    return trackers


@router.post("/{patient_id}/trackers", response_model=str)
async def create_patient_tracker(
    patient_id: str,
    tracker_in: PatientFollowUpCreate,
    psychologist_id: str = Depends(get_psychologist_id),
):
    """
    Creates a follow-up tracker for a patient.
    """
    _get_owned_patient(patient_id, psychologist_id)
    tracker = PatientFollowUp(
        psychologist_id=psychologist_id,
        patient_id=patient_id,
        **tracker_in.model_dump(exclude_none=True),
    )
    tracker_id = firebase_service.create("patient_followups", tracker, user_id=psychologist_id)
    return tracker_id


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
    _get_owned_patient(patient_id, psychologist_id)
    existing = firebase_service.get("patient_followups", tracker_id, PatientFollowUp)
    if not existing or existing.psychologist_id != psychologist_id or existing.patient_id != patient_id:
        raise HTTPException(status_code=404, detail="Tracker not found")

    updates = tracker_in.model_dump(exclude_unset=True, exclude_none=True)
    if not updates:
        return existing

    updates["updated_at"] = datetime.now(timezone.utc)
    firebase_service.update("patient_followups", tracker_id, updates, user_id=psychologist_id)
    refreshed = firebase_service.get("patient_followups", tracker_id, PatientFollowUp)
    if not refreshed:
        raise HTTPException(status_code=500, detail="Failed to update tracker")
    return refreshed


@router.delete("/{patient_id}/trackers/{tracker_id}", response_model=bool)
async def delete_patient_tracker(
    patient_id: str,
    tracker_id: str,
    psychologist_id: str = Depends(get_psychologist_id),
):
    """
    Deletes a follow-up tracker.
    """
    _get_owned_patient(patient_id, psychologist_id)
    existing = firebase_service.get("patient_followups", tracker_id, PatientFollowUp)
    if not existing or existing.psychologist_id != psychologist_id or existing.patient_id != patient_id:
        raise HTTPException(status_code=404, detail="Tracker not found")
    firebase_service.delete("patient_followups", tracker_id, user_id=psychologist_id)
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
    patient = _get_owned_patient(patient_id, psychologist_id)
    source_text = (payload.get("text") or "").strip()

    note_filters = [
        ("patient_id", "==", patient_id),
        ("psychologist_id", "==", psychologist_id),
    ]
    notes = firebase_service.list("evolution_notes", EvolutionNote, filters=note_filters)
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
        created_id = firebase_service.create("patient_followups", tracker, user_id=psychologist_id)
        created_ids.append(created_id)

    batch_ref = {
        "tenant_id": psychologist_id,
        "patient_id": patient_id,
        "source_text_hash": hashlib.sha256((source_text or "").encode("utf-8")).hexdigest(),
        "created_ids": created_ids,
        "created_count": len(created_ids),
        "suggestions": suggestions,
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc),
    }
    batch_id = firebase_service.create("ai_followup_batches", batch_ref, user_id=psychologist_id)

    if usage_log:
        firebase_service.update(
            "ai_usage_logs",
            usage_log.id,
            {"context_type": "followup_suggestions", "context_id": batch_id},
            user_id=psychologist_id,
        )

    return {
        "batch_id": batch_id,
        "created_count": len(created_ids),
        "created_ids": created_ids,
        "suggestions": suggestions,
    }

@router.get("/evolution-notes/all", response_model=List[EvolutionNote])
async def list_all_evolution_notes(psychologist_id: str = Depends(get_psychologist_id)):
    """
    Lists all evolution notes for all patients of the authenticated psychologist.
    """
    filters = [("psychologist_id", "==", psychologist_id)]
    notes = firebase_service.list("evolution_notes", EvolutionNote, filters=filters)
    # Sort by date descending
    notes.sort(key=lambda x: x.date, reverse=True)
    return notes
