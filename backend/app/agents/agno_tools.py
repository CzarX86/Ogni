"""Agno Tools Module

Tools implemented using Agno's @tool decorator for better integration.
"""
import logging
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone

try:
    from agno.tools import tool
    AGNO_TOOLS_AVAILABLE = True
except ImportError:
    AGNO_TOOLS_AVAILABLE = False
    tool = None

from app.services.supabase import get_supabase_client
from app.services.agno_knowledge import AgnoKnowledgeService

logger = logging.getLogger(__name__)


class AgnoToolsFactory:
    """
    Factory for creating Agno tools with @tool decorator.
    
    These tools provide better integration with Agno agents:
    - Automatic documentation
    - Type validation
    - Better error handling
    - Built-in monitoring
    """
    
    def __init__(self, tenant_id: str):
        self.tenant_id = tenant_id
        self.supabase = get_supabase_client()
    
    def get_scheduler_tools(self) -> List:
        """Get all scheduler tools using Agno @tool decorator."""
        if not AGNO_TOOLS_AVAILABLE:
            return []
        
        return [
            self._list_appointments_tool(),
            self._check_availability_tool(),
        ]
    
    def get_patient_tools(self) -> List:
        """Get all patient tools using Agno @tool decorator."""
        if not AGNO_TOOLS_AVAILABLE:
            return []
        
        return [
            self._search_patients_tool(),
            self._get_patient_details_tool(),
        ]
    
    def get_knowledge_tools(self) -> List:
        """Get knowledge tools using Agno @tool decorator."""
        if not AGNO_TOOLS_AVAILABLE:
            return []
        
        return [
            self._search_clinical_knowledge_tool(),
        ]
    
    def _list_appointments_tool(self):
        """Create list_appointments tool."""
        @tool
        def list_appointments(date: str) -> str:
            """
            List all appointments for a given date.
            
            Args:
                date: Date in YYYY-MM-DD format
            
            Returns:
                JSON string with appointments list
            """
            try:
                result = (
                    self.supabase.table("appointments")
                    .select("id, patient_id, start_time, status")
                    .eq("psychologist_id", self.tenant_id)
                    .gte("start_time", f"{date}T00:00:00")
                    .lte("start_time", f"{date}T23:59:59")
                    .execute()
                )

                appointments = []
                for row in result.data or []:
                    appointments.append({
                        "id": row.get("id"),
                        "patient_id": row.get("patient_id"),
                        "hour": row.get("start_time"),
                        "status": row.get("status"),
                    })
                
                import json
                return json.dumps({
                    "date": date,
                    "count": len(appointments),
                    "appointments": appointments,
                })
            
            except Exception as e:
                logger.error(f"Error listing appointments: {e}")
                return f"Error: {str(e)}"
        
        return list_appointments
    
    def _check_availability_tool(self):
        """Create check_availability tool."""
        @tool
        def check_availability(date: str, time: str, duration: int = 50) -> str:
            """
            Check if a time slot is available.
            
            Args:
                date: Date in YYYY-MM-DD format
                time: Time in HH:MM format
                duration: Duration in minutes (default: 50)
            
            Returns:
                "Available" or "Occupied"
            """
            try:
                start_dt = f"{date}T{time}:00"
                result = (
                    self.supabase.table("appointments")
                    .select("id")
                    .eq("psychologist_id", self.tenant_id)
                    .eq("start_time", start_dt)
                    .neq("status", "cancelled")
                    .execute()
                )

                if result.data:
                    return "Occupied"
                return "Available"
            
            except Exception as e:
                logger.error(f"Error checking availability: {e}")
                return f"Error: {str(e)}"
        
        return check_availability
    
    def _search_patients_tool(self):
        """Create search_patients tool."""
        @tool
        def search_patients(name: str) -> str:
            """
            Search patients by name.
            
            Args:
                name: Patient name or partial name
            
            Returns:
                JSON string with matching patients
            """
            try:
                result = (
                    self.supabase.table("patients")
                    .select("id, name, phone")
                    .eq("psychologist_id", self.tenant_id)
                    .execute()
                )

                patients = []
                name_lower = name.lower()
                for row in result.data or []:
                    patient_name = (row.get("name") or "").lower()
                    if name_lower in patient_name:
                        patients.append({
                            "id": row.get("id"),
                            "name": row.get("name"),
                            "phone": row.get("phone"),
                        })
                
                import json
                return json.dumps({
                    "query": name,
                    "count": len(patients),
                    "patients": patients,
                })
            
            except Exception as e:
                logger.error(f"Error searching patients: {e}")
                return f"Error: {str(e)}"
        
        return search_patients
    
    def _get_patient_details_tool(self):
        """Create get_patient_details tool."""
        @tool
        def get_patient_details(patient_id: str) -> str:
            """
            Get detailed patient information.
            
            Args:
                patient_id: Patient ID
            
            Returns:
                JSON string with patient details
            """
            try:
                result = (
                    self.supabase.table("patients")
                    .select("*")
                    .eq("id", patient_id)
                    .execute()
                )

                if not result.data:
                    return "Error: Patient not found"

                data = result.data[0]

                # Get recent notes
                notes_result = (
                    self.supabase.table("clinical_notes")
                    .select("created_at, content")
                    .eq("patient_id", patient_id)
                    .order("created_at", desc=True)
                    .limit(5)
                    .execute()
                )

                recent_notes = []
                for row in notes_result.data or []:
                    content = row.get("content") or ""
                    recent_notes.append({
                        "date": row.get("created_at"),
                        "content": content[:200],
                    })
                
                import json
                return json.dumps({
                    "id": patient_id,
                    "name": data.get("name"),
                    "phone": data.get("phone"),
                    "email": data.get("email"),
                    "recent_notes": recent_notes,
                })
            
            except Exception as e:
                logger.error(f"Error getting patient details: {e}")
                return f"Error: {str(e)}"
        
        return get_patient_details
    
    def _search_clinical_knowledge_tool(self):
        """Create search_clinical_knowledge tool."""
        @tool
        def search_clinical_knowledge(query: str, top_k: int = 5) -> str:
            """
            Search clinical knowledge base.
            
            Args:
                query: Search query
                top_k: Number of results (default: 5)
            
            Returns:
                JSON string with search results
            """
            try:
                knowledge_service = AgnoKnowledgeService(self.tenant_id)
                results = knowledge_service.search(query, top_k=top_k)
                
                import json
                return json.dumps({
                    "query": query,
                    "count": len(results),
                    "results": results,
                })
            
            except Exception as e:
                logger.error(f"Error searching knowledge: {e}")
                return f"Error: {str(e)}"
        
        return search_clinical_knowledge


def get_agno_tools(tenant_id: str, tool_type: str = "all") -> List:
    """
    Get Agno tools for a tenant.
    
    Args:
        tenant_id: Tenant identifier
        tool_type: Type of tools ("scheduler", "patient", "knowledge", "all")
    
    Returns:
        List of Agno tools
    """
    factory = AgnoToolsFactory(tenant_id)
    
    if tool_type == "scheduler":
        return factory.get_scheduler_tools()
    elif tool_type == "patient":
        return factory.get_patient_tools()
    elif tool_type == "knowledge":
        return factory.get_knowledge_tools()
    else:
        return (
            factory.get_scheduler_tools() +
            factory.get_patient_tools() +
            factory.get_knowledge_tools()
        )
