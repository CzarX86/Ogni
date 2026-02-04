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
