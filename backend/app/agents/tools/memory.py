from typing import List, Optional
from app.services.firebase import firebase_service
import json
from datetime import datetime

class MemoryTools:
    def __init__(self, tenant_id: str):
        self.tenant_id = tenant_id
        self.db = firebase_service.db
        self.doc_ref = self.db.collection("tenant_preferences").document(tenant_id)

    def store_preference(self, preference: str) -> str:
        """
        Stores a long-term preference or rule for the psychologist.
        Use this when the user says something like "Remember that I don't work on Mondays" 
        or "Always schedule sessions for 50 minutes".
        
        Args:
            preference (str): The rule or preference to remember.
        """
        try:
            # We fetch existing and append
            doc = self.doc_ref.get()
            preferences = []
            if doc.exists:
                preferences = doc.to_dict().get("preferences", [])
            
            pref_obj = {
                "text": preference,
                "verified": False, # Auto-learned by default
                "timestamp": datetime.utcnow().isoformat()
            }
            
            # Check if text already exists
            texts = [p.get("text") if isinstance(p, dict) else p for p in preferences]
            if preference not in texts:
                preferences.append(pref_obj)
                firebase_service.update("tenant_preferences", self.tenant_id, {"preferences": preferences}, user_id=self.tenant_id)
                return f"Entendido! Salvei em minha memória (aguardando sua curadoria): '{preference}'"
            else:
                return "Eu já me lembrava disso, mas obrigado por reforçar!"
        except Exception as e:
            return f"Erro ao salvar preferência: {str(e)}"

    def get_preferences(self) -> str:
        """
        Retrieves all stored long-term preferences for the psychologist.
        The agent should call this at the beginning of a complex reasoning task or when asked about its rules.
        """
        try:
            doc = self.doc_ref.get()
            if doc.exists:
                prefs = doc.to_dict().get("preferences", [])
                if not prefs:
                    return "Não tenho preferências salvas para este consultório ainda."
                # Normalize stored preferences to strings
                texts = [p.get("text") if isinstance(p, dict) else str(p) for p in prefs]
                return "Aqui estão as preferências que você me pediu para lembrar:\n- " + "\n- ".join(texts)
            return "Não tenho preferências salvas para este consultório ainda."
        except Exception as e:
            return f"Erro ao recuperar preferências: {str(e)}"

    def forget_preference(self, preference_index: int) -> str:
        """
        Removes a specific preference from memory.
        Call get_preferences first to see the list and indices.
        
        Args:
            preference_index (int): The 0-based index of the preference to forget.
        """
        try:
            doc = self.doc_ref.get()
            if doc.exists:
                preferences = doc.to_dict().get("preferences", [])
                if 0 <= preference_index < len(preferences):
                    removed = preferences.pop(preference_index)
                    firebase_service.update("tenant_preferences", self.tenant_id, {"preferences": preferences}, user_id=self.tenant_id)
                    return f"Removi '{removed}' da minha memória."
                return "Índice inválido."
            return "Nenhuma preferência encontrada."
        except Exception as e:
            return f"Erro ao esquecer preferência: {str(e)}"
    def update_preference(self, preference_index: int, new_value: str) -> str:
        """
        Updates an existing preference in memory.
        
        Args:
            preference_index (int): The 0-based index of the preference to change.
            new_value (str): The new text for the preference.
        """
        try:
            doc = self.doc_ref.get()
            if doc.exists:
                preferences = doc.to_dict().get("preferences", [])
                if 0 <= preference_index < len(preferences):
                    old_value = preferences[preference_index]
                    preferences[preference_index] = new_value
                    firebase_service.update("tenant_preferences", self.tenant_id, {"preferences": preferences}, user_id=self.tenant_id)
                    return f"Preferência atualizada de '{old_value}' para '{new_value}'."
                return "Índice inválido."
            return "Nenhuma preferência encontrada."
        except Exception as e:
            return f"Erro ao atualizar preferência: {str(e)}"
