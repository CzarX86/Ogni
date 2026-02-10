from datetime import datetime, timedelta
from app.services.firebase import firebase_service
from app.models.schemas import Appointment
import json

class SchedulerTools:
    def __init__(self, tenant_id: str):
        self.tenant_id = tenant_id

    def list_appointments(self, date: str) -> str:
        """
        Lists appointments for a specific date.
        
        Args:
            date (str): Date in 'YYYY-MM-DD' format.
            
        Returns:
            str: JSON string of appointments or "No appointments found".
        """
        try:
            target_date = datetime.fromisoformat(date)
            start_of_day = target_date.replace(hour=0, minute=0, second=0, microsecond=0)
            end_of_day = target_date.replace(hour=23, minute=59, second=59, microsecond=999999)
            
            filters = [
                ("psychologist_id", "==", self.tenant_id),
                ("start_time", ">=", start_of_day),
                ("start_time", "<=", end_of_day)
            ]
            
            appointments = firebase_service.list("appointments", Appointment, filters=filters)
            
            if not appointments:
                return "No appointments found for this date."
                
            # Format for LLM consumption
            result = []
            for app in appointments:
                result.append({
                    "time": app.start_time.strftime("%H:%M"),
                    "patient_id": app.patient_id,
                    "patient_name": getattr(app, 'patient_name', 'Unknown'),
                    "type": app.type,
                    "status": app.status
                })
            
            return json.dumps(result, ensure_ascii=False)
        except Exception as e:
            return f"Error listing appointments: {str(e)}"

    def check_availability(self, date: str, time: str) -> str:
        """
        Check if a specific slot is available.
        Args:
             date (str): YYYY-MM-DD
             time (str): HH:MM
        """
        # For simplicity MVP, just check if there is an appointment safely overlapping or exact match
        # Ideally would check working hours too.
        current_apps_json = self.list_appointments(date)
        if "No appointments found" in current_apps_json:
            return "Available"
        
        apps = json.loads(current_apps_json)
        for app in apps:
            if app['time'] == time:
                return f"Busy. Appointment with {app.get('patient_name')}."
        
        return "Available"
    def cancel_mass_appointments(self, date: str, start_time: Optional[str] = None, end_time: Optional[str] = None) -> str:
        """
        Cancels all appointments within a given range for a specific day.
        
        Args:
            date (str): YYYY-MM-DD
            start_time (str, optional): HH:MM format (start boundary)
            end_time (str, optional): HH:MM format (end boundary)
        """
        try:
            target_date = datetime.fromisoformat(date)
            start_dt = target_date.replace(hour=0, minute=0, second=0)
            end_dt = target_date.replace(hour=23, minute=59, second=59)
            
            if start_time:
                h, m = map(int, start_time.split(':'))
                start_dt = target_date.replace(hour=h, minute=m)
            if end_time:
                h, m = map(int, end_time.split(':'))
                end_dt = target_date.replace(hour=h, minute=m)

            filters = [
                ("psychologist_id", "==", self.tenant_id),
                ("start_time", ">=", start_dt),
                ("start_time", "<=", end_dt),
                ("status", "!=", "canceled")
            ]
            
            appointments = firebase_service.list("appointments", Appointment, filters=filters)
            if not appointments:
                return "No appointments found to cancel in this range."
            
            canceled_count = 0
            for app in appointments:
                app.status = "canceled"
                app.updated_at = datetime.utcnow()
                firebase_service.update("appointments", app.id, app, user_id=self.tenant_id)
                canceled_count += 1
                
            return f"Successfully canceled {canceled_count} appointments."
        except Exception as e:
            return f"Error canceling appointments: {str(e)}"

    def update_slot_status(self, day_of_week: int, hour: int, status: str) -> str:
        """
        Updates the status of a specific agenda slot for the therapist.
        
        Args:
            day_of_week (int): 0=Monday, 6=Sunday
            hour (int): Hour of the day (0-23)
            status (str): 'free', 'blocked', 'flexible', 'inactive'
        """
        from app.models.schemas import Psychologist
        try:
            psychologist = firebase_service.get("psychologists", self.tenant_id, Psychologist)
            if not psychologist:
                return "Error: Psychologist profile not found."
            
            # Use model_dump to handle PsychologistSettings correctly
            settings_dict = psychologist.settings.model_dump()
            availability = settings_dict.get("availability", {})
            
            day_key = str(day_of_week)
            if day_key not in availability:
                availability[day_key] = {}
            
            availability[day_key][str(hour)] = status.lower()
            
            # Update back
            firebase_service.update("psychologists", self.tenant_id, {"settings": {"availability": availability}}, user_id=self.tenant_id)
            return f"Slot {hour}:00 on day {day_of_week} updated to {status}."
        except Exception as e:
            return f"Error updating slot: {str(e)}"
    def scan_agenda_for_nudges(self) -> str:
        """
        Scans the upcoming agenda to identify issues or opportunities for proactive action.
        The AI should use this regularly (or when starting the day) to suggest 'Nudges' to the therapist.
        """
        try:
            today_str = datetime.now().strftime("%Y-%m-%d")
            apps_json = self.list_appointments(today_str)
            
            if "No appointments found" in apps_json:
                return "Agenda limpa para hoje. Que tal sugerir ao psicólogo abrir horários extras ou revisar pendências financeiras?"
            
            apps = json.loads(apps_json)
            nudges = []
            
            # Check for unconfirmed appointments
            unconfirmed = [a for a in apps if a.get("status") != "confirmed"]
            if unconfirmed:
                list_names = ", ".join([a.get("patient_name", "Desconhecido") for a in unconfirmed])
                nudges.append(f"⚠️ Existem consultas NÃO confirmadas hoje ({list_names}). Deseja que eu envie um lembrete via WhatsApp?")
            
            # Check for gaps (simple version)
            # If we have few appointments, suggest something
            if len(apps) < 3:
                nudges.append("💡 Hoje está calmo. Deseja que eu gere um resumo do faturamento mensal ou organize as notas de evolução pendentes?")

            if not nudges:
                return "Tudo em ordem com a agenda de hoje! Todos os pacientes confirmados."
                
            return "SUGESTÕES PROATIVAS (NUDGES):\n- " + "\n- ".join(nudges)
        except Exception as e:
            return f"Erro ao escanear agenda: {str(e)}"
