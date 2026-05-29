from typing import List, Optional
from app.services.supabase import get_supabase_client
from app.models.schemas import Patient, EvolutionNote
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
            supabase = get_supabase_client()
            result = supabase.table("patients").select("id, name, phone, modality")\
                .eq("psychologist_id", self.tenant_id)\
                .ilike("name", f"%{name}%")\
                .execute()
            matches = [
                {
                    "id": item["id"],
                    "name": item["name"],
                    "phone": item.get("phone"),
                    "modality": item.get("modality"),
                }
                for item in (result.data or [])
            ]

            if not matches:
                return f"No patients found matching '{name}'."

            return json.dumps(matches, ensure_ascii=False)
        except Exception as e:
            return f"Error searching patients: {str(e)}"

    def create_patient(self, name: str, phone: Optional[str] = None, email: Optional[str] = None, cpf: Optional[str] = None) -> str:
        """
        Creates a new patient in the database.

        Args:
            name (str): Full name of the patient.
            phone (str, optional): Phone number.
            email (str, optional): Email address.
            cpf (str, optional): CPF document number.
        """
        try:
             patient = Patient(
                 psychologist_id=self.tenant_id,
                 name=name,
                 phone=phone,
                 email=email,
                 cpf=cpf,
                 modality="Particular",
                 payment_modality="por_sessao",
                 contract_status="Pendente"
             )
             supabase = get_supabase_client()
             result = supabase.table("patients").insert(patient.model_dump()).execute()
             if not result.data:
                 return "Error creating patient."
             doc_id = result.data[0]["id"]
             return f"Patient created successfully with ID: {doc_id}. Name: {name}."
        except Exception as e:
            return f"Error creating patient: {str(e)}"

    def get_patient_details(self, patient_id: str) -> str:
        """
        Get full details of a specific patient, including the last 3 evolution notes.
        Args:
            patient_id (str): The unique ID of the patient.
        """
        try:
            supabase = get_supabase_client()
            patient_result = supabase.table("patients").select("*").eq("id", patient_id).eq("psychologist_id", self.tenant_id).single().execute()
            if not patient_result.data:
                return "Patient not found."
            patient = Patient(**patient_result.data)

            # Fetch last notes from clinical_notes (formerly evolution_notes)
            note_result = supabase.table("clinical_notes").select("*").eq("psychologist_id", self.tenant_id).eq("patient_id", patient_id).order("created_at", desc=True).limit(10).execute()
            notes = [EvolutionNote(**item) for item in note_result.data]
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
            supabase = get_supabase_client()
            supabase.table("clinical_notes").insert(note.model_dump()).execute()
            return f"Evolution note added successfully for patient {patient_id}."
        except Exception as e:
            return f"Error adding evolution note: {str(e)}"

    def analyze_patient_trends(self, patient_id: str) -> str:
        """
        Analyzes the last 10 evolution notes of a patient to identify mood trends, recurring themes, or clinical progress.
        Use this to provide insights to the therapist before a session or when asked about a patient's progress.

        Args:
            patient_id (str): The unique ID of the patient.
        """
        try:
            supabase = get_supabase_client()
            note_result = supabase.table("clinical_notes").select("*").eq("psychologist_id", self.tenant_id).eq("patient_id", patient_id).order("created_at", desc=True).limit(10).execute()
            notes = [EvolutionNote(**item) for item in note_result.data]
            # Sort by date descending
            notes.sort(key=lambda x: x.date, reverse=True)
            recent_notes = notes[:10]

            if not recent_notes:
                return "Sem notas suficientes para análise de tendências."

            # Formulating a summary for the LLM to process
            content_concat = "\n---\n".join([f"Data: {n.date.strftime('%Y-%m-%d')}\nNota: {n.content}" for n in recent_notes])

            return (
                f"DADOS PARA ANÁLISE DE TENDÊNCIAS (Paciente: {patient_id}):\n"
                f"{content_concat}\n"
                "\nINSTRUÇÃO PARA O ASSISTENTE: Analise os textos acima, identifique o humor predominante, "
                "temas recorrentes e sinais de progresso ou regressão clínica. Resuma para o terapeuta."
            )
        except Exception as e:
            return f"Erro ao analisar tendências: {str(e)}"
