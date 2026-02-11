from datetime import datetime, timedelta
from typing import Optional
from app.services.firebase import firebase_service
from app.models.schemas import Appointment, Psychologist
import json

class SchedulerTools:
    def __init__(self, tenant_id: str):
        self.tenant_id = tenant_id

    def _get_psychologist(self) -> Optional[Psychologist]:
        return firebase_service.get("psychologists", self.tenant_id, Psychologist)

    def _get_duration_minutes(self) -> int:
        psychologist = self._get_psychologist()
        if not psychologist or not psychologist.settings:
            return 50
        return int(getattr(psychologist.settings, "consultation_duration_minutes", 50) or 50)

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
                    "start_time": app.start_time.isoformat(),
                    "end_time": app.end_time.isoformat() if getattr(app, "end_time", None) else None,
                    "patient_id": app.patient_id,
                    "patient_name": getattr(app, 'patient_name', 'Unknown'),
                    "type": app.type,
                    "status": app.status
                })
            
            return json.dumps(result, ensure_ascii=False)
        except Exception as e:
            return f"Error listing appointments: {str(e)}"

    def check_availability(self, date: str, time: str, duration_minutes: Optional[int] = None) -> str:
        """
        Check if a specific slot is available.
        Args:
             date (str): YYYY-MM-DD
             time (str): HH:MM
        """
        try:
            target_date = datetime.fromisoformat(date)
            hour, minute = map(int, time.split(":"))
            requested_start = target_date.replace(hour=hour, minute=minute, second=0, microsecond=0)
            duration = int(duration_minutes or self._get_duration_minutes())
            requested_end = requested_start + timedelta(minutes=duration)

            psychologist = self._get_psychologist()
            if psychologist and psychologist.settings and psychologist.settings.working_hours:
                start_label = str(psychologist.settings.working_hours.get("start") or "08:00")
                end_label = str(psychologist.settings.working_hours.get("end") or "18:00")
                try:
                    start_h, start_m = map(int, start_label.split(":"))
                    end_h, end_m = map(int, end_label.split(":"))
                    work_start = requested_start.replace(hour=start_h, minute=start_m)
                    work_end = requested_start.replace(hour=end_h, minute=end_m)
                    if requested_start < work_start or requested_end > work_end:
                        return "Unavailable: slot outside configured working hours."
                except Exception:
                    pass

            start_of_day = target_date.replace(hour=0, minute=0, second=0, microsecond=0)
            end_of_day = target_date.replace(hour=23, minute=59, second=59, microsecond=999999)
            filters = [
                ("psychologist_id", "==", self.tenant_id),
                ("start_time", ">=", start_of_day),
                ("start_time", "<=", end_of_day),
            ]
            appointments = firebase_service.list("appointments", Appointment, filters=filters)

            ignored_statuses = {"canceled", "noshow"}
            for app in appointments:
                status = str(getattr(app, "status", "")).lower()
                if status in ignored_statuses:
                    continue

                app_start = app.start_time
                app_end = app.end_time if getattr(app, "end_time", None) else app_start + timedelta(minutes=duration)
                if requested_start < app_end and requested_end > app_start:
                    return (
                        f"Busy ({app_start.strftime('%H:%M')}-{app_end.strftime('%H:%M')}). "
                        f"Appointment with {app.patient_name or app.patient_id}."
                    )

            return "Available"
        except Exception as e:
            return f"Error checking availability: {str(e)}"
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
