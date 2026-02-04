import firebase_admin
from firebase_admin import credentials, firestore
from google.cloud.firestore_v1.base_query import FieldFilter
import os
import uuid
from dotenv import load_dotenv
from typing import List, Optional, Type, TypeVar, Any
from pydantic import BaseModel

load_dotenv()

T = TypeVar('T', bound=BaseModel)

class FirebaseService:
    def __init__(self):
        if not firebase_admin._apps:
            # Check for emulator
            if os.getenv("FIRESTORE_EMULATOR_HOST"):
                firebase_admin.initialize_app(options={'projectId': 'demo-psico-secretary'})
            else:
                cred_path = os.getenv("FIREBASE_SERVICE_ACCOUNT_PATH")
                if cred_path and os.path.exists(cred_path):
                    cred = credentials.Certificate(cred_path)
                    firebase_admin.initialize_app(cred)
                else:
                    # Fallback to default credentials (useful for GCP environments)
                    firebase_admin.initialize_app()
        
        self.db = firestore.client()


    def create(self, collection: str, data: Any) -> str:
        if hasattr(data, "model_dump"):
            doc_data = data.model_dump()
            doc_id = data.id if hasattr(data, "id") else str(uuid.uuid4())
        elif isinstance(data, dict):
            doc_data = data
            doc_id = data.get("id") or str(uuid.uuid4())
        else:
            raise ValueError("Data must be a Pydantic model or a dictionary")
        
        doc_ref = self.db.collection(collection).document(doc_id)
        doc_ref.set(doc_data)
        return doc_id

    def get(self, collection: str, doc_id: str, model_class: Type[T]) -> Optional[T]:
        doc = self.db.collection(collection).document(doc_id).get()
        if doc.exists:
            return model_class(**doc.to_dict())
        return None

    def list(self, collection: str, model_class: Type[T], filters: List[tuple] = None) -> List[T]:
        query = self.db.collection(collection)
        if filters:
            for field, op, value in filters:
                query = query.where(filter=FieldFilter(field, op, value))
        
        docs = query.stream()
        return [model_class(**doc.to_dict()) for doc in docs]

    def update(self, collection: str, doc_id: str, data: Any):
        if hasattr(data, "model_dump"):
            doc_data = data.model_dump()
        elif isinstance(data, dict):
            doc_data = data
        else:
            raise ValueError("Data must be a Pydantic model or a dictionary")
        self.db.collection(collection).document(doc_id).set(doc_data, merge=True)

    def delete(self, collection: str, doc_id: str):
        self.db.collection(collection).document(doc_id).delete()

# Singleton instance
firebase_service = FirebaseService()
