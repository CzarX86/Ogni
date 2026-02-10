from fastapi import APIRouter, HTTPException, Depends
from app.services.firebase import firebase_service
from app.services.auth import get_psychologist_id
from app.models.schemas import Patient
from app.services.evolution_ai import get_evolution_ai_service
from typing import List, Dict

router = APIRouter(prefix="/patients", tags=["patients"])

from app.models.schemas import Patient, PatientCreate

@router.post("/", response_model=str)
async def create_patient(patient_in: PatientCreate, psychologist_id: str = Depends(get_psychologist_id)):
    """
    Creates a new patient. The psychologist_id is automatically taken from the auth token.
    """
    patient = Patient(
        **patient_in.model_dump(),
        psychologist_id=psychologist_id
    )
    patient_id = firebase_service.create("patients", patient, user_id=psychologist_id)
    return patient_id

@router.get("/", response_model=List[Patient])
async def list_patients(psychologist_id: str = Depends(get_psychologist_id)):
    """
    Lists all patients for the authenticated psychologist.
    """
    filters = [("psychologist_id", "==", psychologist_id)]
    patients = firebase_service.list("patients", Patient, filters=filters)
    return patients

@router.get("/{patient_id}", response_model=Patient)
async def get_patient(patient_id: str):
    """
    Gets details for a specific patient.
    """
    patient = firebase_service.get("patients", patient_id, Patient)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    return patient

@router.put("/{patient_id}")
async def update_patient(patient_id: str, updates: dict, psychologist_id: str = Depends(get_psychologist_id)):
    """
    Updates patient details.
    """
    # Verify ownership
    existing = firebase_service.get("patients", patient_id, Patient)
    if not existing or existing.psychologist_id != psychologist_id:
        raise HTTPException(status_code=404, detail="Patient not found or access denied")
        
    firebase_service.update("patients", patient_id, updates, user_id=psychologist_id)
    return {"message": "Patient updated successfully"}

@router.delete("/{patient_id}")
async def delete_patient(patient_id: str, psychologist_id: str = Depends(get_psychologist_id)):
    """
    Deletes a patient.
    """
    existing = firebase_service.get("patients", patient_id, Patient)
    if not existing or existing.psychologist_id != psychologist_id:
        raise HTTPException(status_code=404, detail="Patient not found or access denied")
        
    firebase_service.delete("patients", patient_id, user_id=psychologist_id)
    return {"message": "Patient deleted successfully"}

from app.models.schemas import EvolutionNote, EvolutionNoteCreate

@router.get("/{patient_id}/evolution-notes", response_model=List[EvolutionNote])
async def list_evolution_notes(patient_id: str, psychologist_id: str = Depends(get_psychologist_id)):
    """
    Lists all evolution notes for a specific patient.
    """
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
    note = EvolutionNote(
        content=note_in.content,
        patient_id=patient_id,
        psychologist_id=psychologist_id
    )
    note_id = firebase_service.create("evolution_notes", note, user_id=psychologist_id)
    return note_id

@router.post("/{patient_id}/ai/process-evolution")
async def process_evolution_note(patient_id: str, payload: Dict[str, str], psychologist_id: str = Depends(get_psychologist_id)):
    """
    Processes a draft evolution note using AI to expand it into a professional format.
    """
    draft = payload.get("draft")
    if not draft:
        raise HTTPException(status_code=400, detail="Draft content is required")
    
    ai_service = get_evolution_ai_service(psychologist_id)
    processed_content = await ai_service.process_draft(draft)
    return {"processed_content": processed_content}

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
