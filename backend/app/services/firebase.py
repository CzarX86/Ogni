import firebase_admin
from firebase_admin import credentials, firestore
from google.cloud.firestore_v1.base_query import FieldFilter
import os
import uuid
import logging
from datetime import datetime, timezone
from dotenv import load_dotenv
from typing import List, Optional, Type, TypeVar, Any
from pydantic import BaseModel

load_dotenv()

T = TypeVar('T', bound=BaseModel)

logger = logging.getLogger("ogni")

MIGRATION_WARNING = (
    "Firebase is deprecated. Use app.services.supabase.get_supabase_client() instead. "
    "See Fase 1: Fundacao Supabase + Auth + Inventario"
)

class FirebaseService:
    def __init__(self):
        self._db = None
        self._initialized = False

    @property
    def db(self):
        if self._db is None:
            self._init()
        return self._db

    def _init(self):
        if self._initialized:
            return
        self._initialized = True

        if not firebase_admin._apps:
            if os.getenv("FIRESTORE_EMULATOR_HOST"):
                firebase_admin.initialize_app(options={'projectId': 'demo-psico-secretary'})
            else:
                cred_path = os.getenv("FIREBASE_SERVICE_ACCOUNT_PATH")
                if cred_path and os.path.exists(cred_path):
                    cred = credentials.Certificate(cred_path)
                    firebase_admin.initialize_app(cred)
                else:
                    logger.warning(
                        "Firebase credentials not configured. Firebase operations will fail. "
                        "Set FIREBASE_SERVICE_ACCOUNT_PATH or FIRESTORE_EMULATOR_HOST."
                    )
                    return

        try:
            self._db = firestore.client()
        except Exception as exc:
            logger.warning("Firebase Firestore client init failed: %s. %s", exc, MIGRATION_WARNING)
            self._db = None


    def _require_db(self):
        if self.db is None:
            raise RuntimeError(
                "Firebase is not configured. "
                "Set FIREBASE_SERVICE_ACCOUNT_PATH or FIRESTORE_EMULATOR_HOST. "
                + MIGRATION_WARNING
            )

    def create(self, collection: str, data: Any, user_id: str = "system") -> str:
        self._require_db()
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
        
        # Audit Log
        self.log_action(
            user_id=user_id,
            action="CREATE",
            collection=collection,
            doc_id=doc_id,
            new_state=doc_data
        )
        return doc_id

    def get(self, collection: str, doc_id: str, model_class: Type[T]) -> Optional[T]:
        self._require_db()
        doc = self.db.collection(collection).document(doc_id).get()
        if doc.exists:
            return model_class(**doc.to_dict())
        return None

    def list(self, collection: str, model_class: Type[T], filters: List[tuple] = None, limit: Optional[int] = None) -> List[T]:
        self._require_db()
        query = self.db.collection(collection)
        if filters:
            for field, op, value in filters:
                query = query.where(filter=FieldFilter(field, op, value))
        if limit:
            query = query.limit(limit)
        
        docs = query.stream()
        return [model_class(**doc.to_dict()) for doc in docs]

    def update(self, collection: str, doc_id: str, data: Any, user_id: str = "system"):
        self._require_db()
        # Fetch previous state for audit
        prev_doc = self.db.collection(collection).document(doc_id).get()
        prev_data = prev_doc.to_dict() if prev_doc.exists else None

        if hasattr(data, "model_dump"):
            doc_data = data.model_dump()
        elif isinstance(data, dict):
            doc_data = data
        else:
            raise ValueError("Data must be a Pydantic model or a dictionary")
        
        self.db.collection(collection).document(doc_id).set(doc_data, merge=True)
        
        # New state
        new_doc = self.db.collection(collection).document(doc_id).get()
        new_data = new_doc.to_dict() if new_doc.exists else doc_data

        self.log_action(
            user_id=user_id,
            action="UPDATE",
            collection=collection,
            doc_id=doc_id,
            previous_state=prev_data,
            new_state=new_data
        )

    def delete(self, collection: str, doc_id: str, user_id: str = "system"):
        self._require_db()
        prev_doc = self.db.collection(collection).document(doc_id).get()
        prev_data = prev_doc.to_dict() if prev_doc.exists else None

        self.db.collection(collection).document(doc_id).delete()

        self.log_action(
            user_id=user_id,
            action="DELETE",
            collection=collection,
            doc_id=doc_id,
            previous_state=prev_data
        )

    def log_action(self, user_id: str, action: str, collection: str, doc_id: str, previous_state: dict = None, new_state: dict = None):
        """
        Internal helper to create audit logs. 
        Note: We avoid using the service's own 'create' method to prevent recursion if we ever log logs.
        """
        if collection == "audit_logs":
            return

        log_id = str(uuid.uuid4())
        # We need to extract tenant_id (psychologist_id) from states if possible, or it should be passed.
        # For now, we'll try to find it in the data.
        tenant_id = (new_state or previous_state or {}).get("psychologist_id") or (new_state or previous_state or {}).get("tenant_id")
        if not tenant_id or tenant_id == "system":
            if collection == "psychologists":
                tenant_id = doc_id
            elif user_id and user_id != "system":
                tenant_id = user_id
            else:
                tenant_id = "system"
        
        log_data = {
            "id": log_id,
            "tenant_id": tenant_id,
            "user_id": user_id,
            "action": action,
            "collection": collection,
            "doc_id": doc_id,
            "previous_state": previous_state,
            "new_state": new_state,
            "timestamp": datetime.now(timezone.utc),
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc)
        }
        self.db.collection("audit_logs").document(log_id).set(log_data)

    def run_transaction(self, transaction_func, *args, **kwargs):
        """
        Executes a function within a Firestore transaction.
        The function must accept `transaction` as its first argument.
        """
        self._require_db()
        transaction = self.db.transaction()
        return transaction_func(transaction, *args, **kwargs)

# Singleton instance — lazy init, no crash on import
firebase_service = FirebaseService()


def get_firestore_client():
    """
    Returns the shared Firestore client used across the backend.
    Returns None if Firebase is not configured.
    """
    try:
        return firebase_service.db
    except Exception:
        return None
