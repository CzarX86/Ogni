from typing import List, Optional
from app.services.firebase import firebase_service
from app.models.schemas import Patient, EvolutionNote
from google.cloud.firestore_v1.base_query import FieldFilter
import json

class PatientTools:
    def __init__(self, tenant_id: str):
        self.tenant_id = tenant_id

    def search_patients(self, name: str) -> str:
        """
        Search for patients by name.
        Args:
            name (str): The name or part of the name to search for.
        """
        try:
            # Firestore doesn't support easy 'contains' for strings, 
            # so we'll fetch all and filter or use a prefix search.
            # For small/medium scale, fetching all for this tenant is okay.
            filters = [("psychologist_id", "==", self.tenant_id)]
            patients = firebase_service.list("patients", Patient, filters=filters)
            
            matches = [
                {
                    "id": p.id,
                    "name": p.name,
                    "phone": p.phone,
                    "modality": p.modality
                }
                for p in patients if name.lower() in p.name.lower()
            ]
            
            if not matches:
                return f"No patients found matching '{name}'."
            
            return json.dumps(matches, ensure_ascii=False)
        except Exception as e:
            return f"Error searching patients: {str(e)}"

    def get_patient_details(self, patient_id: str) -> str:
        """
        Get full details of a specific patient, including the last 3 evolution notes.
        Args:
            patient_id (str): The unique ID of the patient.
        """
        try:
            patient = firebase_service.get("patients", patient_id, Patient)
            if not patient:
                return "Patient not found."
            
            # Fetch last notes
            note_filters = [
                ("psychologist_id", "==", self.tenant_id),
                ("patient_id", "==", patient_id)
            ]
            notes = firebase_service.list("evolution_notes", EvolutionNote, filters=note_filters)
            # Sort by date descending
            notes.sort(key=lambda x: x.date, reverse=True)
            last_notes = notes[:3]
            
            details = {
                "name": patient.name,
                "phone": patient.phone,
                "birth_date": patient.birth_date,
                "modality": patient.modality,
                "notes_summary": patient.notes, # This is the 'general notes' field
                "recent_evolutions": [
                    {"date": n.date.strftime("%Y-%m-%d"), "content": n.content}
                    for n in last_notes
                ]
            }
            
            return json.dumps(details, ensure_ascii=False)
        except Exception as e:
            return f"Error getting patient details: {str(e)}"

    def add_evolution_note(self, patient_id: str, content: str) -> str:
        """
        Adds a new evolution note for a patient.
        Args:
            patient_id (str): The unique ID of the patient.
            content (str): The content of the note.
        """
        try:
            note = EvolutionNote(
                patient_id=patient_id,
                psychologist_id=self.tenant_id,
                content=content
            )
            firebase_service.create("evolution_notes", note)
            return f"Evolution note added successfully for patient {patient_id}."
        except Exception as e:
            return f"Error adding evolution note: {str(e)}"
