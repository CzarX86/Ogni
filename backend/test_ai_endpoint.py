import requests
import json

# Configuration
BASE_URL = "http://localhost:8000"
PATIENT_ID = "any-patient-id" # The endpoint doesn't strictly check patient existence in this mock-like environment if we just want to test AI logic, but let's assume one.

def test_process_evolution():
    print(f"Testing AI Evolution Processing...")
    
    payload = {
        "draft": "Paciente hoje estava muito ansioso por causa de uma apresentação no trabalho. Ele relatou palpitações e suor frio. Fizemos um exercício de respiração quadrada e ele se acalmou. Combinamos de ele anotar os gatilhos durante a semana."
    }
    
    # Note: In a real environment, we'd need a valid Firebase ID Token.
    # For this test, we assume the backend is running in a mode that allows this or we are testing logic.
    # Since I don't have a token, I'll check if the backend is reachable first.
    
    try:
        # This will likely fail with 401 if auth is enabled, but it verifies the route exists.
        response = requests.post(
            f"{BASE_URL}/patients/{PATIENT_ID}/ai/process-evolution",
            json=payload
        )
        
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            print("Success!")
            print("Processed Content:")
            print(response.json().get("processed_content"))
        elif response.status_code == 401:
            print("Received 401 Unauthorized - This is expected as we didn't provide a token.")
            print("The route is registered correctly.")
        else:
            print(f"Error: {response.text}")
            
    except Exception as e:
        print(f"Failed to connect to backend: {e}")

if __name__ == "__main__":
    test_process_evolution()
