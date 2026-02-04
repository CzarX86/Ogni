import json
from typing import Dict, Any, List

class BridgeTools:
    def __init__(self, action_collector: List[dict]):
        self.action_collector = action_collector

    def suggest_ui_action(self, action_type: str, data: str) -> str:
        """
        Suggests an action for the UI to perform. 
        Use this to help the user fill forms, navigate, or show specific information.
        
        Args:
            action_type (str): The type of action (e.g., 'fill_patient_form', 'navigate_to_finance', 'show_toast').
            data (str): JSON string containing the data for the action. 
                Example for 'fill_patient_form': '{"name": "Julio", "phone": "..."}'
        """
        try:
            parsed_data = json.loads(data)
            action = {
                "type": action_type,
                "data": parsed_data
            }
            self.action_collector.append(action)
            return f"Action '{action_type}' has been suggested to the UI."
        except Exception as e:
            return f"Error suggesting UI action: {str(e)}"
