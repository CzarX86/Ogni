import firebase_admin
from firebase_admin import credentials, firestore
import os

def test_firebase():
    print("Testing Firebase connection...")
    try:
        if not firebase_admin._apps:
            firebase_admin.initialize_app(options={'projectId': 'gestio-digital'})
        db = firestore.client()
        # Try to list collections
        collections = db.collections()
        print("Successfully connected to Firestore!")
        print("Available collections:")
        for col in collections:
            print(f"- {col.id}")
    except Exception as e:
        print(f"Failed to connect: {e}")

if __name__ == "__main__":
    test_firebase()
