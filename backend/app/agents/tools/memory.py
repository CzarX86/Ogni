from typing import List, Optional
from app.services.supabase import get_supabase_client
import json
from datetime import datetime

class MemoryTools:
    def __init__(self, tenant_id: str):
        self.tenant_id = tenant_id

    def _get_preferences(self, supabase) -> list:
        """Fetch the preferences JSON array for this tenant."""
        result = supabase.table("tenant_preferences").select("preferences").eq("psychologist_id", self.tenant_id).maybe_single().execute()
        if result.data:
            return result.data.get("preferences") or []
        return []

    def _save_preferences(self, supabase, preferences: list) -> None:
        """Upsert the preferences JSON array for this tenant."""
        pref_data = {
            "psychologist_id": self.tenant_id,
            "preferences": preferences,
        }
        supabase.table("tenant_preferences").upsert(pref_data, on_conflict="psychologist_id").execute()

    def store_preference(self, preference: str) -> str:
        """
        Stores a long-term preference or rule for the psychologist.
        Use this when the user says something like "Remember that I don't work on Mondays"
        or "Always schedule sessions for 50 minutes".

        Args:
            preference (str): The rule or preference to remember.
        """
        try:
            supabase = get_supabase_client()
            preferences = self._get_preferences(supabase)

            pref_obj = {
                "text": preference,
                "verified": False, # Auto-learned by default
                "timestamp": datetime.utcnow().isoformat()
            }

            # Check if text already exists
            texts = [p.get("text") if isinstance(p, dict) else p for p in preferences]
            if preference not in texts:
                preferences.append(pref_obj)
                self._save_preferences(supabase, preferences)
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
            supabase = get_supabase_client()
            preferences = self._get_preferences(supabase)
            if not preferences:
                return "Não tenho preferências salvas para este consultório ainda."
            # Normalize stored preferences to strings
            texts = [p.get("text") if isinstance(p, dict) else str(p) for p in preferences]
            return "Aqui estão as preferências que você me pediu para lembrar:\n- " + "\n- ".join(texts)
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
            supabase = get_supabase_client()
            preferences = self._get_preferences(supabase)
            if 0 <= preference_index < len(preferences):
                removed = preferences.pop(preference_index)
                self._save_preferences(supabase, preferences)
                return f"Removi '{removed}' da minha memória."
            return "Índice inválido."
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
            supabase = get_supabase_client()
            preferences = self._get_preferences(supabase)
            if 0 <= preference_index < len(preferences):
                old_value = preferences[preference_index]
                preferences[preference_index] = new_value
                self._save_preferences(supabase, preferences)
                return f"Preferência atualizada de '{old_value}' para '{new_value}'."
            return "Índice inválido."
        except Exception as e:
            return f"Erro ao atualizar preferência: {str(e)}"
