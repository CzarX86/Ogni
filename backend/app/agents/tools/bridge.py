import json
from typing import Dict, Any, List

class BridgeTools:
    def __init__(self, action_collector: List[dict]):
        self.action_collector = action_collector

    def suggest_quick_replies(self, replies: List[str]) -> str:
        """
        Suggests quick reply buttons for the user to click.
        
        Args:
            replies (List[str]): A list of strings to be shown as buttons.
                Example: ["Sim, por favor", "Não no momento", "Agendar para amanhã"]
        """
        action = {
            "type": "quick_replies",
            "data": {"options": replies}
        }
        self.action_collector.append(action)
        return f"Quick replies suggested: {', '.join(replies)}"

    def suggest_ui_action(self, action_type: str, data: str) -> str:
        """
        Suggests an action for the UI to perform. 
        Use this to help the user fill forms, navigate, or show specific information.
        
        Args:
            action_type (str): The type of action (e.g., 'navigate', 'click', 'fill_form', 'show_toast').
            data (str): JSON string containing the data for the action. 
                - Example for 'navigate': '{"path": "/patients"}'
                - Example for 'click': '{"text": "Novo Paciente"}'
                - Example for 'fill_form': '{"fields": {"nome": "Julio", "telefone": "..."}}'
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
